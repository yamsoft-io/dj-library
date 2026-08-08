from __future__ import annotations

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.track_display import track_energy
from dj_library.domain.entities import PlaylistTrackEntry, utc_now
from dj_library.domain.exceptions import NotFoundError


class BalancePlaylistEnergy:
    """Reorder set to smooth energy jumps while keeping opening track."""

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
            ordered_ids = [entries[0].track_id]
            remaining = {e.track_id for e in entries[1:]}

            while remaining:
                last_id = ordered_ids[-1]
                last_energy = track_energy(tracks[last_id]) or 0.5
                best_id = min(
                    remaining,
                    key=lambda candidate_id: abs(
                        (track_energy(tracks[candidate_id]) or 0.5) - last_energy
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
