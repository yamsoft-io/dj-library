from __future__ import annotations

from dj_library.application.models import TrackQuery
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.pitch_notation import bpm_compatible, camelot_compatible
from dj_library.application.services.track_display import track_camelot, track_energy
from dj_library.domain.entities import Track
from dj_library.domain.exceptions import NotFoundError


class ListCompatibleTracks:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        track_id: int,
        *,
        bpm_tolerance: float = 6.0,
        limit: int = 20,
    ) -> list[Track]:
        with self._uow_factory() as uow:
            source_track = uow.tracks.get(track_id)
            if not source_track:
                raise NotFoundError(f"Track {track_id} was not found")
            source_bpm = source_track.effective_bpm
            source_camelot = track_camelot(source_track)
            candidates, _ = uow.tracks.list(TrackQuery(limit=1000, offset=0))
            compatible: list[Track] = []
            for candidate in candidates:
                if candidate.id == track_id:
                    continue
                candidate_camelot = track_camelot(candidate)
                key_ok = (
                    camelot_compatible(source_camelot, candidate_camelot)
                    if source_camelot and candidate_camelot
                    else True
                )
                bpm_ok = (
                    bpm_compatible(source_bpm, candidate.effective_bpm, bpm_tolerance)
                    if source_bpm
                    else True
                )
                if key_ok and bpm_ok:
                    compatible.append(candidate)
                if len(compatible) >= limit:
                    break
            return compatible
