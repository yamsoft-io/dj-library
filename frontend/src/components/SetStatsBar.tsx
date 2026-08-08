import type { TrackResponse } from '../api/types'
import { formatDuration } from '../utils/format'
import { trackCamelot } from '../utils/mix'

export default function SetStatsBar({ tracks }: { tracks: TrackResponse[] }) {
  if (tracks.length === 0) return null

  const duration = tracks.reduce((sum, t) => sum + (t.duration_seconds ?? 0), 0)
  const bpms = tracks.map((t) => t.effective_bpm).filter((b): b is number => b != null)
  const keys = new Set(
    tracks.map((t) => trackCamelot(t) ?? t.effective_key).filter((k): k is string => Boolean(k)),
  )

  const bpmRange =
    bpms.length > 0
      ? `${Math.round(Math.min(...bpms))}–${Math.round(Math.max(...bpms))}`
      : '—'

  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 rounded-md border border-slate-700/80 bg-slate-950/40 px-3 py-2 text-xs text-slate-400">
      <span>
        <span className="text-slate-500">Tracks</span>{' '}
        <span className="text-slate-200">{tracks.length}</span>
      </span>
      <span>
        <span className="text-slate-500">Duration</span>{' '}
        <span className="text-slate-200">{formatDuration(duration)}</span>
      </span>
      <span>
        <span className="text-slate-500">BPM</span>{' '}
        <span className="text-slate-200">{bpmRange}</span>
      </span>
      <span>
        <span className="text-slate-500">Keys</span>{' '}
        <span className="text-slate-200">{keys.size > 0 ? keys.size : '—'}</span>
      </span>
    </div>
  )
}
