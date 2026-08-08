from __future__ import annotations

from datetime import datetime, timedelta, timezone

from dj_library.application.models import TrackQuery
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.dj_builder_rules import (
    collect_crate_pool_track_ids,
    resolve_combined_bpm_window,
    resolve_crate_bpm_window,
    score_next_track,
)
from dj_library.application.services.track_display import track_camelot
from dj_library.domain.entities import Track
from dj_library.domain.exceptions import NotFoundError


def _track_energy(track: Track) -> float | None:
    latest = track.latest_analysis
    if latest and latest.energy is not None:
        return latest.energy
    for loc in track.locations:
        meta = loc.external_metadata or {}
        raw = meta.get("spotify_energy") or meta.get("energy")
        if raw is not None:
            value = float(raw)
            return value / 100 if value > 1 else value
    return None


class SuggestTracksForSet:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, limit: int = 5) -> list[Track]:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            in_set = {e.track_id for e in playlist.tracks}
            if not in_set:
                return []
            entries = sorted(playlist.tracks, key=lambda e: e.position)
            anchor_id = entries[-1].track_id
            anchor = uow.tracks.get(anchor_id)
            if not anchor:
                return []

            bpm_min, bpm_max = None, None
            crate_pool: set[int] | None = None
            crate_ids = playlist.crate_ids or (
                [playlist.crate_id] if playlist.crate_id else []
            )
            crates = []
            for cid in crate_ids:
                crate = uow.crates.get(cid, uow.workspace_id)
                if crate:
                    crates.append(crate)
            if crates:
                bpm_min, bpm_max = resolve_combined_bpm_window(crates)
                crate_pool = collect_crate_pool_track_ids(crates)

            candidates, _ = uow.tracks.list(TrackQuery(limit=500, offset=0))
            scored: list[tuple[float, Track]] = []
            for candidate in candidates:
                if candidate.id in in_set:
                    continue
                if crate_pool is not None and candidate.id not in crate_pool:
                    continue
                score = score_next_track(
                    anchor,
                    candidate,
                    bpm_min=bpm_min,
                    bpm_max=bpm_max,
                )
                if score > 0.15:
                    scored.append((score, candidate))
            scored.sort(key=lambda item: (-item[0], item[1].title))
            return [t for _, t in scored[:limit]]


class ListHiddenGems:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, limit: int = 10) -> list[Track]:
        with self._uow_factory() as uow:
            all_playlists = uow.playlists.list(uow.workspace_id)
            used_ids: set[int] = set()
            for pl in all_playlists:
                for entry in pl.tracks:
                    used_ids.add(entry.track_id)
            tracks, _ = uow.tracks.list(TrackQuery(limit=1000, offset=0))
            gems: list[tuple[int, Track]] = []
            for track in tracks:
                if track.id in used_ids:
                    continue
                rating = track.user_metadata.rating if track.user_metadata else None
                if rating is not None and rating >= 4:
                    gems.append((rating, track))
                elif track.effective_bpm and track_camelot(track):
                    gems.append((3, track))
            gems.sort(key=lambda item: (-item[0], item[1].title))
            return [t for _, t in gems[:limit]]


class ListStaleTracks:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, days: int = 90, limit: int = 20) -> list[Track]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        with self._uow_factory() as uow:
            all_playlists = uow.playlists.list(uow.workspace_id)
            recent_ids: set[int] = set()
            for pl in all_playlists:
                if pl.updated_at >= cutoff:
                    for entry in pl.tracks:
                        recent_ids.add(entry.track_id)
            tracks, _ = uow.tracks.list(TrackQuery(limit=1000, offset=0))
            stale = [t for t in tracks if t.id not in recent_ids]
            stale.sort(key=lambda t: t.updated_at)
            return stale[:limit]
