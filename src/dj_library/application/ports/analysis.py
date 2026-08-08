from pathlib import Path
from typing import Protocol

from dj_library.application.models import AnalysisResult


class AnalyzerPort(Protocol):
    name: str
    version: str

    def analyze(self, path: Path) -> AnalysisResult: ...


class AnalyzerRegistryPort(Protocol):
    def get(self, name: str) -> AnalyzerPort: ...

    def available(self) -> list[str]: ...


class ContentHasherPort(Protocol):
    def hash(self, path: Path) -> str: ...
