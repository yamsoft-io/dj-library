from __future__ import annotations

from typing import Any

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.track_display import track_camelot, track_energy
from dj_library.domain.exceptions import NotFoundError


def _section_label(position_ratio: float, bpm: float | None, energy: float | None) -> str:
    if position_ratio < 0.2:
        return "warm-up"
    if position_ratio > 0.85:
        return "cool-down"
    if energy is not None and energy >= 0.75:
        return "peak"
    if bpm is not None and bpm >= 128:
        return "peak"
    if position_ratio < 0.5:
        return "build"
    return "peak"


class GetPlaylistEnergyArc:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> dict[str, Any]:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            entries = sorted(playlist.tracks, key=lambda e: e.position)
            points: list[dict[str, Any]] = []
            for index, entry in enumerate(entries):
                track = uow.tracks.get(entry.track_id)
                if not track:
                    continue
                energy = track_energy(track)
                bpm = track.effective_bpm
                ratio = index / max(len(entries) - 1, 1)
                points.append(
                    {
                        "track_id": track.id,
                        "position": index,
                        "title": track.title,
                        "bpm": bpm,
                        "energy": energy,
                        "camelot": track_camelot(track),
                        "section": _section_label(ratio, bpm, energy),
                    }
                )
            sections: list[dict[str, Any]] = []
            if points:
                current = points[0]["section"]
                start = 0
                for i, point in enumerate(points):
                    if point["section"] != current:
                        sections.append(
                            {
                                "label": current,
                                "from_position": start,
                                "to_position": i - 1,
                            }
                        )
                        current = point["section"]
                        start = i
                sections.append(
                    {
                        "label": current,
                        "from_position": start,
                        "to_position": len(points) - 1,
                    }
                )
            return {
                "playlist_id": playlist_id,
                "points": points,
                "sections": sections,
            }
