from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .enums import ImportJobStatus, SourceKind


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class TrackLocation:
    source_id: int
    uri: str
    id: int | None = None
    available: bool = True
    external_metadata: dict[str, Any] = field(default_factory=dict)
    first_seen_at: datetime = field(default_factory=utc_now)
    last_seen_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class TrackAnalysis:
    pipeline: str
    pipeline_version: str
    bpm: float | None = None
    bpm_confidence: float | None = None
    musical_key: str | None = None
    key_confidence: float | None = None
    loudness_db: float | None = None
    energy: float | None = None
    duration_seconds: float | None = None
    analyzed_at: datetime = field(default_factory=utc_now)
    id: int | None = None


@dataclass(slots=True)
class UserMetadata:
    rating: int | None = None
    energy_override: float | None = None
    bpm_override: float | None = None
    key_override: str | None = None
    tags: set[str] = field(default_factory=set)
    notes: str | None = None


@dataclass(slots=True)
class Track:
    title: str
    id: int | None = None
    content_hash: str | None = None
    artist: str | None = None
    album: str | None = None
    genre: str | None = None
    duration_seconds: float | None = None
    imported_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    locations: list[TrackLocation] = field(default_factory=list)
    analyses: list[TrackAnalysis] = field(default_factory=list)
    user_metadata: UserMetadata | None = None

    def apply_metadata(
        self,
        *,
        title: str | None = None,
        artist: str | None = None,
        album: str | None = None,
        genre: str | None = None,
        duration_seconds: float | None = None,
    ) -> None:
        if title:
            self.title = title
        if artist:
            self.artist = artist
        if album:
            self.album = album
        if genre:
            self.genre = genre
        if duration_seconds is not None:
            self.duration_seconds = duration_seconds
        self.updated_at = utc_now()

    def upsert_location(
        self,
        source_id: int,
        uri: str,
        available: bool,
        external_metadata: dict[str, Any] | None = None,
    ) -> None:
        existing = next(
            (item for item in self.locations if item.source_id == source_id and item.uri == uri),
            None,
        )
        if existing:
            existing.available = available
            existing.last_seen_at = utc_now()
            existing.source_id = source_id
            if external_metadata:
                existing.external_metadata = external_metadata
            return
        self.locations.append(
            TrackLocation(
                source_id=source_id,
                uri=uri,
                available=available,
                external_metadata=external_metadata or {},
            )
        )

    def upsert_analysis(self, analysis: TrackAnalysis) -> None:
        existing = next(
            (
                item
                for item in self.analyses
                if item.pipeline == analysis.pipeline
                and item.pipeline_version == analysis.pipeline_version
            ),
            None,
        )
        if existing:
            existing.bpm = analysis.bpm
            existing.bpm_confidence = analysis.bpm_confidence
            existing.musical_key = analysis.musical_key
            existing.key_confidence = analysis.key_confidence
            existing.loudness_db = analysis.loudness_db
            existing.energy = analysis.energy
            existing.duration_seconds = analysis.duration_seconds
            existing.analyzed_at = analysis.analyzed_at
        else:
            self.analyses.append(analysis)

    @property
    def latest_analysis(self) -> TrackAnalysis | None:
        return max(self.analyses, key=lambda value: value.analyzed_at, default=None)

    @property
    def effective_bpm(self) -> float | None:
        if self.user_metadata and self.user_metadata.bpm_override is not None:
            return self.user_metadata.bpm_override
        latest = self.latest_analysis
        return latest.bpm if latest else None

    @property
    def effective_key(self) -> str | None:
        if self.user_metadata and self.user_metadata.key_override:
            return self.user_metadata.key_override
        latest = self.latest_analysis
        return latest.musical_key if latest else None


@dataclass(slots=True)
class LibrarySource:
    name: str
    kind: SourceKind
    location: str
    config: dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    workspace_id: int = 1
    id: int | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class Workspace:
    name: str
    id: int | None = None
    subscription_tier: str = "free"
    stripe_customer_id: str | None = None
    stripe_subscription_id: str | None = None
    created_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class User:
    email: str
    password_hash: str
    workspace_id: int
    id: int | None = None
    created_at: datetime = field(default_factory=utc_now)
    email_verified: bool = False
    verification_token: str | None = None
    reset_token: str | None = None
    reset_token_expires: datetime | None = None
    oauth_provider: str | None = None
    oauth_id: str | None = None
    public_slug: str | None = None
    display_name: str | None = None
    bio: str | None = None
    genres: list[str] = field(default_factory=list)
    featured_playlist_ids: list[int] = field(default_factory=list)


