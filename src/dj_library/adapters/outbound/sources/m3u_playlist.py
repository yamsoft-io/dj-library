from pathlib import Path

from dj_library.application.models import TrackCandidate
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind

from .common import path_to_uri, resolve_path


class M3uPlaylistSourceReader:
    kind = SourceKind.M3U_PLAYLIST

    def discover(self, source: LibrarySource):
        playlist = Path(source.location).expanduser().resolve()
        for line in playlist.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "://" in line:
                yield TrackCandidate(uri=line)
            else:
                path = resolve_path(line, playlist.parent)
                yield TrackCandidate(uri=path_to_uri(path), local_path=path)
