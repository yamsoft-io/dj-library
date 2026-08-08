import secrets

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.usage import enforce_playlist_limit
from dj_library.domain.entities import Playlist, PlaylistTrackEntry, utc_now
from dj_library.domain.exceptions import NotFoundError, ValidationError


class CreatePlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        name: str,
        description: str | None = None,
        crate_id: int | None = None,
        crate_ids: list[int] | None = None,
    ) -> Playlist:
        if not name.strip():
            raise ValidationError("Playlist name is required")
        linked_ids = list(dict.fromkeys(crate_ids or ([crate_id] if crate_id else [])))
        with self._uow_factory() as uow:
            enforce_playlist_limit(uow)
            for cid in linked_ids:
                crate = uow.crates.get(cid, uow.workspace_id)
                if not crate:
                    raise NotFoundError(f"Crate {cid} was not found")
            playlist = Playlist(
                name=name.strip(),
                description=description,
                workspace_id=uow.workspace_id,
                crate_id=linked_ids[0] if linked_ids else None,
                crate_ids=linked_ids,
            )
            uow.playlists.add(playlist)
            uow.commit()
            return uow.playlists.get(playlist.id or 0, uow.workspace_id) or playlist


class ListPlaylists:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[Playlist]:
        with self._uow_factory() as uow:
            return uow.playlists.list(uow.workspace_id)


class GetPlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            return playlist


class GetSharedPlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, share_token: str) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get_by_share_token(share_token)
            if not playlist:
                raise NotFoundError("Shared playlist was not found")
            return playlist


class UpdatePlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        playlist_id: int,
        *,
        name: str | None = None,
        description: str | None = None,
        supplied_fields: set[str],
    ) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            if "name" in supplied_fields:
                if not name or not name.strip():
                    raise ValidationError("Playlist name is required")
                playlist.name = name.strip()
            if "description" in supplied_fields:
                playlist.description = description
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return playlist


class DeletePlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> None:
        with self._uow_factory() as uow:
            if not uow.playlists.delete(playlist_id, uow.workspace_id):
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            uow.commit()


class AddTrackToPlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, track_id: int, notes: str | None = None) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            track = uow.tracks.get(track_id)
            if not track:
                raise NotFoundError(f"Track {track_id} was not found")
            if any(entry.track_id == track_id for entry in playlist.tracks):
                raise ValidationError("Track is already in the playlist")
            position = max((entry.position for entry in playlist.tracks), default=-1) + 1
            playlist.tracks.append(
                PlaylistTrackEntry(track_id=track_id, position=position, notes=notes)
            )
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return uow.playlists.get(playlist_id, uow.workspace_id) or playlist


class RemoveTrackFromPlaylist:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, track_id: int) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            playlist.tracks = [entry for entry in playlist.tracks if entry.track_id != track_id]
            for index, entry in enumerate(sorted(playlist.tracks, key=lambda e: e.position)):
                entry.position = index
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return uow.playlists.get(playlist_id, uow.workspace_id) or playlist


class ReorderPlaylistTracks:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, track_ids: list[int]) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            by_track = {entry.track_id: entry for entry in playlist.tracks}
            if set(track_ids) != set(by_track.keys()):
                raise ValidationError("track_ids must include every track in the playlist")
            playlist.tracks = [
                PlaylistTrackEntry(
                    id=by_track[track_id].id,
                    track_id=track_id,
                    position=index,
                    notes=by_track[track_id].notes,
                )
                for index, track_id in enumerate(track_ids)
            ]
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return uow.playlists.get(playlist_id, uow.workspace_id) or playlist


class EnablePlaylistSharing:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int, regenerate: bool = False) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            playlist.is_public = True
            if regenerate or not playlist.share_token:
                playlist.share_token = secrets.token_urlsafe(24)
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return playlist


class DisablePlaylistSharing:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, playlist_id: int) -> Playlist:
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            playlist.is_public = False
            playlist.updated_at = utc_now()
            uow.playlists.save(playlist)
            uow.commit()
            return playlist


class CreatePlaylistVersion:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        playlist_id: int,
        version_label: str | None = None,
        drop_skipped: bool = False,
        performance_id: int | None = None,
    ) -> Playlist:
        with self._uow_factory() as uow:
            source = uow.playlists.get(playlist_id, uow.workspace_id)
            if not source:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            skip_track_ids: set[int] = set()
            if drop_skipped and performance_id:
                skip_track_ids = uow.tier2.get_skip_track_ids(performance_id)
            version_number = source.version_number + 1
            label = version_label or f"{source.name} v{version_number}"
            entries = sorted(source.tracks, key=lambda t: t.position)
            if skip_track_ids:
                entries = [e for e in entries if e.track_id not in skip_track_ids]
            new_playlist = Playlist(
                name=label,
                description=source.description,
                workspace_id=uow.workspace_id,
                parent_playlist_id=source.id,
                version_label=label,
                version_number=version_number,
                tracks=[
                    PlaylistTrackEntry(track_id=entry.track_id, position=idx, notes=entry.notes)
                    for idx, entry in enumerate(entries)
                ],
            )
            uow.playlists.add(new_playlist)
            uow.commit()
            return uow.playlists.get(new_playlist.id or 0, uow.workspace_id) or new_playlist
