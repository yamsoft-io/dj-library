import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import { transitionKey, transitionMapFromResults, useTransitionMap } from '../hooks/useTransitionMap'
import { formatDuration } from '../utils/format'
import { trackCamelot } from '../utils/mix'

type GigModeProps = {
  playlistId?: number
  shareToken?: string
}

function GigModeView({ playlistId, shareToken }: GigModeProps) {
  const [index, setIndex] = useState(0)

  const playlist = useQuery({
    queryKey: ['playlist', playlistId],
    queryFn: () => api.getPlaylist(playlistId!),
    enabled: playlistId != null,
  })

  const shared = useQuery({
    queryKey: ['shared', shareToken],
    queryFn: () => api.getSharedPlaylist(shareToken!),
    enabled: shareToken != null,
  })

  const isShared = shareToken != null
  const name = isShared ? shared.data?.name : playlist.data?.name
  const orderedEntries = isShared
    ? (shared.data?.tracks ?? []).map((t, i) => ({ track_id: t.id, position: i, notes: null }))
    : [...(playlist.data?.tracks ?? [])].sort((a, b) => a.position - b.position)

  const trackQueries = useQuery({
    queryKey: ['gig-tracks', playlistId, orderedEntries.map((e) => e.track_id)],
    queryFn: async () => {
      if (isShared) return shared.data!.tracks
      return Promise.all(orderedEntries.map((e) => api.getTrack(e.track_id)))
    },
    enabled: isShared ? !!shared.data : !!playlist.data,
  })

  const tracks = trackQueries.data ?? []
  const pairs = useMemo(() => {
    const result = []
    for (let i = 1; i < tracks.length; i += 1) {
      result.push({ from_track_id: tracks[i - 1].id, to_track_id: tracks[i].id })
    }
    return result
  }, [tracks])

  const transitions = useTransitionMap(pairs)
  const transitionMap = useMemo(
    () => transitionMapFromResults(transitions.data ?? []),
    [transitions.data],
  )

  useEffect(() => {
    if (name) document.title = `Gig — ${name}`
  }, [name])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
        setIndex((i) => Math.min(i + 1, tracks.length - 1))
      }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
        setIndex((i) => Math.max(i - 1, 0))
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [tracks.length])

  if (playlist.isLoading || shared.isLoading || trackQueries.isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-400">
        Loading gig view…
      </div>
    )
  }

  if (tracks.length === 0) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-950 p-6 text-slate-400">
        <p>No tracks in this set.</p>
        {playlistId && (
          <Link to={`/sets/${playlistId}`} className="text-blue-400">Back to set</Link>
        )}
      </div>
    )
  }

  const current = tracks[index]
  const prev = index > 0 ? tracks[index - 1] : null
  const transition =
    prev != null
      ? transitionMap.get(transitionKey(prev.id, current.id))
      : undefined
  const notes = isShared
    ? null
    : orderedEntries.find((e) => e.track_id === current.id)?.notes

  const camelot = trackCamelot(current)

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-white">
      <header className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div className="min-w-0">
          <p className="text-xs uppercase tracking-wide text-slate-500">Gig mode</p>
          <h1 className="truncate text-sm font-medium text-slate-300">{name}</h1>
        </div>
        <div className="flex items-center gap-2">
          {playlistId && (
            <Link
              to={`/sets/${playlistId}`}
              className="rounded-md border border-slate-700 px-3 py-1.5 text-xs text-slate-300"
            >
              Exit
            </Link>
          )}
        </div>
      </header>

      <main className="flex flex-1 flex-col items-center justify-center px-6 py-8">
        <p className="mb-2 text-sm text-slate-500">
          Track {index + 1} of {tracks.length}
        </p>
        <h2 className="max-w-lg text-center text-3xl font-bold leading-tight sm:text-4xl">
          {current.title}
        </h2>
        <p className="mt-2 text-xl text-slate-400">{current.artist ?? 'Unknown artist'}</p>

        <div className="mt-8 flex flex-wrap justify-center gap-6 text-center">
          <div>
            <p className="text-xs uppercase text-slate-500">BPM</p>
            <p className="text-2xl font-semibold tabular-nums">
              {current.effective_bpm?.toFixed(0) ?? '—'}
            </p>
          </div>
          <div>
            <p className="text-xs uppercase text-slate-500">Key</p>
            <p className="text-2xl font-semibold">{camelot ?? '—'}</p>
          </div>
          <div>
            <p className="text-xs uppercase text-slate-500">Duration</p>
            <p className="text-2xl font-semibold tabular-nums">
              {formatDuration(current.duration_seconds)}
            </p>
          </div>
        </div>

        {transition && index > 0 && (
          <div
            className={`mt-8 max-w-md rounded-lg border px-4 py-3 text-sm ${
              transition.status === 'good'
                ? 'border-emerald-800 bg-emerald-950/50 text-emerald-200'
                : transition.status === 'warn'
                  ? 'border-amber-800 bg-amber-950/50 text-amber-200'
                  : 'border-slate-700 bg-slate-900/50 text-slate-300'
            }`}
          >
            <p className="font-medium">Transition from previous</p>
            <p className="mt-1">{transition.summary}</p>
            {transition.pitch_adjust_percent != null &&
              Math.abs(transition.pitch_adjust_percent) >= 0.05 && (
                <p className="mt-1 text-xs opacity-80">
                  Pitch {transition.pitch_adjust_percent > 0 ? '+' : ''}
                  {transition.pitch_adjust_percent.toFixed(1)}%
                </p>
              )}
          </div>
        )}

        {notes && (
          <div className="mt-6 max-w-md rounded-lg border border-slate-700 bg-slate-900/50 px-4 py-3 text-sm text-slate-300">
            <p className="text-xs uppercase text-slate-500">Notes</p>
            <p className="mt-1">{notes}</p>
          </div>
        )}
      </main>

      <footer className="border-t border-slate-800 px-4 py-4">
        <div className="flex items-center justify-between gap-4">
          <button
            type="button"
            disabled={index === 0}
            onClick={() => setIndex((i) => Math.max(0, i - 1))}
            className="flex-1 rounded-lg border border-slate-700 py-4 text-lg font-medium disabled:opacity-30"
          >
            ← Prev
          </button>
          <button
            type="button"
            disabled={index >= tracks.length - 1}
            onClick={() => setIndex((i) => Math.min(tracks.length - 1, i + 1))}
            className="flex-1 rounded-lg bg-violet-600 py-4 text-lg font-medium hover:bg-violet-500 disabled:opacity-30"
          >
            Next →
          </button>
        </div>
        <p className="mt-2 text-center text-xs text-slate-600">
          Swipe or use arrow keys · Tap Next during your set
        </p>
      </footer>
    </div>
  )
}

export function GigModePage() {
  const { id } = useParams<{ id: string }>()
  const playlistId = Number(id)
  if (Number.isNaN(playlistId)) return <p className="p-6 text-red-400">Invalid set ID</p>
  return <GigModeView playlistId={playlistId} />
}

export function SharedGigModePage() {
  const { token } = useParams<{ token: string }>()
  if (!token) return <p className="p-6 text-red-400">Missing share token</p>
  return <GigModeView shareToken={token} />
}
