export type SourceKind =
  | 'local_folder'
  | 'csv_manifest'
  | 'm3u_playlist'
  | 'rekordbox_xml'
  | 'spotify_playlist'
  | 'spotify_liked'
  | 'itunes_xml'
  | 'desktop_agent'

export type ImportJobStatus =
  | 'queued'
  | 'running'
  | 'completed'
  | 'completed_with_errors'
  | 'dry_run'
  | 'failed'

export interface HealthResponse {
  status: string
}

export interface AdapterResponse {
  sources: string[]
  analyzers: string[]
  exporters: string[]
}

export interface SourceResponse {
  id: number
  name: string
  kind: SourceKind
  location: string
  config: Record<string, unknown>
  enabled: boolean
  created_at: string
  updated_at: string
}

export interface SourceCreateRequest {
  name: string
  kind: SourceKind
  location: string
  config?: Record<string, unknown>
  enabled?: boolean
}

export interface SourcePatchRequest {
  name?: string
  location?: string
  config?: Record<string, unknown>
  enabled?: boolean
}

export interface ImportJobResponse {
  id: number
  source_id: number
  analyze: boolean
  dry_run: boolean
  batch_size: number
  status: ImportJobStatus
  discovered: number
  inserted: number
  updated: number
  linked: number
  skipped: number
  failed: number
  analysis_failed: number
  errors: string[]
  created_at: string
  started_at: string | null
  completed_at: string | null
}

export interface ImportJobCreateRequest {
  source_id: number
  analyze?: boolean
  dry_run?: boolean
  batch_size?: number
  run_sync?: boolean
}

export interface TrackLocationResponse {
  id: number | null
  source_id: number
  uri: string
  available: boolean
  external_metadata: Record<string, unknown>
  preview_url: string | null
  first_seen_at: string
  last_seen_at: string
}

export interface TrackAnalysisResponse {
  id: number | null
  pipeline: string
  pipeline_version: string
  bpm: number | null
  bpm_confidence: number | null
  musical_key: string | null
  key_confidence: number | null
  loudness_db: number | null
  energy: number | null
  duration_seconds: number | null
  analyzed_at: string
}

export interface UserMetadataResponse {
  rating: number | null
  energy_override: number | null
  bpm_override: number | null
  key_override: string | null
  tags: string[]
  notes: string | null
}

export interface TrackResponse {
  id: number
  content_hash: string | null
  title: string
  artist: string | null
  album: string | null
  genre: string | null
  duration_seconds: number | null
  effective_bpm: number | null
  effective_key: string | null
  locations: TrackLocationResponse[]
  analyses: TrackAnalysisResponse[]
  user_metadata: UserMetadataResponse | null
  imported_at: string
  updated_at: string
}

export interface TrackPageResponse {
  items: TrackResponse[]
  total: number
  limit: number
  offset: number
}

export interface UserMetadataPatchRequest {
  rating?: number | null
  energy_override?: number | null
  bpm_override?: number | null
  key_override?: string | null
  tags?: string[] | null
  notes?: string | null
}

export interface ExportRequest {
  format?: string
  destination?: string
  playlist_name?: string
  source_id?: number | null
  playlist_id?: number | null
}

export interface PlaylistTrackResponse {
  id: number | null
  track_id: number
  position: number
  notes: string | null
}

export interface PlaylistResponse {
  id: number
  name: string
  description: string | null
  share_token: string | null
  is_public: boolean
  parent_playlist_id: number | null
  version_label: string | null
  version_number: number
  crate_id: number | null
  crate_ids: number[]
  created_at: string
  updated_at: string
  tracks: PlaylistTrackResponse[]
}

export interface SharedPlaylistResponse {
  name: string
  description: string | null
  tracks: TrackResponse[]
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user_id: number
  workspace_id: number
  email: string
  role?: string
}

export interface WorkspaceSummaryResponse {
  workspace_id: number
  workspace_name: string
  role: string
  joined_at: string
}

export interface WorkspaceSwitchResponse {
  access_token: string
  workspace_id: number
  workspace_name: string
  role: string
}

export interface SpotifyAuthUrlResponse {
  url: string
  state: string
}

export interface SpotifyStatusResponse {
  configured: boolean
  redirect_uri: string
}

export interface SpotifyPlaylistSummary {
  id: string
  name: string
  owner_id: string
  owner_name?: string | null
  track_count?: number | null
  url?: string | null
}

export interface SpotifyTokenResponse {
  access_token: string
  refresh_token?: string | null
  expires_in?: number | null
}

export interface ExportResponse {
  path: string
}

export interface AppConfigResponse {
  require_auth: boolean
  spotify_configured: boolean
}

