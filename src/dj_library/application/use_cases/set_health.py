from __future__ import annotations

from typing import Any

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.dj_builder_rules import (
    collect_crate_pool_track_ids,
    evaluate_set_health,
    resolve_combined_bpm_window,
    resolve_crate_bpm_window,
)
from dj_library.application.use_cases.set_energy import _section_label
from dj_library.domain.exceptions import NotFoundError


class GetSetHealth:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> dict[str, Any]:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            entries = sorted(playlist.tracks, key=lambda e: e.position)
            tracks = []
            for entry in entries:
                track = uow.tracks.get(entry.track_id)
                if track:
                    tracks.append(track)

            bpm_min, bpm_max = None, None
            crate_ids = playlist.crate_ids or (
                [playlist.crate_id] if playlist.crate_id else []
            )
            crates = []
            for crate_id in crate_ids:
                crate = uow.crates.get(crate_id, uow.workspace_id)
                if crate:
                    crates.append(crate)
            if crates:
                bpm_min, bpm_max = resolve_combined_bpm_window(crates)
            elif playlist.crate_id:
                crate = uow.crates.get(playlist.crate_id, uow.workspace_id)
                if crate:
                    bpm_min, bpm_max = resolve_crate_bpm_window(crate)

            health = evaluate_set_health(tracks, bpm_min=bpm_min, bpm_max=bpm_max)
            sections = []
            for index, track in enumerate(tracks):
                from dj_library.application.services.track_display import (
                    track_camelot,
                    track_energy,
                )

                ratio = index / max(len(tracks) - 1, 1)
                sections.append(
                    {
                        "track_id": track.id,
                        "position": index,
                        "section": _section_label(
                            ratio, track.effective_bpm, track_energy(track)
                        ),
                        "camelot": track_camelot(track),
                    }
                )
            health["sections"] = sections
            health["crate_id"] = crate_ids[0] if crate_ids else playlist.crate_id
            health["crate_ids"] = crate_ids
            health["crate_pool_track_count"] = len(collect_crate_pool_track_ids(crates))
            health["playlist_id"] = playlist_id
            return health
