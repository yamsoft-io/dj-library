from __future__ import annotations

from dj_library.application.models import TrackQuery
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.dj_builder_rules import (
    collect_crate_pool_track_ids,
    find_matching_tracks_for_crate,
    resolve_combined_bpm_window,
)
from dj_library.application.services.usage import enforce_playlist_limit
from dj_library.domain.entities import Crate, CrateTrackEntry, Playlist, Track, utc_now
from dj_library.domain.exceptions import NotFoundError, ValidationError


class CreateCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        name: str,
        *,
        description: str | None = None,
        genre: str | None = None,
        bpm_min: float | None = None,
        bpm_max: float | None = None,
        energy_focus: str | None = None,
    ) -> Crate:
        if not name.strip():
            raise ValidationError("Crate name is required")
        with self._uow_factory() as uow:
            crate = Crate(
                name=name.strip(),
                description=description,
                genre=genre,
                bpm_min=bpm_min,
                bpm_max=bpm_max,
                energy_focus=energy_focus,
                workspace_id=uow.workspace_id,
            )
            uow.crates.add(crate)
            uow.commit()
            return uow.crates.get(crate.id or 0, uow.workspace_id) or crate


class ListCrates:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[Crate]:
        with self._uow_factory() as uow:
            return uow.crates.list(uow.workspace_id)


class GetCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int) -> Crate:
        with self._uow_factory() as uow:
            crate = uow.crates.get(crate_id, uow.workspace_id)
            if not crate:
                raise NotFoundError(f"Crate {crate_id} was not found")
            return crate


class UpdateCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        crate_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
        genre: str | None = None,
        bpm_min: float | None = None,
        bpm_max: float | None = None,
        energy_focus: str | None = None,
        supplied_fields: set[str],
    ) -> Crate:
        with self._uow_factory() as uow:
            crate = uow.crates.get(crate_id, uow.workspace_id)
            if not crate:
                raise NotFoundError(f"Crate {crate_id} was not found")
            if "name" in supplied_fields:
                if not name or not name.strip():
                    raise ValidationError("Crate name is required")
                crate.name = name.strip()
            if "description" in supplied_fields:
                crate.description = description
            if "genre" in supplied_fields:
                crate.genre = genre
            if "bpm_min" in supplied_fields:
                crate.bpm_min = bpm_min
            if "bpm_max" in supplied_fields:
                crate.bpm_max = bpm_max
            if "energy_focus" in supplied_fields:
                crate.energy_focus = energy_focus
            crate.updated_at = utc_now()
            uow.crates.save(crate)
            uow.commit()
            return uow.crates.get(crate_id, uow.workspace_id) or crate


class DeleteCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int) -> None:
        with self._uow_factory() as uow:
            if not uow.crates.delete(crate_id, uow.workspace_id):
                raise NotFoundError(f"Crate {crate_id} was not found")
            uow.commit()


class AddTrackToCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int, track_id: int, notes: str | None = None) -> Crate:
        with self._uow_factory() as uow:
            crate = uow.crates.get(crate_id, uow.workspace_id)
            if not crate:
                raise NotFoundError(f"Crate {crate_id} was not found")
            track = uow.tracks.get(track_id)
            if not track:
                raise NotFoundError(f"Track {track_id} was not found")
            if any(entry.track_id == track_id for entry in crate.tracks):
                raise ValidationError("Track is already in this crate")
            crate.tracks.append(
                CrateTrackEntry(track_id=track_id, notes=notes.strip() if notes else None)
            )
            crate.updated_at = utc_now()
            uow.crates.save(crate)
            uow.commit()
            return uow.crates.get(crate_id, uow.workspace_id) or crate


class RemoveTrackFromCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int, track_id: int) -> Crate:
        with self._uow_factory() as uow:
            crate = uow.crates.get(crate_id, uow.workspace_id)
            if not crate:
                raise NotFoundError(f"Crate {crate_id} was not found")
            updated = [entry for entry in crate.tracks if entry.track_id != track_id]
            if len(updated) == len(crate.tracks):
                raise NotFoundError(f"Track {track_id} is not in crate {crate_id}")
            crate.tracks = updated
            crate.updated_at = utc_now()
            uow.crates.save(crate)
            uow.commit()
            return uow.crates.get(crate_id, uow.workspace_id) or crate


class AutoFillCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int, limit: int = 50) -> Crate:
        with self._uow_factory() as uow:
            crate = uow.crates.get(crate_id, uow.workspace_id)
            if not crate:
                raise NotFoundError(f"Crate {crate_id} was not found")
            in_crate = {entry.track_id for entry in crate.tracks}
            candidates, _ = uow.tracks.list(TrackQuery(limit=2000, offset=0))
            matches = find_matching_tracks_for_crate(
                candidates,
                crate,
                exclude_ids=in_crate,
                limit=limit,
            )
            for track in matches:
                crate.tracks.append(CrateTrackEntry(track_id=track.id or 0))
                in_crate.add(track.id or 0)
            if matches:
                crate.updated_at = utc_now()
                uow.crates.save(crate)
                uow.commit()
            return uow.crates.get(crate_id, uow.workspace_id) or crate


class PreviewCrateMatches:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int, limit: int = 30) -> list[Track]:
        with self._uow_factory() as uow:
            crate = uow.crates.get(crate_id, uow.workspace_id)
            if not crate:
                raise NotFoundError(f"Crate {crate_id} was not found")
            in_crate = {entry.track_id for entry in crate.tracks}
            candidates, _ = uow.tracks.list(TrackQuery(limit=2000, offset=0))
            return find_matching_tracks_for_crate(
                candidates,
                crate,
                exclude_ids=in_crate,
                limit=limit,
            )


def _validate_crate_ids(uow, crate_ids: list[int]) -> list[Crate]:
    crates: list[Crate] = []
    for crate_id in crate_ids:
        crate = uow.crates.get(crate_id, uow.workspace_id)
        if not crate:
            raise NotFoundError(f"Crate {crate_id} was not found")
        crates.append(crate)
    return crates


class CreateSetFromCrate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, crate_id: int, name: str | None = None) -> Playlist:
        return CreateSetFromCrates(self._uow_factory).execute([crate_id], name=name)


class CreateSetFromCrates:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        crate_ids: list[int],
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Playlist:
        if not crate_ids:
            raise ValidationError("At least one crate is required")
        with self._uow_factory() as uow:
            crates = _validate_crate_ids(uow, crate_ids)
            enforce_playlist_limit(uow)
            default_name = " + ".join(crate.name for crate in crates[:3])
            if len(crates) > 3:
                default_name += f" + {len(crates) - 3} more"
            playlist = Playlist(
                name=(name or f"{default_name} set").strip(),
                description=description or crates[0].description,
                workspace_id=uow.workspace_id,
                crate_id=crate_ids[0],
                crate_ids=list(dict.fromkeys(crate_ids)),
            )
            uow.playlists.add(playlist)
            uow.commit()
            result = uow.playlists.get(playlist.id or 0, uow.workspace_id)
            if not result:
                raise NotFoundError("Failed to create set from crates")
            return result


class LinkCratesToSet:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, crate_ids: list[int]) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            if crate_ids:
                _validate_crate_ids(uow, crate_ids)
            playlist.crate_ids = list(dict.fromkeys(crate_ids))
            playlist.crate_id = crate_ids[0] if crate_ids else None
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return uow.playlists.get(playlist_id, uow.workspace_id) or playlist


class GetSetCratePool:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> dict:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            crate_ids = playlist.crate_ids or ([playlist.crate_id] if playlist.crate_id else [])
            crates = _validate_crate_ids(uow, crate_ids) if crate_ids else []
            bpm_min, bpm_max = resolve_combined_bpm_window(crates)
            track_ids = sorted(collect_crate_pool_track_ids(crates))
            return {
                "playlist_id": playlist_id,
                "crate_ids": crate_ids,
                "track_ids": track_ids,
                "bpm_min": bpm_min,
                "bpm_max": bpm_max,
                "track_count": len(track_ids),
            }