@dataclass(slots=True)
class WorkspaceMember:
    workspace_id: int
    user_id: int
    role: str = "editor"
    joined_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class WorkspaceInvite:
    workspace_id: int
    email: str
    role: str = "editor"
    token: str = ""
    expires_at: datetime = field(default_factory=utc_now)
    id: int | None = None
    created_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class Notification:
    workspace_id: int
    kind: str
    title: str
    body: str | None = None
    user_id: int | None = None
    read: bool = False
    id: int | None = None
    created_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class PlaylistTrackEntry:
    track_id: int
    position: int
    notes: str | None = None
    id: int | None = None


@dataclass(slots=True)
class Playlist:
    name: str
    workspace_id: int = 1
    description: str | None = None
    share_token: str | None = None
    is_public: bool = False
    parent_playlist_id: int | None = None
    version_label: str | None = None
    version_number: int = 1
    crate_id: int | None = None
    crate_ids: list[int] = field(default_factory=list)
    id: int | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    tracks: list[PlaylistTrackEntry] = field(default_factory=list)


@dataclass(slots=True)
class CrateTrackEntry:
    track_id: int
    notes: str | None = None
    id: int | None = None
    added_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class Crate:
    name: str
    workspace_id: int
    description: str | None = None
    genre: str | None = None
    bpm_min: float | None = None
    bpm_max: float | None = None
    energy_focus: str | None = None
    id: int | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    tracks: list[CrateTrackEntry] = field(default_factory=list)


@dataclass(slots=True)
class ImportJob:
    source_id: int
    workspace_id: int = 1
    analyze: bool = True
    dry_run: bool = False
    batch_size: int = 250
    id: int | None = None
    status: ImportJobStatus = ImportJobStatus.QUEUED
    discovered: int = 0
    inserted: int = 0
    updated: int = 0
    linked: int = 0
    skipped: int = 0
    failed: int = 0
    analysis_failed: int = 0
    errors: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=utc_now)
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def start(self) -> None:
        self.status = ImportJobStatus.RUNNING
        self.started_at = utc_now()

    def complete(self) -> None:
        if self.dry_run:
            self.status = ImportJobStatus.DRY_RUN
        elif self.failed or self.analysis_failed:
            self.status = ImportJobStatus.COMPLETED_WITH_ERRORS
        else:
            self.status = ImportJobStatus.COMPLETED
        self.completed_at = utc_now()

    def fail(self, message: str) -> None:
        self.status = ImportJobStatus.FAILED
        self.errors.append(message)
        self.completed_at = utc_now()

    def add_analysis_failure(self, message: str, limit: int = 500) -> None:
        self.analysis_failed += 1
        if len(self.errors) < limit:
            self.errors.append(f"analysis: {message}")

    def add_error(self, message: str, limit: int = 500) -> None:
        self.failed += 1
        if len(self.errors) < limit:
            self.errors.append(message)


@dataclass(slots=True)
class SetPerformanceTrack:
    track_id: int
    position: int
    crowd_response: str
    notes: str | None = None


@dataclass(slots=True)
class SetPerformance:
    workspace_id: int
    playlist_id: int
    user_id: int
    performed_at: datetime
    id: int | None = None
    event_id: int | None = None
    event_name: str | None = None
    notes: str | None = None
    created_at: datetime = field(default_factory=utc_now)
    tracks: list[SetPerformanceTrack] = field(default_factory=list)


@dataclass(slots=True)
class SetTemplate:
    name: str
    workspace_id: int
    duration_minutes: int
    id: int | None = None
    description: str | None = None
    genre_constraints: list[str] = field(default_factory=list)
    target_track_count: int | None = None
    energy_profile: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class Event:
    name: str
    workspace_id: int
    id: int | None = None
    venue: str | None = None
    date: datetime | None = None
    duration_minutes: int | None = None
    genre_constraints: list[str] = field(default_factory=list)
    template_id: int | None = None
    playlist_id: int | None = None
    created_by: int | None = None
    created_at: datetime = field(default_factory=utc_now)
