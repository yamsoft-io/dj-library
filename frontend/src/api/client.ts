import { getAccessToken } from './auth'
import type {
  AdapterResponse,
  AppConfigResponse,
  AuthResponse,
  BillingStatusResponse,
  ExportRequest,
  ExportResponse,
  HealthResponse,
  ImportJobCreateRequest,
  ImportJobResponse,
  PlaylistResponse,
  SharedPlaylistResponse,
  SourceCreateRequest,
  SourcePatchRequest,
  SourceResponse,
  SpotifyAuthUrlResponse,
  SpotifyPlaylistSummary,
  SpotifyStatusResponse,
  SpotifyTokenResponse,
  TrackPageResponse,
  TrackResponse,
  MixGuideResponse,
  AnalyzeMissingResponse,
  CamelotWheelResponse,
  TransitionPairRequest,
  TransitionResult,
  UserMetadataPatchRequest,
  ProfileResponse,
  ProfilePatchRequest,
  PublicProfileResponse,
  WorkspaceMemberResponse,
  WorkspaceInviteResponse,
  WorkspaceSummaryResponse,
  WorkspaceSwitchResponse,
  NotificationResponse,
  EnergyArcResponse,
  OAuthLoginRequest,
  CrateResponse,
  SetHealthResponse,
  SetCratePoolResponse,
} from './types'

const BASE = '/api/v1'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getAccessToken()
  const response = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  })
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json()
      if (body?.detail) {
        message = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
      }
    } catch {
      // ignore
    }
    throw new Error(message)
  }
  if (response.status === 204) {
    return undefined as T
  }
  return response.json() as Promise<T>
}

