from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from dj_library.domain.entities import ImportJob, LibrarySource, Track
from dj_library.domain.enums import ImportJobStatus, SourceKind


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SourceCreateRequest(ApiModel):
    name: str
    kind: SourceKind
    location: str
    config: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class SourcePatchRequest(ApiModel):
    name: str | None = None
    location: str | None = None
    config: dict[str, Any] | None = None
    enabled: bool | None = None


class SourceResponse(ApiModel):
    id: int
    name: str
    kind: SourceKind
    location: str
    config: dict[str, Any]
    enabled: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, source: LibrarySource):
        return cls.model_validate(source)


class ImportJobCreateRequest(ApiModel):
    source_id: int
    analyze: bool = True
    dry_run: bool = False
    batch_size: int | None = None
    run_sync: bool = False


class ImportJobResponse(ApiModel):
    id: int
    source_id: int
    analyze: bool
    dry_run: bool
    batch_size: int
    status: ImportJobStatus
    discovered: int
    inserted: int
    updated: int
    linked: int
    skipped: int
    failed: int
    analysis_failed: int
    errors: list[str]
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    @classmethod
    def from_domain(cls, job: ImportJob):
        return cls.model_validate(job)


class TrackLocationResponse(ApiModel):
    id: int | None
    source_id: int
    uri: str
    available: bool
    external_metadata: dict[str, Any] = Field(default_factory=dict)
    preview_url: str | None = None
    first_seen_at: datetime
    last_seen_at: datetime

    @classmethod
    def from_domain(cls, location):
        meta = dict(location.external_metadata or {})
        preview = meta.get("preview_url")
        return cls(
            id=location.id,
            source_id=location.source_id,
            uri=location.uri,
            available=location.available,
            external_metadata=meta,
            preview_url=preview,
            first_seen_at=location.first_seen_at,
            last_seen_at=location.last_seen_at,
        )


class TrackAnalysisResponse(ApiModel):
    id: int | None
    pipeline: str
    pipeline_version: str
    bpm: float | None
    bpm_confidence: float | None
    musical_key: str | None
    key_confidence: float | None
    loudness_db: float | None
    energy: float | None
    duration_seconds: float | None
    analyzed_at: datetime


class UserMetadataResponse(ApiModel):
    rating: int | None
    energy_override: float | None
    bpm_override: float | None
    key_override: str | None
    tags: set[str]
    notes: str | None


class TrackResponse(ApiModel):
    id: int
    content_hash: str | None
    title: str
    artist: str | None
    album: str | None
    genre: str | None
    duration_seconds: float | None
    effective_bpm: float | None
    effective_key: str | None
    locations: list[TrackLocationResponse]
    analyses: list[TrackAnalysisResponse]
    user_metadata: UserMetadataResponse | None
    imported_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, track: Track):
        return cls(
            id=track.id,
            content_hash=track.content_hash,
            title=track.title,
            artist=track.artist,
            album=track.album,
            genre=track.genre,
            duration_seconds=track.duration_seconds,
            effective_bpm=track.effective_bpm,
            effective_key=track.effective_key,
            locations=[TrackLocationResponse.from_domain(item) for item in track.locations],
            analyses=[TrackAnalysisResponse.model_validate(item) for item in track.analyses],
            user_metadata=(
                UserMetadataResponse.model_validate(track.user_metadata)
                if track.user_metadata
                else None
            ),
            imported_at=track.imported_at,
            updated_at=track.updated_at,
        )


class TrackPageResponse(ApiModel):
    items: list[TrackResponse]
    total: int
    limit: int
    offset: int


class UserMetadataPatchRequest(ApiModel):
    rating: int | None = None
    energy_override: float | None = None
    bpm_override: float | None = None
    key_override: str | None = None
    tags: set[str] | None = None
    notes: str | None = None


class ExportRequest(ApiModel):
    format: str = "rekordbox_xml"
    destination: str = "./exports/rekordbox.xml"
    playlist_name: str = "DJ Library Copilot"
    source_id: int | None = None
    playlist_id: int | None = None


class PlaylistCreateRequest(ApiModel):
    name: str
    description: str | None = None
    crate_id: int | None = None
    crate_ids: list[int] = Field(default_factory=list)


class PlaylistCratesRequest(ApiModel):
    crate_ids: list[int] = Field(default_factory=list)


class CreateSetFromCratesRequest(ApiModel):
    name: str | None = None
    description: str | None = None
    crate_ids: list[int]


class PlaylistPatchRequest(ApiModel):
    name: str | None = None
    description: str | None = None


class PlaylistTrackAddRequest(ApiModel):
    track_id: int
    notes: str | None = None


class PlaylistReorderRequest(ApiModel):
    track_ids: list[int]


class PlaylistTrackNotesRequest(ApiModel):
    notes: str | None = None


class PlaylistOptimizeResponse(ApiModel):
    track_ids: list[int]


class AnalyzeMissingResponse(ApiModel):
    requested: int
    analyzed: int
    skipped: int
    failed: int
    errors: list[str]


