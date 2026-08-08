import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { api } from '../api/client'
import StatusBadge from '../components/StatusBadge'
import { isTerminalJobStatus } from '../api/jobStatus'

export default function ImportJobs() {
  const queryClient = useQueryClient()
  const sources = useQuery({ queryKey: ['sources'], queryFn: api.listSources })
  const jobs = useQuery({
    queryKey: ['import-jobs'],
    queryFn: () => api.listImportJobs(50),
    refetchInterval: (query) => {
      const data = query.state.data
      const hasActive = data?.some(
        (j) => j.status === 'queued' || j.status === 'running',
      )
      return hasActive ? 2000 : false
    },
  })

  const [sourceId, setSourceId] = useState<string>('')
  const [analyze, setAnalyze] = useState(true)
  const [dryRun, setDryRun] = useState(false)

  useEffect(() => {
    if (sources.data?.length && !sourceId) {
      setSourceId(String(sources.data[0].id))
    }
  }, [sources.data, sourceId])

  const createJob = useMutation({
    mutationFn: () =>
      api.createImportJob({
        source_id: Number(sourceId),
        analyze,
        dry_run: dryRun,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['import-jobs'] }),
  })

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Import jobs</h2>
        <p className="text-slate-400">
          Queue bulk imports — processed by <code className="text-slate-300">djlib-worker run</code>
        </p>
      </div>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-4 font-medium text-white">Queue import</h3>
        <form
          className="flex flex-wrap items-end gap-4"
          onSubmit={(e) => {
            e.preventDefault()
            createJob.mutate()
          }}
        >
          <label className="block text-sm">
            <span className="text-slate-400">Source</span>
            <select
              value={sourceId}
              onChange={(e) => setSourceId(e.target.value)}
              className="mt-1 rounded border border-slate-600 bg-slate-900 px-3 py-2"
            >
              {sources.data?.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-300">
            <input type="checkbox" checked={analyze} onChange={(e) => setAnalyze(e.target.checked)} />
            Analyze audio
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-300">
            <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} />
            Dry run
          </label>
          <button
            type="submit"
            disabled={createJob.isPending || !sourceId}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
          >
            {createJob.isPending ? 'Queueing…' : 'Queue import'}
          </button>
        </form>
        {createJob.error && (
          <p className="mt-2 text-sm text-red-400">{(createJob.error as Error).message}</p>
        )}
      </section>

      <section className="overflow-hidden rounded-lg border border-slate-700">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-800/80 text-slate-300">
            <tr>
              <th className="px-4 py-2">ID</th>
              <th className="px-4 py-2">Source</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Progress</th>
              <th className="px-4 py-2">Errors</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {jobs.data?.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                  No import jobs yet
                </td>
              </tr>
            )}
            {jobs.data?.map((job) => (
              <tr key={job.id} className="hover:bg-slate-800/50">
                <td className="px-4 py-2 text-slate-300">#{job.id}</td>
                <td className="px-4 py-2 text-slate-300">{job.source_id}</td>
                <td className="px-4 py-2">
                  <StatusBadge status={job.status} />
                  {!isTerminalJobStatus(job.status) && (
                    <span className="ml-2 text-xs text-slate-500">polling…</span>
                  )}
                </td>
                <td className="px-4 py-2 text-slate-400 text-xs">
                  discovered {job.discovered} · inserted {job.inserted} · updated {job.updated}
                  · linked {job.linked} · failed {job.failed}
                  {job.analysis_failed > 0 && (
                    <span className="text-orange-300"> · analysis failed {job.analysis_failed}</span>
                  )}
                </td>
                <td className="px-4 py-2 text-xs text-red-300 max-w-xs">
                  {job.errors.length > 0
                    ? job.errors
                        .filter((e) => !e.startsWith('analysis:'))
                        .slice(0, 2)
                        .join('; ') || '—'
                    : '—'}
                  {job.analysis_failed > 0 && (
                    <div className="mt-1 text-orange-300">
                      {job.errors
                        .filter((e) => e.startsWith('analysis:'))
                        .slice(0, 2)
                        .map((e) => e.replace(/^analysis:\s*/, ''))
                        .join('; ')}
                      {job.analysis_failed > 2 && ` (+${job.analysis_failed - 2} more)`}
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
