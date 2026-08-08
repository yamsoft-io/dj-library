import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../api/client'
import type { PlaylistResponse } from '../api/types'

type CrowdResponse = 'fire' | 'neutral' | 'skip'

export default function GigFeedbackPanel({
  playlist,
  tracksById,
  onVersionCreated,
}: {
  playlist: PlaylistResponse
  tracksById?: Map<number, { title?: string | null; artist?: string | null }>
  onVersionCreated?: () => void
}) {
  const [open, setOpen] = useState(false)
  const [eventName, setEventName] = useState('')
  const [notes, setNotes] = useState('')
  const [ratings, setRatings] = useState<Record<number, CrowdResponse>>({})
  const [lastPerformanceId, setLastPerformanceId] = useState<number | null>(null)

  const submit = useMutation({
    mutationFn: () =>
      api.recordSetPerformance(playlist.id, {
        event_name: eventName || undefined,
        notes: notes || undefined,
        tracks: playlist.tracks.map((t, i) => ({
          track_id: t.track_id,
          position: i,
          crowd_response: ratings[t.track_id] ?? 'neutral',
        })),
      }),
    onSuccess: (data) => {
      setLastPerformanceId(data.id)
      setOpen(false)
    },
  })

  const createVersion = useMutation({
    mutationFn: () =>
      api.createPlaylistVersion(playlist.id, {
        drop_skipped: true,
        performance_id: lastPerformanceId ?? undefined,
        version_label: `${playlist.name} v${(playlist.version_number ?? 1) + 1}`,
      }),
    onSuccess: () => onVersionCreated?.(),
  })

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="rounded-md border border-amber-700 px-3 py-2 text-sm text-amber-200 hover:bg-amber-950/40"
      >
        Log gig feedback
      </button>
    )
  }

  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900/80 p-4 space-y-3">
      <h3 className="font-medium text-white">Post-gig feedback</h3>
      <input
        placeholder="Event name (optional)"
        value={eventName}
        onChange={(e) => setEventName(e.target.value)}
        className="w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
      />
      <ul className="max-h-64 space-y-2 overflow-y-auto text-sm">
        {playlist.tracks.map((entry, i) => {
          const track = tracksById?.get(entry.track_id)
          const label = track
            ? `${track.artist ?? 'Unknown'} — ${track.title ?? 'Untitled'}`
            : `track #${entry.track_id}`
          return (
          <li key={entry.track_id} className="flex items-center justify-between gap-2">
            <span className="text-slate-300 truncate">
              {i + 1}. {label}
            </span>
            <div className="flex gap-1">
              {(['fire', 'neutral', 'skip'] as CrowdResponse[]).map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setRatings((prev) => ({ ...prev, [entry.track_id]: r }))}
                  className={`rounded px-2 py-0.5 text-xs ${
                    ratings[entry.track_id] === r
                      ? 'bg-violet-600 text-white'
                      : 'border border-slate-600 text-slate-400'
                  }`}
                >
                  {r === 'fire' ? '🔥' : r === 'skip' ? 'skip' : '😐'}
                </button>
              ))}
            </div>
          </li>
          )
        })}
      </ul>
      <textarea
        placeholder="Gig notes"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        rows={2}
        className="w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
      />
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          disabled={submit.isPending}
          onClick={() => submit.mutate()}
          className="rounded bg-blue-600 px-3 py-1.5 text-sm hover:bg-blue-500 disabled:opacity-50"
        >
          Save feedback
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="rounded border border-slate-600 px-3 py-1.5 text-sm"
        >
          Cancel
        </button>
      </div>
      {lastPerformanceId && (
        <button
          type="button"
          disabled={createVersion.isPending}
          onClick={() => createVersion.mutate()}
          className="text-sm text-violet-300 hover:text-violet-200"
        >
          Create v{(playlist.version_number ?? 1) + 1} from feedback (drop skips)
        </button>
      )}
    </div>
  )
}
