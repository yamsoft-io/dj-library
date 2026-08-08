import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'

export default function AnalyticsPage() {
  const analytics = useQuery({
    queryKey: ['crowd-analytics'],
    queryFn: api.crowdAnalytics,
  })

  if (analytics.isLoading) return <p className="text-slate-400">Loading analytics…</p>
  if (analytics.error) return <p className="text-red-400">{(analytics.error as Error).message}</p>
  const data = analytics.data

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-semibold text-white">Crowd analytics</h2>
      <p className="text-slate-400">
        Insights from post-gig feedback — BPM bands and tracks that hit.
      </p>
      <div className="grid gap-4 md:grid-cols-3">
        <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <p className="text-sm text-slate-400">Gigs logged</p>
          <p className="text-2xl font-semibold text-white">{data?.total_performances ?? 0}</p>
        </div>
        <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <p className="text-sm text-slate-400">Fire responses</p>
          <p className="text-2xl font-semibold text-orange-400">
            {data?.response_counts?.fire ?? 0}
          </p>
        </div>
        <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <p className="text-sm text-slate-400">Skips</p>
          <p className="text-2xl font-semibold text-slate-300">
            {data?.response_counts?.skip ?? 0}
          </p>
        </div>
      </div>
      {data?.bpm_bands?.length > 0 && (
        <section>
          <h3 className="font-medium text-white">BPM bands (fire)</h3>
          <ul className="mt-2 space-y-1 text-sm text-slate-300">
            {data.bpm_bands.map((b: { bpm_min: number; bpm_max: number; fire_count: number }) => (
              <li key={b.bpm_min}>
                {b.bpm_min}–{b.bpm_max} BPM · {b.fire_count} fire
              </li>
            ))}
          </ul>
        </section>
      )}
      {data?.top_fire_tracks?.length > 0 && (
        <section>
          <h3 className="font-medium text-white">Top fire tracks</h3>
          <ul className="mt-2 space-y-1 text-sm text-slate-300">
            {data.top_fire_tracks.map((t: { track_id: number; title: string; fire_count: number }) => (
              <li key={t.track_id}>
                {t.title} · {t.fire_count}×
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
