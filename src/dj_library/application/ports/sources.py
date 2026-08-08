from collections.abc import Iterable
from typing import Protocol

from dj_library.application.models import TrackCandidate
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind


class SourceReaderPort(Protocol):
    kind: SourceKind

    def discover(self, source: LibrarySource) -> Iterable[TrackCandidate]: ...


class SourceRegistryPort(Protocol):
    def get(self, kind: SourceKind) -> SourceReaderPort: ...

    def available(self) -> list[str]: ...
