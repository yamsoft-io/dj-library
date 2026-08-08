from pathlib import Path
from typing import Protocol

from dj_library.domain.entities import Track


class ExporterPort(Protocol):
    format: str

    def export(self, tracks: list[Track], destination: Path, playlist_name: str) -> Path: ...


class ExporterRegistryPort(Protocol):
    def get(self, format_name: str) -> ExporterPort: ...

    def available(self) -> list[str]: ...
