import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { hasSpotifySession, isLoggedIn } from '../utils/onboarding'

function isSpotifyKind(kind: string): boolean {
  return kind === 'spotify_playlist' || kind === 'spotify_liked'
}

export default function Dashboard() {
  const navigate = useNavigate()
  const loggedIn = isLoggedIn()
  const spotifySession = hasSpotifySession()
  const config = useQuery({ queryKey: ['app-config'], queryFn: api.appConfig })
  const sources = useQuery({
    queryKey: ['sources'],
    queryFn: api.listSources,
    enabled: loggedIn || !config.data?.require_auth,
  })
  const tracks = useQuery({
    queryKey: ['tracks', 'summary'],
    queryFn: () => api.listTracks({ limit: 1, offset: 0 }),
    enabled: loggedIn || !config.data?.require_auth,
  })

  const spotifySources = sources.data?.filter((s) => isSpotifyKind(s.kind)) ?? []
  const hasSpotifySource = spotifySources.length > 0

  useEffect(() => {
    if (!config.data) return
    const needsOnboarding =
      loggedIn &&
      !hasSpotifySource &&
      !spotifySession &&
      (sources.data?.length ?? 0) === 0 &&
      (tracks.data?.total ?? 0) === 0
    if (needsOnboarding && sources.isSuccess) {
      navigate('/onboarding', { replace: true })
    }
  }, [
    config.data,
    loggedIn,
    hasSpotifySource,
    spotifySession,
    sources.data,
    sources.isSuccess,
    tracks.data,
    navigate,
  ])

  const health = useQuery({ queryKey: ['health'], queryFn: api.health })
  const jobs = useQuery({ queryKey: ['import-jobs'], queryFn: () => api.listImportJobs(20) })

  const queuedCount = jobs.data?.filter((j) => j.status === 'queued').length ?? 0

  let spotifyCta: { to: string; label: string; className: string }
  if (!loggedIn && config.data?.require_auth) {
    spotifyCta = {
      to: '/login',
      label: 'Sign in to connect Spotify',
      className: 'rounded-md bg-green-600 px-4 py-2 text-sm font-medium hover:bg-green-500',
    }
  } else if (spotifySession || hasSpotifySource) {
    spotifyCta = {
      to: '/onboarding',
      label: hasSpotifySource ? 'Import another playlist' : 'Pick a playlist to import',
      className: 'rounded-md bg-green-600 px-4 py-2 text-sm font-medium hover:bg-green-500',
    }
  } else {
    spotifyCta = {
      to: '/onboarding',
      label: 'Connect Spotify',
      className: 'rounded-md bg-green-600 px-4 py-2 text-sm font-medium hover:bg-green-500',
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Dashboard</h2>
        <p className="text-slate-400">Your DJ catalog at a glance</p>
      </div>

      {!loggedIn && config.data?.require_auth && (
        <div className="rounded-lg border border-blue-800/50 bg-blue-950/30 p-4">
          <p className="text-blue-100">Sign in to start building your library.</p>
          <Link to="/login" className="mt-2 inline-block text-sm text-blue-400 hover:text-blue-300">
            Sign in or create account →
          </Link>
        </div>
      )}

      {(spotifySession || hasSpotifySource) && (
        <div className="rounded-lg border border-emerald-800/40 bg-emerald-950/20 p-4 text-sm text-emerald-200">
          Spotify {hasSpotifySource ? `connected · ${spotifySources.length} playlist source(s)` : 'session active'}
          {tracks.data && tracks.data.total > 0 && (
            <span className="text-emerald-300/80"> · {tracks.data.total} tracks in your library</span>
          )}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="API" value={health.data?.status === 'ok' ? 'Healthy' : 'Checking…'} loading={health.isLoading} />
        <StatCard label="Sources" value={String(sources.data?.length ?? 0)} loading={sources.isLoading} />
        <StatCard label="Tracks" value={String(tracks.data?.total ?? 0)} loading={tracks.isLoading} />
        <StatCard label="Queued jobs" value={String(queuedCount)} loading={jobs.isLoading} highlight={queuedCount > 0} />
      </div>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-3 font-medium text-white">Quick start</h3>
        <div className="flex flex-wrap gap-3">
          <Link to={spotifyCta.to} className={spotifyCta.className}>
            {spotifyCta.label}
          </Link>
          <Link to="/tracks" className="rounded-md border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800">
            Browse tracks
          </Link>
          <Link to="/sets" className="rounded-md border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800">
            Build a set
          </Link>
          {hasSpotifySource && (
            <Link to="/sources" className="rounded-md border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800">
              Manage sources
            </Link>
          )}
        </div>
      </section>
    </div>
  )
}

function StatCard({
  label,
  value,
  loading,
  highlight,
}: {
  label: string
  value: string
  loading?: boolean
  highlight?: boolean
}) {
  return (
    <div
      className={`rounded-lg border p-4 ${
        highlight ? 'border-amber-700/50 bg-amber-950/20' : 'border-slate-700 bg-slate-900/50'
      }`}
    >
      <p className="text-xs text-slate-400">{label}</p>
      <p className="text-2xl font-semibold text-white">{loading ? '…' : value}</p>
    </div>
  )
}
