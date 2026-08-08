from __future__ import annotations

from dj_library.application.models import TrackQuery
from dj_library.application.ports.analysis import AnalyzerRegistryPort
from dj_library.application.ports.external_analysis import ExternalTrackAnalysisPort
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.track_analysis_tracking import has_analysis_metadata, has_local_track_analysis
from dj_library.application.use_cases.tracks import AnalyzeTrack


class AnalyzeMissingTracks:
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

    def execute(self, *, limit: int = 50) -> dict:
        limit = max(1, min(limit, 100))
        analyzer = AnalyzeTrack(
            uow_factory=self._uow_factory,
            analyzer_registry=self._analyzer_registry,
            analyzer_name=self._analyzer_name,
            external_track_analysis=self._external_track_analysis,
        )
        with self._uow_factory() as uow:
            candidates, _ = uow.tracks.list(
                TrackQuery(has_analysis=False, limit=limit, offset=0)
            )
            track_ids = [
                t.id
                for t in candidates
                if t.id is not None and not has_local_track_analysis(t)
            ]

        analyzed = 0
        skipped = 0
        failed = 0
        errors: list[str] = []
        for track_id in track_ids:
            try:
                before = self._get_track_meta(track_id)
                if before and has_analysis_metadata(before):
                    skipped += 1
                    continue
                result = analyzer.execute(track_id)
                meta = result.locations[0].external_metadata if result.locations else {}
                if result.effective_bpm is not None or has_analysis_metadata(meta):
                    analyzed += 1
                else:
                    failed += 1
                    errors.append(f"Track {track_id}: no BPM/key after analysis")
            except Exception as exc:
                failed += 1
                errors.append(f"Track {track_id}: {exc}")

        return {
            "requested": len(track_ids),
            "analyzed": analyzed,
            "skipped": skipped,
            "failed": failed,
            "errors": errors[:20],
        }

    def _get_track_meta(self, track_id: int) -> dict | None:
        with self._uow_factory() as uow:
            track = uow.tracks.get(track_id)
            if not track or not track.locations:
                return None
            return track.locations[0].external_metadata