export interface MixGuideFeature {
  id: string
  title: string
  description: string
  reference_track: string
}

export interface MixGuideStatus {
  id: string
  label: string
  symbol: string
  description: string
}

export interface MixGuideTip {
  id: string
  title: string
  body: string
}

export interface MixGuideResponse {
  bpm_tolerance_percent: number
  camelot_rule: string
  features: MixGuideFeature[]
  statuses: MixGuideStatus[]
  dj_tips?: MixGuideTip[]
}

export interface CrateTrackResponse {
  id: number | null
  track_id: number
  notes: string | null
  added_at: string
}

export interface CrateResponse {
  id: number
  name: string
  description: string | null
  genre: string | null
  bpm_min: number | null
  bpm_max: number | null
  energy_focus: string | null
  created_at: string
  updated_at: string
  tracks: CrateTrackResponse[]
}

export interface SetHealthResponse {
  playlist_id: number
  crate_id: number | null
  crate_ids: number[]
  crate_pool_track_count: number
  bpm_spread: {
    min: number | null
    max: number | null
    delta: number | null
    count_with_bpm: number
  }
  bpm_window_ok: boolean
  bpm_target: { min: number | null; max: number | null }
  energy_cliffs: Array<{
    position: number
    from_track_id: number
    to_track_id: number
    energy_delta: number
  }>
  large_bpm_jumps: Array<{
    position: number
    from_track_id: number
    to_track_id: number
    from_bpm: number | null
    to_bpm: number | null
    hint: string | null
  }>
  warnings: string[]
  track_count: number
  tracks_with_key: number
  sections: Array<{
    track_id: number
    position: number
    section: string
    camelot: string | null
  }>
}

export interface SetCratePoolResponse {
  playlist_id: number
  crate_ids: number[]
  track_ids: number[]
  bpm_min: number | null
  bpm_max: number | null
  track_count: number
}

export interface TransitionPairRequest {
  from_track_id: number
  to_track_id: number
}

export interface TransitionResult {
  from_track_id: number
  to_track_id: number
  status: 'good' | 'warn' | 'unknown'
  key_compatible: boolean | null
  bpm_compatible: boolean | null
  from_camelot: string | null
  to_camelot: string | null
  from_bpm: number | null
  to_bpm: number | null
  bpm_tolerance_percent: number
  pitch_adjust_percent: number | null
  summary: string
}

export interface AnalyzeMissingResponse {
  requested: number
  analyzed: number
  skipped: number
  failed: number
  errors: string[]
}

export interface CamelotWheelSlot {
  key: string
  number: number
  mode: string
  hue: number
  is_active: boolean
  is_compatible: boolean
}

export interface CamelotWheelResponse {
  active_key: string | null
  compatible_keys: string[]
  slots: CamelotWheelSlot[]
  hint: string
}

export interface BillingStatusResponse {
  subscription_tier: string
  limits: Record<string, number | boolean>
  usage: Record<string, number>
}

export interface ProfileResponse {
  user_id: number | null
  email: string
  public_slug: string | null
  display_name: string | null
  bio: string | null
  genres: string[]
  featured_playlist_ids: number[]
  email_verified: boolean
}

export interface ProfilePatchRequest {
  bio?: string | null
  display_name?: string | null
  genres?: string[]
  public_slug?: string | null
  featured_playlist_ids?: number[]
}

export interface PublicFeaturedSet {
  id: number | null
  name: string
  description: string | null
  share_token: string | null
  track_count: number
}

export interface PublicProfileResponse {
  slug: string
  display_name?: string | null
  bio: string | null
  genres: string[]
  featured_sets: PublicFeaturedSet[]
}

export interface WorkspaceMemberResponse {
  user_id: number
  email: string
  role: string
  joined_at: string
}

export interface WorkspaceInviteResponse {
  id?: number | null
  invite_token?: string | null
  email?: string | null
  role?: string | null
  expires_at?: string | null
  created_at?: string | null
}

export interface NotificationResponse {
  id: number | null
  kind: string
  title: string
  body: string | null
  read: boolean
  created_at: string
}

export interface EnergyArcPoint {
  track_id: number
  position: number
  title: string
  bpm: number | null
  energy: number | null
  camelot: string | null
  section: string
}

export interface EnergyArcSection {
  label: string
  from_position: number
  to_position: number
}

export interface EnergyArcResponse {
  playlist_id: number
  points: EnergyArcPoint[]
  sections: EnergyArcSection[]
}

export interface OAuthLoginRequest {
  provider: string
  oauth_id: string
  email: string
  workspace_name?: string
}
