from pathlib import Path

from dj_library.application.models import TrackCandidate
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind

from .common import path_to_uri


class LocalFolderSourceReader:
    kind = SourceKind.LOCAL_FOLDER
    default_extensions = {".mp3", ".m4a", ".aac", ".wav", ".aiff", ".aif", ".flac", ".ogg"}

    def discover(self, source: LibrarySource):
        root = Path(source.location).expanduser().resolve()
        if not root.is_dir():
            raise NotADirectoryError(root)
        recursive = bool(source.config.get("recursive", True))
        extensions = {
            value.lower() if str(value).startswith(".") else f".{str(value).lower()}"
            for value in source.config.get("extensions", self.default_extensions)
        }
        iterator = root.rglob("*") if recursive else root.glob("*")
        for path in iterator:
            if path.is_file() and path.suffix.lower() in extensions:
                resolved = path.resolve()
                yield TrackCandidate(uri=path_to_uri(resolved), local_path=resolved)
