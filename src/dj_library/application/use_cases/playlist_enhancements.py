from __future__ import annotations

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.mix_evaluation import evaluate_track_transition
from dj_library.application.services.track_display import track_energy
from dj_library.domain.entities import PlaylistTrackEntry, utc_now
from dj_library.domain.exceptions import NotFoundError, ValidationError


def _transition_score(result: dict) -> float:
    status = result["status"]
    harmonic = 1.0 if status == "good" else 0.5 if status == "unknown" else 0.15
    rel = result.get("bpm_relationship")
    bpm_bonus = {
        "same": 0.3,
        "close": 0.25,
        "half_time": 0.2,
        "double_time": 0.2,
        "large_jump": 0.0,
    }.get(rel, 0.1)
    return harmonic + bpm_bonus


def _energy_penalty(prev_track, next_track) -> float:
    prev_energy = track_energy(prev_track)
    next_energy = track_energy(next_track)
    if prev_energy is None or next_energy is None:
        return 0.0
    return abs(next_energy - prev_energy) * 0.5


class UpdatePlaylistTrackNotes:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, track_id: int, notes: str | None) -> None:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            updated = False
            for entry in playlist.tracks:
                if entry.track_id == track_id:
                    entry.notes = notes.strip() if notes else None
                    updated = True
                    break
            if not updated:
                raise NotFoundError(f"Track {track_id} is not in playlist {playlist_id}")
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()


class OptimizePlaylistOrder:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> list[int]:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            entries = sorted(playlist.tracks, key=lambda e: e.position)
            if len(entries) <= 2:
                return [e.track_id for e in entries]

            tracks = {e.track_id: uow.tracks.get(e.track_id) for e in entries}
            if any(t is None for t in tracks.values()):
                raise ValidationError("Playlist contains missing tracks")

            ordered_ids = [entries[0].track_id]
            remaining = {e.track_id for e in entries[1:]}

            while remaining:
                last_id = ordered_ids[-1]
                last_track = tracks[last_id]
                best_id = max(
                    remaining,
                    key=lambda candidate_id: (
                        _transition_score(
                            evaluate_track_transition(last_track, tracks[candidate_id])
                        )
                        - _energy_penalty(last_track, tracks[candidate_id])
                    ),
                )
                ordered_ids.append(best_id)
                remaining.remove(best_id)

            by_track = {entry.track_id: entry for entry in playlist.tracks}
            playlist.tracks = [
                PlaylistTrackEntry(
                    id=by_track[track_id].id,
                    track_id=track_id,
                    position=index,
                    notes=by_track[track_id].notes,
                )
                for index, track_id in enumerate(ordered_ids)
            ]
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return ordered_ids