class PlaylistTrackResponse(ApiModel):
    id: int | None
    track_id: int
    position: int
    notes: str | None = None


class PlaylistResponse(ApiModel):
    id: int
    name: str
    description: str | None
    share_token: str | None
    is_public: bool
    parent_playlist_id: int | None = None
    version_label: str | None = None
    version_number: int = 1
    crate_id: int | None = None
    crate_ids: list[int] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    tracks: list[PlaylistTrackResponse] = Field(default_factory=list)

    @classmethod
    def from_domain(cls, playlist):
        from dj_library.domain.entities import Playlist

        return cls(
            id=playlist.id,
            name=playlist.name,
            description=playlist.description,
            share_token=playlist.share_token,
            is_public=playlist.is_public,
            parent_playlist_id=playlist.parent_playlist_id,
            version_label=playlist.version_label,
            version_number=playlist.version_number,
            crate_id=playlist.crate_id,
            crate_ids=playlist.crate_ids,
            created_at=playlist.created_at,
            updated_at=playlist.updated_at,
            tracks=[
                PlaylistTrackResponse(
                    id=entry.id,
                    track_id=entry.track_id,
                    position=entry.position,
                    notes=entry.notes,
                )
                for entry in playlist.tracks
            ],
        )


class SharedPlaylistResponse(ApiModel):
    name: str
    description: str | None
    tracks: list[TrackResponse]


class CrateTrackResponse(ApiModel):
    id: int | None
    track_id: int
    notes: str | None
    added_at: datetime


class CrateCreateRequest(ApiModel):
    name: str
    description: str | None = None
    genre: str | None = None
    bpm_min: float | None = None
    bpm_max: float | None = None
    energy_focus: str | None = None


class CratePatchRequest(ApiModel):
    name: str | None = None
    description: str | None = None
    genre: str | None = None
    bpm_min: float | None = None
    bpm_max: float | None = None
    energy_focus: str | None = None


class CrateTrackAddRequest(ApiModel):
    track_id: int
    notes: str | None = None


class CrateCreateSetRequest(ApiModel):
    name: str | None = None


class CrateAutoFillRequest(ApiModel):
    limit: int = Field(default=50, le=200)


class CrateResponse(ApiModel):
    id: int
    name: str
    description: str | None
    genre: str | None
    bpm_min: float | None
    bpm_max: float | None
    energy_focus: str | None
    created_at: datetime
    updated_at: datetime
    tracks: list[CrateTrackResponse] = Field(default_factory=list)

    @classmethod
    def from_domain(cls, crate):
        return cls(
            id=crate.id,
            name=crate.name,
            description=crate.description,
            genre=crate.genre,
            bpm_min=crate.bpm_min,
            bpm_max=crate.bpm_max,
            energy_focus=crate.energy_focus,
            created_at=crate.created_at,
            updated_at=crate.updated_at,
            tracks=[
                CrateTrackResponse(
                    id=entry.id,
                    track_id=entry.track_id,
                    notes=entry.notes,
                    added_at=entry.added_at,
                )
                for entry in crate.tracks
            ],
        )


class SetHealthResponse(ApiModel):
    playlist_id: int
    crate_id: int | None = None
    crate_ids: list[int] = Field(default_factory=list)
    crate_pool_track_count: int = 0
    bpm_spread: dict[str, Any]
    bpm_window_ok: bool
    bpm_target: dict[str, Any]
    energy_cliffs: list[dict[str, Any]]
    large_bpm_jumps: list[dict[str, Any]]
    warnings: list[str]
    track_count: int
    tracks_with_key: int
    sections: list[dict[str, Any]] = Field(default_factory=list)


class SetCratePoolResponse(ApiModel):
    playlist_id: int
    crate_ids: list[int]
    track_ids: list[int]
    bpm_min: float | None
    bpm_max: float | None
    track_count: int


class AuthRegisterRequest(ApiModel):
    email: str
    password: str
    workspace_name: str | None = None


class AuthLoginRequest(ApiModel):
    email: str
    password: str


