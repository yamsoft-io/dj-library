from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.usage import enforce_export_allowed
from dj_library.domain.exceptions import NotFoundError


class ExportLibrary:
    def __init__(
        self,
        uow_factory: UnitOfWorkFactoryPort,
        exporter_registry,
    ):
        self._uow_factory = uow_factory
        self._exporter_registry = exporter_registry

    def execute(self, command):
        with self._uow_factory() as uow:
            enforce_export_allowed(uow)
            if command.playlist_id is not None:
                playlist = uow.playlists.get(command.playlist_id, uow.workspace_id)
                if not playlist:
                    raise NotFoundError(f"Playlist {command.playlist_id} was not found")
                track_ids = [entry.track_id for entry in sorted(playlist.tracks, key=lambda e: e.position)]
                tracks = []
                for track_id in track_ids:
                    track = uow.tracks.get(track_id)
                    if track:
                        tracks.append(track)
                playlist_name = command.playlist_name or playlist.name
            elif command.source_id is not None:
                from dj_library.application.models import TrackQuery

                tracks, _ = uow.tracks.list(
                    TrackQuery(source_id=command.source_id, limit=1_000_000, offset=0)
                )
                playlist_name = command.playlist_name
            else:
                from dj_library.application.models import TrackQuery

                tracks, _ = uow.tracks.list(TrackQuery(limit=1_000_000, offset=0))
                playlist_name = command.playlist_name
        exporter = self._exporter_registry.get(command.format)
        return exporter.export(tracks, command.destination, playlist_name)
