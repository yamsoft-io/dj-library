from __future__ import annotations

import logging
from pathlib import Path

from dj_library.application.models import IngestOutcome, TrackCandidate
from dj_library.application.ports.analysis import (
    AnalyzerRegistryPort,
    ContentHasherPort,
)
from dj_library.application.ports.external_analysis import ExternalTrackAnalysisPort
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.ports.sources import SourceRegistryPort
from dj_library.application.services.external_analysis_apply import (
    apply_external_analysis_to_candidate,
)
from dj_library.application.services.external_analysis_fetch import fetch_external_analysis
from dj_library.application.services.track_analysis_tracking import (
    analysis_failure_message,
    has_analysis_metadata,
    preserve_existing_analysis_metadata,
)
from dj_library.domain.entities import ImportJob, Track, TrackAnalysis
from dj_library.domain.enums import ImportJobStatus
from dj_library.domain.exceptions import NotFoundError, ValidationError

logger = logging.getLogger(__name__)


class CreateImportJob:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort, default_batch_size: int):
        self._uow_factory = uow_factory
        self._default_batch_size = default_batch_size

    def execute(
        self,
        *,
        source_id: int,
        analyze: bool = True,
        dry_run: bool = False,
        batch_size: int | None = None,
    ) -> ImportJob:
        actual_batch_size = batch_size or self._default_batch_size
        if actual_batch_size < 1 or actual_batch_size > 10_000:
            raise ValidationError("Batch size must be between 1 and 10000")
        with self._uow_factory() as uow:
            source = uow.sources.get(source_id)
            if not source:
                raise NotFoundError(f"Source {source_id} was not found")
            if not source.enabled:
                raise ValidationError(f"Source {source_id} is disabled")
            job = ImportJob(
                source_id=source_id,
                workspace_id=source.workspace_id,
                analyze=analyze,
                dry_run=dry_run,
                batch_size=actual_batch_size,
            )
            uow.jobs.add(job)
            uow.commit()
            return job


class ListImportJobs:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, limit: int = 100, offset: int = 0) -> list[ImportJob]:
        with self._uow_factory() as uow:
            return uow.jobs.list(limit=max(1, min(limit, 1000)), offset=max(0, offset))


class GetImportJob:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, job_id: int) -> ImportJob:
        with self._uow_factory() as uow:
            job = uow.jobs.get(job_id)
            if not job:
                raise NotFoundError(f"Import job {job_id} was not found")
            return job


class ClaimNextImportJob:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> ImportJob | None:
        with self._uow_factory() as uow:
            job = uow.jobs.claim_next_queued()
            if not job:
                return None
            job.start()
            uow.jobs.save(job)
            uow.commit()
            return job


