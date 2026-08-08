from dj_library.application.models import (
    ExternalTrackAnalysisResult,
    TrackCandidate,
    TrackQuery,
    UserMetadataPatch,
)
from dj_library.application.ports.analysis import AnalyzerRegistryPort
from dj_library.application.ports.external_analysis import ExternalTrackAnalysisPort
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.external_analysis_apply import apply_external_analysis_to_candidate
from dj_library.application.services.preview_analysis import analyze_preview_url
from dj_library.application.services.external_analysis_fetch import fetch_external_analysis
from dj_library.application.services.track_analysis_tracking import (
    apply_analysis_result,
    has_analysis_metadata,
    has_local_track_analysis,
)
from dj_library.domain.entities import Track, TrackAnalysis, UserMetadata

from dj_library.domain.exceptions import NotFoundError, ValidationError


class ListTracks:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, query: TrackQuery) -> tuple[list[Track], int]:
        query.limit = max(1, min(query.limit, 1000))
        query.offset = max(0, query.offset)
        with self._uow_factory() as uow:
            return uow.tracks.list(query)


class GetTrack:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, track_id: int) -> Track:
        with self._uow_factory() as uow:
            track = uow.tracks.get(track_id)
            if not track:
                raise NotFoundError(f"Track {track_id} was not found")
            return track


class UpdateUserMetadata:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, track_id: int, patch: UserMetadataPatch) -> Track:
        if "rating" in patch.supplied_fields and patch.rating is not None:
            if patch.rating < 1 or patch.rating > 5:
                raise ValidationError("Rating must be between 1 and 5")
        with self._uow_factory() as uow:
            track = uow.tracks.get(track_id)
            if not track:
                raise NotFoundError(f"Track {track_id} was not found")
            metadata = track.user_metadata or UserMetadata()
            for field_name in patch.supplied_fields:
                if field_name == "tags":
                    metadata.tags = patch.tags or set()
                else:
                    setattr(metadata, field_name, getattr(patch, field_name))
            track.user_metadata = metadata
            uow.tracks.save(track)
            uow.commit()
            return track


class AnalyzeTrack:
    def __init__(
        self,
        *,
        uow_factory: UnitOfWorkFactoryPort,
        analyzer_registry: AnalyzerRegistryPort,
        analyzer_name: str,
        external_track_analysis: ExternalTrackAnalysisPort | None = None,
    ):
        self._uow_factory = uow_factory
        self._analyzer_registry = analyzer_registry
        self._analyzer_name = analyzer_name
        self._external_track_analysis = external_track_analysis

    def execute(self, track_id: int) -> Track:
        analyzer = self._analyzer_registry.get(self._analyzer_name)
        with self._uow_factory() as uow:
            track = uow.tracks.get(track_id)
            if not track:
                raise NotFoundError(f"Track {track_id} was not found")
            if not track.locations:
                raise ValidationError(f"Track {track_id} has no locations to analyze")

            location = track.locations[0]
            meta = dict(location.external_metadata or {})

            if has_local_track_analysis(track) or has_analysis_metadata(meta):
                return track

            candidate = TrackCandidate(
                uri=location.uri,
                title=track.title,
                artist=track.artist,
                album=track.album,
                duration_seconds=track.duration_seconds,
                extra=meta,
            )

            preview_url = meta.get("preview_url")
            if preview_url and candidate.bpm is None:
                try:
                    preview_result = analyze_preview_url(preview_url, analyzer)
                    if preview_result.bpm is not None:
                        candidate.bpm = preview_result.bpm
                    if preview_result.musical_key:
                        candidate.musical_key = preview_result.musical_key
                    meta = apply_analysis_result(
                        meta,
                        ExternalTrackAnalysisResult.success(
                            {"provider": preview_result.pipeline, "tempo": preview_result.bpm},
                            provider=preview_result.pipeline,
                        ),
                        via="preview_manual",
                    )
                    track.upsert_analysis(
                        TrackAnalysis(
                            pipeline=preview_result.pipeline,
                            pipeline_version=preview_result.pipeline_version,
                            bpm=preview_result.bpm,
                            musical_key=preview_result.musical_key,
                            energy=preview_result.energy,
                            duration_seconds=preview_result.duration_seconds,
                        )
                    )
                except Exception as exc:
                    meta = apply_analysis_result(
                        meta,
                        ExternalTrackAnalysisResult.failure(f"preview analysis failed: {exc}"),
                        via="preview_manual",
                    )

            if self._external_track_analysis and candidate.bpm is None:
                ext_result = fetch_external_analysis(
                    self._external_track_analysis,
                    spotify_id=str(meta["spotify_id"]) if meta.get("spotify_id") else None,
                    isrc=str(meta["isrc"]) if meta.get("isrc") else None,
                    title=candidate.title,
                    artist=candidate.artist,
                )
                meta = apply_external_analysis_to_candidate(
                    meta,
                    candidate,
                    ext_result,
                    via="manual",
                )
                if ext_result.ok:
                    pipeline = ext_result.provider or "external"
                    track.upsert_analysis(
                        TrackAnalysis(
                            pipeline=pipeline,
                            pipeline_version="1",
                            bpm=candidate.bpm,
                            musical_key=candidate.musical_key,
                            energy=meta.get("spotify_energy"),
                            duration_seconds=candidate.duration_seconds,
                        )
                    )

            track.upsert_location(
                location.source_id,
                location.uri,
                location.available,
                external_metadata=meta,
            )
            uow.tracks.save(track)
            uow.commit()
            return track
