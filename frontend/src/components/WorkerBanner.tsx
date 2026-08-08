import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'

export function useQueuedJobsWarning() {
  const config = useQuery({ queryKey: ['app-config'], queryFn: api.appConfig })
  const { data: jobs } = useQuery({
    queryKey: ['import-jobs'],
    queryFn: () => api.listImportJobs(),
    refetchInterval: 5000,
    enabled: !config.data?.spotify_configured,
  })

  const queuedJobs = jobs?.filter((j) => j.status === 'queued') ?? []
  const oldestQueued = queuedJobs[0]

  return {
    showWarning: queuedJobs.length > 0,
    queuedCount: queuedJobs.length,
    oldestQueued,
  }
}

export default function WorkerBanner() {
  const { showWarning, queuedCount, oldestQueued } = useQueuedJobsWarning()

  if (!showWarning) return null

  const queuedMinutes =
    oldestQueued
      ? Math.floor((Date.now() - new Date(oldestQueued.created_at).getTime()) / 60000)
      : 0

  return (
    <div className="border-b border-amber-800/50 bg-amber-950/40 px-4 py-3 text-sm text-amber-100">
      <p className="font-medium">
        {queuedCount} import job{queuedCount !== 1 ? 's' : ''} waiting — background worker may not be running
      </p>
      <p className="mt-1 text-amber-200/80">
        Spotify imports run automatically. For local folders, start{' '}
        <code className="rounded bg-amber-900/50 px-1.5 py-0.5 text-xs">djlib-worker run</code>
        {queuedMinutes >= 1 && (
          <span className="ml-2 text-amber-300/70">(oldest queued {queuedMinutes} min ago)</span>
        )}
      </p>
    </div>
  )
}