class RunImportJob:
    def __init__(
        self,
        *,
        uow_factory: UnitOfWorkFactoryPort,
        source_registry: SourceRegistryPort,
        analyzer_registry: AnalyzerRegistryPort,
        content_hasher: ContentHasherPort,
        analyzer_name: str,
        external_track_analysis: ExternalTrackAnalysisPort | None = None,
    ):
        self._uow_factory = uow_factory
        self._source_registry = source_registry
        self._analyzer_registry = analyzer_registry
        self._content_hasher = content_hasher
        self._analyzer_name = analyzer_name
        self._external_track_analysis = external_track_analysis

    def execute(self, job_id: int) -> ImportJob:
        with self._uow_factory() as uow:
            job = uow.jobs.get(job_id)
            if not job:
                raise NotFoundError(f"Import job {job_id} was not found")
            source = uow.sources.get(job.source_id)
            if not source:
                job.fail(f"Source {job.source_id} was not found")
                uow.jobs.save(job)
                uow.commit()
                return job
            if job.status == ImportJobStatus.QUEUED:
                job.start()
                uow.jobs.save(job)
                uow.commit()
            elif job.status != ImportJobStatus.RUNNING:
                raise ValidationError(f"Job {job.id} cannot run from status {job.status}")

            try:
                reader = self._source_registry.get(source.kind)
                analyzer = self._analyzer_registry.get(self._analyzer_name)
                for candidate in reader.discover(source):
                    job.discovered += 1
                    try:
                        with uow.savepoint():
                            outcome = self._ingest_candidate(
                                uow=uow,
                                source_id=source.id,
                                source_kind=source.kind.value,
                                candidate=candidate,
                                analyzer=analyzer,
                                analyze=job.analyze,
                                dry_run=job.dry_run,
                            )
                            setattr(job, outcome.action, getattr(job, outcome.action) + 1)
                            if outcome.analysis_failed and outcome.analysis_message:
                                job.add_analysis_failure(outcome.analysis_message)
                    except Exception as exc:
                        job.add_error(f"{candidate.uri}: {exc}")

                    uow.jobs.save(job)
                    if job.discovered % job.batch_size == 0:
                        uow.commit()

                if not job.dry_run and job.failed == 0 and job.started_at is not None:
                    uow.tracks.mark_source_locations_unavailable_before(
                        source.id, job.started_at
                    )
                job.complete()
                if job.analysis_failed:
                    logger.warning(
                        "Import job %s finished with %s track analysis failures",
                        job.id,
                        job.analysis_failed,
                    )
            except Exception as exc:
                job.fail(str(exc))
            uow.jobs.save(job)
            uow.commit()
            return job

    def _ingest_candidate(
        self,
        *,
        uow,
        source_id: int | None,
        source_kind: str,
        candidate: TrackCandidate,
        analyzer,
        analyze: bool,
        dry_run: bool,
    ) -> IngestOutcome:
        if source_id is None:
            raise ValidationError("Source must be persisted before import")

        local_available = bool(candidate.local_path and candidate.local_path.is_file())
        content_hash = candidate.source_fingerprint
        if local_available and candidate.local_path:
            content_hash = self._content_hasher.hash(candidate.local_path)
        elif candidate.source_fingerprint:
            content_hash = candidate.source_fingerprint

        external_metadata = dict(candidate.extra or {})

        existing_by_location = uow.tracks.find_by_location(candidate.uri)
        if existing_by_location:
            existing_loc = next(
                (loc for loc in existing_by_location.locations if loc.uri == candidate.uri),
                None,
            )
            if existing_loc and existing_loc.external_metadata:
                external_metadata = preserve_existing_analysis_metadata(
                    external_metadata,
                    existing_loc.external_metadata,
                )
            if existing_by_location.effective_bpm is not None and candidate.bpm is None:
                candidate.bpm = existing_by_location.effective_bpm
            if existing_by_location.effective_key and not candidate.musical_key:
                candidate.musical_key = existing_by_location.effective_key

        local_analysis_result = None
        if analyze and local_available and candidate.local_path:
            local_analysis_result = analyzer.analyze(candidate.local_path)
            if local_analysis_result.bpm is not None and candidate.bpm is None:
                candidate.bpm = local_analysis_result.bpm
            if local_analysis_result.musical_key and not candidate.musical_key:
                candidate.musical_key = local_analysis_result.musical_key

        external_metadata = self._try_preview_analysis(
            candidate=candidate,
            external_metadata=external_metadata,
            analyzer=analyzer,
            analyze=analyze,
        )
        external_metadata = self._maybe_fetch_external_analysis(
            candidate=candidate,
            external_metadata=external_metadata,
            analyze=analyze,
            via="import",
        )

        existing_by_hash = (
            uow.tracks.find_by_content_hash(content_hash) if content_hash else None
        )
        track = existing_by_location or existing_by_hash

        has_candidate_metadata = any(
            value is not None
            for value in (
                candidate.title,
                candidate.artist,
                candidate.album,
                candidate.genre,
                candidate.duration_seconds,
                candidate.bpm,
                candidate.musical_key,
            )
        )
        analyzer_is_current = bool(
            track
            and any(
                item.pipeline == analyzer.name and item.pipeline_version == analyzer.version
                for item in track.analyses
            )
        )
        unchanged = bool(
            track
            and existing_by_location
            and content_hash
            and track.content_hash == content_hash
        )
        if unchanged and not has_candidate_metadata and (not analyze or analyzer_is_current):
            if not dry_run:
                track.upsert_location(
                    source_id,
                    candidate.uri,
                    local_available,
                    external_metadata=external_metadata or None,
                )
                uow.tracks.save(track)
            return self._outcome("skipped", candidate, external_metadata, analyze)
        if dry_run:
            if existing_by_location:
                return self._outcome("updated", candidate, external_metadata, analyze)
            if existing_by_hash:
                return self._outcome("linked", candidate, external_metadata, analyze)
            return self._outcome("inserted", candidate, external_metadata, analyze)

        analysis_result = local_analysis_result
        if analysis_result is None and analyze and local_available and candidate.local_path:
            analysis_result = analyzer.analyze(candidate.local_path)
        elif analysis_result is None and analyze:
            preview_url = (candidate.extra or {}).get("preview_url")
            if preview_url:
                try:
                    from dj_library.application.services.preview_analysis import analyze_preview_url

                    analysis_result = analyze_preview_url(preview_url, analyzer)
                except Exception:
                    pass

        spotify_energy = external_metadata.get("spotify_energy")

        embedded = analysis_result.embedded if analysis_result else {}
        fallback_title = (
            candidate.local_path.stem
            if candidate.local_path
            else candidate.uri.rsplit("/", 1)[-1]
        )
        if track is None:
            track = Track(
                title=candidate.title or embedded.get("title") or fallback_title,
                content_hash=content_hash,
            )
            action = "inserted"
        elif existing_by_location:
            action = "updated"
        else:
            action = "linked"

        if content_hash:
            track.content_hash = content_hash
        track.apply_metadata(
            title=candidate.title or embedded.get("title"),
            artist=candidate.artist or embedded.get("artist"),
            album=candidate.album or embedded.get("album"),
            genre=candidate.genre or embedded.get("genre"),
            duration_seconds=(
                candidate.duration_seconds
                if candidate.duration_seconds is not None
                else analysis_result.duration_seconds if analysis_result else None
            ),
        )
        track.upsert_location(
            source_id,
            candidate.uri,
            local_available,
            external_metadata=external_metadata or None,
        )

        if candidate.bpm is not None or candidate.musical_key or spotify_energy is not None:
            track.upsert_analysis(
                TrackAnalysis(
                    pipeline=f"source:{source_kind}",
                    pipeline_version="1",
                    bpm=candidate.bpm,
                    musical_key=candidate.musical_key,
                    energy=spotify_energy,
                    duration_seconds=candidate.duration_seconds,
                )
            )
        if external_metadata.get("track_analysis") or external_metadata.get("soundnet"):
            track.upsert_analysis(
                TrackAnalysis(
                    pipeline="rapidapi",
                    pipeline_version="1",
                    bpm=candidate.bpm,
                    musical_key=candidate.musical_key,
                    energy=spotify_energy,
                    duration_seconds=candidate.duration_seconds,
                )
            )

        if analysis_result:
            track.upsert_analysis(
                TrackAnalysis(
                    pipeline=analysis_result.pipeline,
                    pipeline_version=analysis_result.pipeline_version,
                    bpm=analysis_result.bpm,
                    bpm_confidence=analysis_result.bpm_confidence,
                    musical_key=analysis_result.musical_key,
                    key_confidence=analysis_result.key_confidence,
                    loudness_db=analysis_result.loudness_db,
                    energy=analysis_result.energy,
                    duration_seconds=analysis_result.duration_seconds,
                )
            )
        uow.tracks.save(track)
        return self._outcome(action, candidate, external_metadata, analyze)

    def _try_preview_analysis(
        self,
        *,
        candidate: TrackCandidate,
        external_metadata: dict,
        analyzer,
        analyze: bool,
    ) -> dict:
        if not analyze or candidate.bpm is not None:
            return external_metadata
        preview_url = external_metadata.get("preview_url")
        if not preview_url:
            return external_metadata
        try:
            from dj_library.application.services.preview_analysis import analyze_preview_url

            result = analyze_preview_url(preview_url, analyzer)
        except Exception as exc:
            logger.warning("Preview analysis failed for %s: %s", candidate.uri, exc)
            if has_analysis_metadata(external_metadata):
                return external_metadata
            merged = dict(external_metadata)
            merged["analysis_status"] = "failed"
            merged["analysis_error"] = f"preview analysis failed: {exc}"
            merged["analysis_via"] = "preview"
            return merged
        if result.bpm is not None:
            candidate.bpm = result.bpm
        if result.musical_key:
            candidate.musical_key = result.musical_key
        merged = dict(external_metadata)
        merged["analysis_status"] = "ok"
        merged["analysis_provider"] = result.pipeline
        merged["analysis_via"] = "preview"
        merged.pop("analysis_error", None)
        return merged

    def _maybe_fetch_external_analysis(
        self,
        *,
        candidate: TrackCandidate,
        external_metadata: dict,
        analyze: bool,
        via: str,
    ) -> dict:
        if not analyze or candidate.bpm is not None or has_analysis_metadata(external_metadata):
            return external_metadata
        if not self._external_track_analysis:
            return external_metadata
        spotify_id = external_metadata.get("spotify_id")
        isrc = external_metadata.get("isrc")
        try:
            result = fetch_external_analysis(
                self._external_track_analysis,
                spotify_id=str(spotify_id) if spotify_id else None,
                isrc=str(isrc) if isrc else None,
                title=candidate.title,
                artist=candidate.artist,
            )
        except Exception as exc:
            logger.exception("External track analysis raised for %s", candidate.uri)
            from dj_library.application.models import ExternalTrackAnalysisResult

            result = ExternalTrackAnalysisResult.failure(str(exc))
        return apply_external_analysis_to_candidate(
            external_metadata,
            candidate,
            result,
            via=via,
        )

    def _outcome(
        self,
        action: str,
        candidate: TrackCandidate,
        external_metadata: dict,
        analyze: bool,
    ) -> IngestOutcome:
        failed, message = self._analysis_failure(candidate, external_metadata, analyze)
        return IngestOutcome(
            action=action,
            analysis_failed=failed,
            analysis_message=message,
        )

    def _analysis_failure(
        self,
        candidate: TrackCandidate,
        external_metadata: dict,
        analyze: bool,
    ) -> tuple[bool, str | None]:
        if not analyze:
            return False, None
        if candidate.bpm is not None:
            return False, None
        if external_metadata.get("analysis_status") != "failed":
            return False, None
        message = analysis_failure_message(
            uri=candidate.uri,
            title=candidate.title,
            artist=candidate.artist,
            meta=external_metadata,
        )
        return True, message
