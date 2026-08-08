import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { setAccessToken, setUserEmail } from '../api/auth'
import type { SpotifyPlaylistSummary } from '../api/types'
import {
  readStoredSpotifyTokens,
  SPOTIFY_OAUTH_STATE_KEY,
} from './SpotifyCallback'
import { isLoggedIn, resolveOnboardingStep, type OnboardingStep } from '../utils/onboarding'

export default function Onboarding() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [step, setStep] = useState<OnboardingStep>(resolveOnboardingStep)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [selectedPlaylist, setSelectedPlaylist] = useState<SpotifyPlaylistSummary | null>(null)
  const [importJobId, setImportJobId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const spotifyStatus = useQuery({ queryKey: ['spotify-status'], queryFn: api.spotifyStatus })
  const tokens = readStoredSpotifyTokens()
  const loggedIn = isLoggedIn()

  useEffect(() => {
    setStep((current) => {
      if (current === 'importing' || current === 'done') return current
      return resolveOnboardingStep()
    })
  }, [tokens?.refresh_token, loggedIn])

  const register = useMutation({
    mutationFn: () => api.register(email, password),
    onSuccess: (result) => {
      setAccessToken(result.access_token)
      setUserEmail(result.email)
      setStep('spotify')
      setError(null)
    },
    onError: (err: Error) => setError(err.message),
  })

  const spotifyConnect = useMutation({
    mutationFn: async () => {
      const { url, state } = await api.spotifyAuthUrl()
      sessionStorage.setItem(SPOTIFY_OAUTH_STATE_KEY, state)
      window.location.href = url
    },
  })

  const playlists = useQuery({
    queryKey: ['spotify-playlists', tokens?.refresh_token],
    queryFn: () => api.spotifyPlaylists(tokens!.refresh_token!),
    enabled: step === 'playlist' && Boolean(tokens?.refresh_token),
  })

  const importJob = useQuery({
    queryKey: ['import-job', importJobId],
    queryFn: () => api.getImportJob(importJobId!),
    enabled: importJobId != null,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      if (status === 'queued' || status === 'running') return 1500
      return false
    },
  })

  useEffect(() => {
    if (importJob.data?.status === 'completed' || importJob.data?.status === 'completed_with_errors') {
      setStep('done')
      queryClient.invalidateQueries({ queryKey: ['tracks'] })
      queryClient.invalidateQueries({ queryKey: ['sources'] })
    }
  }, [importJob.data?.status, queryClient])

  const startImport = useMutation({
    onMutate: () => {
      setStep('importing')
      setError(null)
    },
    mutationFn: async () => {
      if (!selectedPlaylist || !tokens) throw new Error('Select a playlist first')
      const source = await api.createSource({
        name: selectedPlaylist.name,
        kind: 'spotify_playlist',
        location: `https://open.spotify.com/playlist/${selectedPlaylist.id}`,
        config: {
          access_token: tokens.access_token,
          refresh_token: tokens.refresh_token,
        },
      })
      const job = await api.createImportJob({
        source_id: source.id,
        analyze: true,
        run_sync: true,
      })
      return job
    },
    onSuccess: (job) => {
      if (job.status === 'failed') {
        setStep('playlist')
        setError(job.errors.length > 0 ? job.errors.join('; ') : 'Import failed')
        return
      }
      setImportJobId(job.id)
      setStep('importing')
      setError(null)
      if (job.status === 'completed' || job.status === 'completed_with_errors') {
        setStep('done')
        queryClient.invalidateQueries({ queryKey: ['tracks'] })
        queryClient.invalidateQueries({ queryKey: ['sources'] })
      }
    },
    onError: (err: Error) => {
      setStep('playlist')
      setError(err.message)
    },
  })

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Welcome to DJ Library Copilot</h2>
        <p className="text-slate-400">Plan sets in Spotify, see BPM/key, share with your crew.</p>
      </div>

      <ol className="flex gap-2 text-xs text-slate-500">
        {(['account', 'spotify', 'playlist', 'importing'] as OnboardingStep[]).map((s, i) => (
          <li
            key={s}
            className={
              step === s || (step === 'done' && s === 'importing')
                ? 'text-blue-400'
                : ''
            }
          >
            {i + 1}. {s}
          </li>
        ))}
      </ol>

      {error && <p className="text-sm text-red-400">{error}</p>}

      {step === 'account' && (
        <div className="space-y-3 rounded-lg border border-slate-700 p-4">
          <h3 className="font-medium text-white">Create your account</h3>
          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
          />
          <input
            type="password"
            placeholder="Password (8+ characters)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
          />
          <button
            type="button"
            onClick={() => register.mutate()}
            disabled={register.isPending}
            className="w-full rounded-md bg-blue-600 py-2 text-sm font-medium hover:bg-blue-500"
          >
            {register.isPending ? 'Creating…' : 'Continue'}
          </button>
          <p className="text-center text-xs text-slate-500">
            Already have an account? <Link to="/login" className="text-blue-400">Sign in</Link>
          </p>
        </div>
      )}

      {step === 'spotify' && (
        <div className="space-y-3 rounded-lg border border-slate-700 p-4">
          <h3 className="font-medium text-white">Connect Spotify</h3>
          <p className="text-sm text-slate-400">
            Import your playlists and enrich tracks with BPM and Camelot keys.
          </p>
          {loggedIn && (
            <p className="text-sm text-emerald-400">Signed in — connect Spotify to continue.</p>
          )}
          {spotifyStatus.data?.configured ? (
            <button
              type="button"
              onClick={() => spotifyConnect.mutate()}
              className="w-full rounded-md bg-green-600 py-2 text-sm font-medium hover:bg-green-500"
            >
              Connect Spotify
            </button>
          ) : (
            <p className="text-sm text-amber-300">Spotify is not configured on this server.</p>
          )}
        </div>
      )}

      {step === 'playlist' && (
        <div className="space-y-3 rounded-lg border border-slate-700 p-4">
          <h3 className="font-medium text-white">Pick a playlist to import</h3>
          <p className="text-sm text-emerald-400">Spotify connected</p>
          {playlists.isLoading && <p className="text-slate-400">Loading playlists…</p>}
          {playlists.error && (
            <p className="text-sm text-red-400">{(playlists.error as Error).message}</p>
          )}
          <ul className="max-h-64 space-y-1 overflow-y-auto">
            {(playlists.data ?? []).map((pl) => (
              <li key={pl.id}>
                <button
                  type="button"
                  onClick={() => setSelectedPlaylist(pl)}
                  className={`w-full rounded px-3 py-2 text-left text-sm ${
                    selectedPlaylist?.id === pl.id
                      ? 'bg-blue-600/30 text-white'
                      : 'hover:bg-slate-800 text-slate-300'
                  }`}
                >
                  {pl.name}
                  {pl.track_count != null && (
                    <span className="ml-2 text-slate-500">({pl.track_count} tracks)</span>
                  )}
                </button>
              </li>
            ))}
          </ul>
          <button
            type="button"
            disabled={!selectedPlaylist || startImport.isPending}
            onClick={() => startImport.mutate()}
            className="w-full rounded-md bg-blue-600 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
          >
            {startImport.isPending ? 'Starting import…' : 'Import playlist'}
          </button>
        </div>
      )}

      {(step === 'importing' || step === 'done') && (startImport.isPending || importJob.data) && (
        <div className="space-y-3 rounded-lg border border-slate-700 p-4">
          <h3 className="font-medium text-white">
            {step === 'done' ? 'Your library is ready' : 'Importing tracks…'}
          </h3>
          <p className="text-sm text-slate-400">
            {startImport.isPending
              ? 'Fetching tracks from Spotify and analyzing BPM/key…'
              : `Status: ${importJob.data?.status} · ${importJob.data?.discovered ?? 0} discovered`}
          </p>
          {step === 'done' && (
            <button
              type="button"
              onClick={() => navigate('/tracks')}
              className="w-full rounded-md bg-blue-600 py-2 text-sm font-medium hover:bg-blue-500"
            >
              Browse your tracks
            </button>
          )}
        </div>
      )}
    </div>
  )
}
