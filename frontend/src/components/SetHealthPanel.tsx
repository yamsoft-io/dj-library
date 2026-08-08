import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function SetHealthPanel({ playlistId }: { playlistId: number }) {
  const health = useQuery({
    queryKey: ['set-health', playlistId],
    queryFn: () => api.getSetHealth(playlistId),
    enabled: !Number.isNaN(playlistId),
  })

  if (health.isLoading) return null
  if (!health.data || health.data.track_count < 2) return null

  const h = health.data
  const spread = h.bpm_spread

  return (
    <div
      className={`rounded-lg border p-4 text-sm ${
        h.bpm_window_ok && h.warnings.length === 0
          ? 'border-emerald-800/50 bg-emerald-950/20'
          : 'border-amber-800/50 bg-amber-950/20'
      }`}
    >
      <h4 className="font-medium text-white">Set health</h4>
      <div className="mt-2 grid gap-2 text-xs text-slate-400 sm:grid-cols-3">
        <div>
          BPM spread:{' '}
          <span className="text-slate-200">
            {spread.min?.toFixed(0) ?? '—'}–{spread.max?.toFixed(0) ?? '—'}
            {spread.delta != null ? ` (Δ${spread.delta.toFixed(0)})` : ''}
          </span>
        </div>
        <div>
          Window:{' '}
          <span className={h.bpm_window_ok ? 'text-emerald-300' : 'text-amber-300'}>
            {h.bpm_window_ok ? 'OK' : 'Wide'}
          </span>
          {h.bpm_target.min != null && h.bpm_target.max != null && (
            <span className="ml-1 text-slate-500">
              (target {h.bpm_target.min}–{h.bpm_target.max})
            </span>
          )}
        </div>
        <div>
          Keys: <span className="text-slate-200">{h.tracks_with_key}/{h.track_count}</span>
        </div>
      </div>
      {h.crate_ids.length > 0 && (
        <p className="mt-2 text-xs text-slate-500">
          Linked crates:{' '}
          {h.crate_ids.map((id, index) => (
            <span key={id}>
              {index > 0 && ', '}
              <Link to={`/crates/${id}`} className="text-blue-400 hover:text-blue-300">
                #{id}
              </Link>
            </span>
          ))}
          {h.crate_pool_track_count > 0 && (
            <span> · {h.crate_pool_track_count} tracks in dig pool</span>
          )}
        </p>
      )}
      {h.crate_id && h.crate_ids.length === 0 && (
        <p className="mt-2 text-xs text-slate-500">
          Source crate:{' '}
          <Link to={`/crates/${h.crate_id}`} className="text-blue-400 hover:text-blue-300">
            #{h.crate_id}
          </Link>
        </p>
      )}
      {h.warnings.length > 0 && (
        <ul className="mt-2 space-y-1 text-xs text-amber-200/90">
          {h.warnings.map((warning) => (
            <li key={warning}>• {warning}</li>
          ))}
        </ul>
      )}
      {h.large_bpm_jumps.length > 0 && (
        <p className="mt-2 text-xs text-slate-500">
          {h.large_bpm_jumps.length} large BPM jump(s) — consider breakdowns or echo-outs.
        </p>
      )}
    </div>
  )
}