export const api = {
  health: () => request<HealthResponse>('/health'),
  appConfig: () => request<AppConfigResponse>('/config'),
  mixGuide: (bpmTolerance?: number) => {
    const qs = bpmTolerance != null ? `?bpm_tolerance=${bpmTolerance}` : ''
    return request<MixGuideResponse>(`/mix/guide${qs}`)
  },
  camelotWheel: (params: { key?: string; track_id?: number }) => {
    const query = new URLSearchParams()
    if (params.key) query.set('key', params.key)
    if (params.track_id != null) query.set('track_id', String(params.track_id))
    const qs = query.toString()
    return request<CamelotWheelResponse>(`/mix/camelot-wheel${qs ? `?${qs}` : ''}`)
  },
  evaluateTransitions: (pairs: TransitionPairRequest[], bpmTolerance?: number) => {
    const qs = bpmTolerance != null ? `?bpm_tolerance=${bpmTolerance}` : ''
    return request<TransitionResult[]>(`/mix/transitions${qs}`, {
      method: 'POST',
      body: JSON.stringify({ pairs }),
    })
  },
  adapters: () => request<AdapterResponse>('/adapters'),
  billingStatus: () => request<BillingStatusResponse>('/billing/status'),
  createCheckout: () =>
    request<{ checkout_url: string | null; session_id: string }>('/billing/checkout', {
      method: 'POST',
    }),
  createBillingPortal: () =>
    request<{ portal_url: string }>('/billing/portal', { method: 'POST' }),
  startProTrial: () => request<Record<string, unknown>>('/billing/trial', { method: 'POST' }),

  getProfile: () => request<ProfileResponse>('/profile/me'),
  updateProfile: (body: ProfilePatchRequest) =>
    request<ProfileResponse>('/profile/me', { method: 'PATCH', body: JSON.stringify(body) }),
  getPublicProfile: (slug: string) =>
    request<PublicProfileResponse>(`/dj/${encodeURIComponent(slug)}`),

  listWorkspaceMembers: () => request<WorkspaceMemberResponse[]>('/workspace/members'),
  listWorkspaceInvites: () => request<WorkspaceInviteResponse[]>('/workspace/invites'),
  inviteWorkspaceMember: (email: string, role: string) =>
    request<WorkspaceInviteResponse>('/workspace/invites', {
      method: 'POST',
      body: JSON.stringify({ email, role }),
    }),
  acceptWorkspaceInvite: (token: string) =>
    request<WorkspaceSwitchResponse>('/workspace/invites/accept', {
      method: 'POST',
      body: JSON.stringify({ token }),
    }),
  listWorkspaces: () => request<WorkspaceSummaryResponse[]>('/workspace/list'),
  switchWorkspace: (workspaceId: number) =>
    request<WorkspaceSwitchResponse>('/workspace/switch', {
      method: 'POST',
      body: JSON.stringify({ workspace_id: workspaceId }),
    }),
  removeWorkspaceMember: (userId: number) =>
    request<void>(`/workspace/members/${userId}`, { method: 'DELETE' }),
  changeWorkspaceMemberRole: (userId: number, role: string) =>
    request<WorkspaceMemberResponse>(`/workspace/members/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    }),
  revokeWorkspaceInvite: (inviteId: number) =>
    request<void>(`/workspace/invites/${inviteId}`, { method: 'DELETE' }),

  listNotifications: (limit = 50) =>
    request<NotificationResponse[]>(`/notifications?limit=${limit}`),
  markNotificationRead: (id: number) =>
    request<void>(`/notifications/${id}/read`, { method: 'POST' }),
  syncSpotifySources: () =>
    request<Record<string, unknown>>('/spotify/sync', { method: 'POST' }),

  getPlaylistEnergyArc: (playlistId: number) =>
    request<EnergyArcResponse>(`/playlists/${playlistId}/energy-arc`),
  balancePlaylistEnergy: (playlistId: number) =>
    request<{ track_ids: number[] }>(`/playlists/${playlistId}/balance-energy`, {
      method: 'POST',
    }),
  getSetSuggestions: (playlistId: number, limit = 5) =>
    request<TrackResponse[]>(`/sets/${playlistId}/suggestions?limit=${limit}`),
  getHiddenGems: (limit = 10) =>
    request<TrackResponse[]>(`/dig/hidden-gems?limit=${limit}`),
  getStaleTracks: (days = 90, limit = 20) =>
    request<TrackResponse[]>(`/dig/stale?days=${days}&limit=${limit}`),
  getSetHealth: (playlistId: number) =>
    request<SetHealthResponse>(`/sets/${playlistId}/health`),

  requestPasswordReset: (email: string) =>
    request<{ sent: boolean }>('/auth/password-reset/request', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  confirmPasswordReset: (token: string, newPassword: string) =>
    request<void>('/auth/password-reset/confirm', {
      method: 'POST',
      body: JSON.stringify({ token, new_password: newPassword }),
    }),
  oauthLogin: (body: OAuthLoginRequest) =>
    request<AuthResponse>('/auth/oauth', { method: 'POST', body: JSON.stringify(body) }),
  requestEmailVerification: () =>
    request<Record<string, unknown>>('/auth/verify-email/request', { method: 'POST' }),
  verifyEmail: (token: string) =>
    request<void>('/auth/verify-email', {
      method: 'POST',
      body: JSON.stringify({ token }),
    }),

  register: (email: string, password: string, workspaceName?: string) =>
    request<AuthResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, workspace_name: workspaceName }),
    }),
  login: (email: string, password: string) =>
    request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  listSources: () => request<SourceResponse[]>('/sources'),
  getSource: (id: number) => request<SourceResponse>(`/sources/${id}`),
  createSource: (body: SourceCreateRequest) =>
    request<SourceResponse>('/sources', { method: 'POST', body: JSON.stringify(body) }),
  patchSource: (id: number, body: SourcePatchRequest) =>
    request<SourceResponse>(`/sources/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  spotifyStatus: () => request<SpotifyStatusResponse>('/spotify/status'),
  spotifyPlaylists: (refreshToken: string) =>
    request<SpotifyPlaylistSummary[]>('/spotify/playlists', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
    }),
  spotifyAuthUrl: () => request<SpotifyAuthUrlResponse>('/spotify/auth-url'),
  spotifyCallback: (code: string) =>
    request<SpotifyTokenResponse>(`/spotify/callback?code=${encodeURIComponent(code)}`),

  listImportJobs: (limit = 100, offset = 0) =>
    request<ImportJobResponse[]>(`/import-jobs?limit=${limit}&offset=${offset}`),
  getImportJob: (id: number) => request<ImportJobResponse>(`/import-jobs/${id}`),
  createImportJob: (body: ImportJobCreateRequest) =>
    request<ImportJobResponse>('/import-jobs', { method: 'POST', body: JSON.stringify(body) }),

  listTracks: (params: {
    search?: string
    source_id?: number
    available?: boolean
    bpm_min?: number
    bpm_max?: number
    key?: string
    has_analysis?: boolean
    sort_by?: string
    sort_dir?: string
    limit?: number
    offset?: number
  }) => {
    const query = new URLSearchParams()
    if (params.search) query.set('search', params.search)
    if (params.source_id != null) query.set('source_id', String(params.source_id))
    if (params.available != null) query.set('available', String(params.available))
    if (params.bpm_min != null) query.set('bpm_min', String(params.bpm_min))
    if (params.bpm_max != null) query.set('bpm_max', String(params.bpm_max))
    if (params.key) query.set('key', params.key)
    if (params.has_analysis != null) query.set('has_analysis', String(params.has_analysis))
    if (params.sort_by) query.set('sort_by', params.sort_by)
    if (params.sort_dir) query.set('sort_dir', params.sort_dir)
    if (params.limit != null) query.set('limit', String(params.limit))
    if (params.offset != null) query.set('offset', String(params.offset))
    const qs = query.toString()
    return request<TrackPageResponse>(`/tracks${qs ? `?${qs}` : ''}`)
  },
  analyzeMissingTracks: (limit = 50) =>
    request<AnalyzeMissingResponse>(`/tracks/analyze-missing?limit=${limit}`, { method: 'POST' }),
  getCompatibleTracks: (id: number, bpmTolerance = 6) =>
    request<TrackResponse[]>(`/tracks/${id}/compatible?bpm_tolerance=${bpmTolerance}`),
  getTrack: (id: number) => request<TrackResponse>(`/tracks/${id}`),
  analyzeTrack: (id: number) =>
    request<TrackResponse>(`/tracks/${id}/analyze`, { method: 'POST' }),
  patchTrackMetadata: (id: number, body: UserMetadataPatchRequest) =>
    request<TrackResponse>(`/tracks/${id}/metadata`, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),

  listPlaylists: () => request<PlaylistResponse[]>('/playlists'),
  listSets: () => request<PlaylistResponse[]>('/sets'),
  getPlaylist: (id: number) => request<PlaylistResponse>(`/playlists/${id}`),
  getSet: (id: number) => request<PlaylistResponse>(`/sets/${id}`),
  createPlaylist: (name: string, description?: string, crateIds?: number[]) =>
    request<PlaylistResponse>('/playlists', {
      method: 'POST',
      body: JSON.stringify({
        name,
        description,
        crate_ids: crateIds ?? [],
        crate_id: crateIds?.[0],
      }),
    }),
  createSet: (name: string, description?: string, crateIds?: number[]) =>
    request<PlaylistResponse>('/sets', {
      method: 'POST',
      body: JSON.stringify({
        name,
        description,
        crate_ids: crateIds ?? [],
        crate_id: crateIds?.[0],
      }),
    }),
  createSetFromCrates: (crateIds: number[], name?: string, description?: string) =>
    request<PlaylistResponse>('/sets/from-crates', {
      method: 'POST',
      body: JSON.stringify({ crate_ids: crateIds, name, description }),
    }),
  linkSetCrates: (playlistId: number, crateIds: number[]) =>
    request<PlaylistResponse>(`/sets/${playlistId}/crates`, {
      method: 'PATCH',
      body: JSON.stringify({ crate_ids: crateIds }),
    }),
  getSetCratePool: (playlistId: number) =>
    request<SetCratePoolResponse>(`/sets/${playlistId}/crate-pool`),
  patchPlaylist: (id: number, body: { name?: string; description?: string | null }) =>
    request<PlaylistResponse>(`/playlists/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deletePlaylist: (id: number) =>
    request<void>(`/playlists/${id}`, { method: 'DELETE' }),
  addTrackToPlaylist: (playlistId: number, trackId: number, notes?: string) =>
    request<PlaylistResponse>(`/playlists/${playlistId}/tracks`, {
      method: 'POST',
      body: JSON.stringify({ track_id: trackId, notes }),
    }),
  removeTrackFromPlaylist: (playlistId: number, trackId: number) =>
    request<PlaylistResponse>(`/playlists/${playlistId}/tracks/${trackId}`, { method: 'DELETE' }),
  reorderPlaylist: (playlistId: number, trackIds: number[]) =>
    request<PlaylistResponse>(`/playlists/${playlistId}/tracks/reorder`, {
      method: 'PATCH',
      body: JSON.stringify({ track_ids: trackIds }),
    }),
  updatePlaylistTrackNotes: (playlistId: number, trackId: number, notes: string | null) =>
    request<PlaylistResponse>(`/playlists/${playlistId}/tracks/${trackId}`, {
      method: 'PATCH',
      body: JSON.stringify({ notes }),
    }),
  optimizePlaylistOrder: (playlistId: number) =>
    request<{ track_ids: number[] }>(`/playlists/${playlistId}/optimize-order`, {
      method: 'POST',
    }),
  optimizeSetOrder: (playlistId: number) =>
    request<{ track_ids: number[] }>(`/sets/${playlistId}/optimize-order`, {
      method: 'POST',
    }),
  sharePlaylist: (playlistId: number, regenerate = false) =>
    request<PlaylistResponse>(
      `/playlists/${playlistId}/share?regenerate=${regenerate}`,
      { method: 'POST' },
    ),
  unsharePlaylist: (playlistId: number) =>
    request<PlaylistResponse>(`/playlists/${playlistId}/unshare`, { method: 'POST' }),
  recordSetPerformance: (
    playlistId: number,
    body: {
      tracks: Array<{ track_id: number; position: number; crowd_response: string; notes?: string }>
      event_name?: string
      notes?: string
    },
  ) =>
    request<{ id: number; playlist_id: number }>(`/playlists/${playlistId}/performances`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  createPlaylistVersion: (
    playlistId: number,
    body: { version_label?: string; drop_skipped?: boolean; performance_id?: number },
  ) =>
    request<PlaylistResponse>(`/playlists/${playlistId}/versions`, {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  crowdAnalytics: () => request<Record<string, unknown>>('/analytics/crowd'),
  listSetTemplates: () => request<Record<string, unknown>[]>('/set-templates'),
  createSetFromTemplate: (templateId: number) =>
    request<{ playlist_id: number }>(`/set-templates/${templateId}/create-set`, { method: 'POST' }),
  templateSuggestions: (templateId: number, limit = 30) =>
    request<Record<string, unknown>>(`/set-templates/${templateId}/suggestions?limit=${limit}`),
  listEvents: () => request<Record<string, unknown>[]>('/events'),
  createEvent: (body: Record<string, unknown>) =>
    request<Record<string, unknown>>('/events', { method: 'POST', body: JSON.stringify(body) }),
  getSharedPlaylist: (token: string) =>
    request<SharedPlaylistResponse>(`/shared/${encodeURIComponent(token)}`),

  listCrates: () => request<CrateResponse[]>('/crates'),
  getCrate: (id: number) => request<CrateResponse>(`/crates/${id}`),
  createCrate: (body: {
    name: string
    description?: string
    genre?: string
    bpm_min?: number
    bpm_max?: number
    energy_focus?: string
  }) =>
    request<CrateResponse>('/crates', { method: 'POST', body: JSON.stringify(body) }),
  patchCrate: (
    id: number,
    body: {
      name?: string
      description?: string | null
      genre?: string | null
      bpm_min?: number | null
      bpm_max?: number | null
      energy_focus?: string | null
    },
  ) => request<CrateResponse>(`/crates/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteCrate: (id: number) => request<void>(`/crates/${id}`, { method: 'DELETE' }),
  addTrackToCrate: (crateId: number, trackId: number, notes?: string) =>
    request<CrateResponse>(`/crates/${crateId}/tracks`, {
      method: 'POST',
      body: JSON.stringify({ track_id: trackId, notes }),
    }),
  removeTrackFromCrate: (crateId: number, trackId: number) =>
    request<CrateResponse>(`/crates/${crateId}/tracks/${trackId}`, { method: 'DELETE' }),
  autoFillCrate: (crateId: number, limit = 50) =>
    request<CrateResponse>(`/crates/${crateId}/auto-fill`, {
      method: 'POST',
      body: JSON.stringify({ limit }),
    }),
  getCrateMatchingTracks: (crateId: number, limit = 30) =>
    request<TrackResponse[]>(`/crates/${crateId}/matching-tracks?limit=${limit}`),
  createSetFromCrate: (crateId: number, name?: string) =>
    request<PlaylistResponse>(`/crates/${crateId}/create-set`, {
      method: 'POST',
      body: JSON.stringify({ name }),
    }),

  exportLibrary: (body: ExportRequest) =>
    request<ExportResponse>('/exports', { method: 'POST', body: JSON.stringify(body) }),

  downloadExportUrl: (filename: string) => `${BASE}/exports/download/${encodeURIComponent(filename)}`,

  uploadRekordboxXml: async (file: File, name?: string) => {
    const token = getAccessToken()
    const form = new FormData()
    form.append('file', file)
    const query = name ? `?name=${encodeURIComponent(name)}` : ''
    const response = await fetch(`${BASE}/sources/upload/rekordbox-xml${query}`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw new Error(body.detail || `Upload failed (${response.status})`)
    }
    return response.json() as Promise<SourceResponse>
  },

  uploadItunesXml: async (file: File, name?: string) => {
    const token = getAccessToken()
    const form = new FormData()
    form.append('file', file)
    const query = name ? `?name=${encodeURIComponent(name)}` : ''
    const response = await fetch(`${BASE}/sources/upload/itunes-xml${query}`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw new Error(body.detail || `Upload failed (${response.status})`)
    }
    return response.json() as Promise<SourceResponse>
  },

  uploadCsvManifest: async (file: File, name?: string) => {
    const token = getAccessToken()
    const form = new FormData()
    form.append('file', file)
    const query = name ? `?name=${encodeURIComponent(name)}` : ''
    const response = await fetch(`${BASE}/sources/upload/csv-manifest${query}`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw new Error(body.detail || `Upload failed (${response.status})`)
    }
    return response.json() as Promise<SourceResponse>
  },
}

export function exportFilenameFromPath(path: string): string {
  const parts = path.split(/[/\\]/)
  return parts[parts.length - 1] || path
}

export function trackPreviewUrl(track: TrackResponse): string | null {
  for (const loc of track.locations) {
    if (loc.preview_url) return loc.preview_url
    const meta = loc.external_metadata || {}
    if (typeof meta.preview_url === 'string' && meta.preview_url) return meta.preview_url
  }
  return null
}

export function trackSpotifyId(track: TrackResponse): string | null {
  for (const loc of track.locations) {
    if (loc.uri.startsWith('spotify:track:')) {
      return loc.uri.split(':')[2] || null
    }
    const meta = loc.external_metadata || {}
    if (typeof meta.spotify_id === 'string') return meta.spotify_id
  }
  return null
}

export function trackSpotifyUrl(track: TrackResponse): string | null {
  for (const loc of track.locations) {
    const meta = loc.external_metadata || {}
    if (typeof meta.spotify_url === 'string') return meta.spotify_url
  }
  const id = trackSpotifyId(track)
  return id ? `https://open.spotify.com/track/${id}` : null
}

export function trackSpotifyMeta(track: TrackResponse): Record<string, unknown> {
  for (const loc of track.locations) {
    if (loc.external_metadata && Object.keys(loc.external_metadata).length > 0) {
      return loc.external_metadata
    }
  }
  return {}
}

export function trackAnalysisStatus(track: TrackResponse): {
  status: 'ok' | 'failed' | 'missing' | 'not_configured'
  error?: string
  statusCode?: number
} {
  const meta = trackSpotifyMeta(track)
  if (meta.analysis_status === 'failed') {
    return {
      status: 'failed',
      error: typeof meta.analysis_error === 'string' ? meta.analysis_error : undefined,
      statusCode:
        typeof meta.analysis_status_code === 'number'
          ? meta.analysis_status_code
          : undefined,
    }
  }
  if (track.effective_bpm != null || track.effective_key) {
    return { status: 'ok' }
  }
  if (meta.analysis_status === 'ok' || meta.track_analysis) {
    return { status: 'ok' }
  }
  if (meta.spotify_id || meta.preview_url) {
    return { status: 'missing' }
  }
  return { status: 'not_configured' }
}
