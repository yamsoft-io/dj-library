from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class TrackCandidate:
    uri: str
    local_path: Path | None = None
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    genre: str | None = None
    duration_seconds: float | None = None
    bpm: float | None = None
    musical_key: str | None = None
    source_fingerprint: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AnalysisResult:
    pipeline: str
    pipeline_version: str
    embedded: dict[str, str] = field(default_factory=dict)
    bpm: float | None = None
    bpm_confidence: float | None = None
    musical_key: str | None = None
    key_confidence: float | None = None
    loudness_db: float | None = None
    energy: float | None = None
    duration_seconds: float | None = None


@dataclass(slots=True)
class ExternalTrackAnalysisResult:
    data: dict | None = None
    error: str | None = None
    status_code: int | None = None
    provider: str | None = None

    @property
    def ok(self) -> bool:
        return self.data is not None

    @classmethod
    def success(cls, data: dict, provider: str | None = None) -> ExternalTrackAnalysisResult:
        return cls(data=data, provider=provider)

    @classmethod
    def failure(
        cls,
        error: str,
        status_code: int | None = None,
        provider: str | None = None,
    ) -> ExternalTrackAnalysisResult:
        return cls(error=error, status_code=status_code, provider=provider)


@dataclass(slots=True)
class IngestOutcome:
    action: str
    analysis_failed: bool = False
    analysis_message: str | None = None


@dataclass(slots=True)
class TrackQuery:
    search: str | None = None
    source_id: int | None = None
    available: bool | None = None
    bpm_min: float | None = None
    bpm_max: float | None = None
    key: str | None = None
    has_analysis: bool | None = None
    sort_by: str = "artist"
    sort_dir: str = "asc"
    limit: int = 100
    offset: int = 0


@dataclass(slots=True)
class UserMetadataPatch:
    rating: int | None = None
    energy_override: float | None = None
    bpm_override: float | None = None
    key_override: str | None = None
    tags: set[str] | None = None
    notes: str | None = None
    supplied_fields: set[str] = field(default_factory=set)


@dataclass(slots=True)
class ExportCommand:
    format: str
    destination: Path
    playlist_name: str = "DJ Library Copilot"
    source_id: int | None = None
    playlist_id: int | None = None