class AuthResponse(ApiModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    workspace_id: int
    email: str
    role: str = "editor"


class SpotifyAuthUrlResponse(ApiModel):
    url: str
    state: str


class SpotifyStatusResponse(ApiModel):
    configured: bool
    redirect_uri: str


class SpotifyPlaylistsRequest(ApiModel):
    refresh_token: str


class SpotifyPlaylistSummary(ApiModel):
    id: str
    name: str
    owner_id: str
    owner_name: str | None = None
    track_count: int | None = None
    url: str | None = None


class SpotifyTokenResponse(ApiModel):
    access_token: str
    refresh_token: str | None = None
    expires_in: int | None = None


class ExportResponse(ApiModel):
    path: str


class AdapterResponse(ApiModel):
    sources: list[str]
    analyzers: list[str]
    exporters: list[str]


class AppConfigResponse(ApiModel):
    require_auth: bool
    spotify_configured: bool


class MixGuideFeatureResponse(ApiModel):
    id: str
    title: str
    description: str
    reference_track: str


class MixGuideStatusResponse(ApiModel):
    id: str
    label: str
    symbol: str
    description: str


class MixGuideResponse(ApiModel):
    bpm_tolerance_percent: float
    camelot_rule: str
    features: list[MixGuideFeatureResponse]
    statuses: list[MixGuideStatusResponse]


class TransitionPairRequest(ApiModel):
    from_track_id: int
    to_track_id: int


class TransitionBatchRequest(ApiModel):
    pairs: list[TransitionPairRequest]


class TransitionResultResponse(ApiModel):
    from_track_id: int
    to_track_id: int
    status: str
    key_compatible: bool | None
    bpm_compatible: bool | None
    from_camelot: str | None = None
    to_camelot: str | None = None
    from_bpm: float | None = None
    to_bpm: float | None = None
    bpm_tolerance_percent: float
    pitch_adjust_percent: float | None = None
    summary: str


class CamelotWheelSlotResponse(ApiModel):
    key: str
    number: int
    mode: str
    hue: int
    is_active: bool
    is_compatible: bool


class CamelotWheelResponse(ApiModel):
    active_key: str | None
    compatible_keys: list[str]
    slots: list[CamelotWheelSlotResponse]
    hint: str


class BillingStatusResponse(ApiModel):
    subscription_tier: str
    limits: dict[str, int | bool]
    usage: dict[str, int]


class CheckoutSessionResponse(ApiModel):
    checkout_url: str | None
    session_id: str


class CustomerPortalResponse(ApiModel):
    portal_url: str


class EnergyArcPointResponse(ApiModel):
    track_id: int
    position: int
    title: str
    bpm: float | None
    energy: float | None
    camelot: str | None
    section: str


class EnergyArcSectionResponse(ApiModel):
    label: str
    from_position: int
    to_position: int


class EnergyArcResponse(ApiModel):
    playlist_id: int
    points: list[EnergyArcPointResponse]
    sections: list[EnergyArcSectionResponse]


class NotificationResponse(ApiModel):
    id: int | None
    kind: str
    title: str
    body: str | None
    read: bool
    created_at: datetime


class ProfileResponse(ApiModel):
    user_id: int | None
    email: str
    public_slug: str | None
    display_name: str | None = None
    bio: str | None
    genres: list[str]
    featured_playlist_ids: list[int]
    email_verified: bool


class ProfilePatchRequest(ApiModel):
    bio: str | None = None
    display_name: str | None = None
    genres: list[str] | None = None
    public_slug: str | None = None
    featured_playlist_ids: list[int] | None = None


class PublicFeaturedSetResponse(ApiModel):
    id: int | None
    name: str
    description: str | None
    share_token: str | None
    track_count: int


class PublicProfileResponse(ApiModel):
    slug: str
    display_name: str | None = None
    bio: str | None
    genres: list[str]
    featured_sets: list[PublicFeaturedSetResponse]


class VerifyEmailRequest(ApiModel):
    token: str


class PasswordResetRequest(ApiModel):
    email: str


class PasswordResetConfirmRequest(ApiModel):
    token: str
    new_password: str


class OAuthLoginRequest(ApiModel):
    provider: str
    oauth_id: str
    email: str
    workspace_name: str | None = None


class WorkspaceMemberResponse(ApiModel):
    user_id: int
    email: str
    role: str
    joined_at: datetime


class WorkspaceInviteCreateRequest(ApiModel):
    email: str
    role: str = "editor"


class WorkspaceInviteResponse(ApiModel):
    invite_token: str | None = None
    email: str | None = None
    role: str | None = None
    expires_at: datetime | None = None
    id: int | None = None
    created_at: datetime | None = None


class AcceptInviteRequest(ApiModel):
    token: str


class WorkspaceSummaryResponse(ApiModel):
    workspace_id: int
    workspace_name: str
    role: str
    joined_at: datetime


class WorkspaceSwitchRequest(ApiModel):
    workspace_id: int


class WorkspaceSwitchResponse(ApiModel):
    access_token: str
    workspace_id: int
    workspace_name: str
    role: str


class WorkspaceMemberRoleRequest(ApiModel):
    role: str


class DesktopAnalysisRequest(ApiModel):
    pipeline: str = "desktop-librosa"
    pipeline_version: str = "1.0"
    bpm: float | None = None
    bpm_confidence: float | None = None
    musical_key: str | None = None
    key_confidence: float | None = None
    loudness_db: float | None = None
    energy: float | None = None
    duration_seconds: float | None = None


class DesktopSyncTrackRequest(ApiModel):
    content_hash: str
    local_path: str
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    genre: str | None = None
    duration_seconds: float | None = None
    analysis: DesktopAnalysisRequest | None = None
    external_metadata: dict[str, Any] = Field(default_factory=dict)


class DesktopSyncRequest(ApiModel):
    device_id: str
    device_name: str | None = None
    source_name: str | None = None
    tracks: list[DesktopSyncTrackRequest]


class DesktopSyncResponse(ApiModel):
    inserted: int
    updated: int
    linked: int
    skipped: int
    failed: int
    errors: list[str]
