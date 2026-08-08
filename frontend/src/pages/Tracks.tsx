import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { useState } from 'react'
import { api, trackAnalysisStatus } from '../api/client'
import AddToSetMenu from '../components/AddToSetMenu'
import TrackPlayer from '../components/TrackPlayer'
import Pagination from '../components/Pagination'

const PAGE_SIZE = 50

function formatDuration(seconds: number | null) {
  if (seconds == null) return '—'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export default function Tracks() {
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const offset = Number(searchParams.get('offset') ?? 0)
  const sourceIdParam = searchParams.get('source_id')
  const sourceId = sourceIdParam ? Number(sourceIdParam) : undefined
  const [searchInput, setSearchInput] = useState(searchParams.get('search') ?? '')
  const search = searchParams.get('search') ?? ''
  const bpmMin = searchParams.get('bpm_min') ? Number(searchParams.get('bpm_min')) : undefined
  const bpmMax = searchParams.get('bpm_max') ? Number(searchParams.get('bpm_max')) : undefined
  const keyFilter = searchParams.get('key') ?? ''
  const hasAnalysis = searchParams.get('has_analysis')
  const sortBy = searchParams.get('sort_by') ?? 'artist'

  const sources = useQuery({ queryKey: ['sources'], queryFn: api.listSources })
  const tracks = useQuery({
    queryKey: ['tracks', search, sourceId, offset, bpmMin, bpmMax, keyFilter, hasAnalysis, sortBy],
    queryFn: () =>
      api.listTracks({
        search: search || undefined,
        source_id: sourceId,
        bpm_min: bpmMin,
        bpm_max: bpmMax,
        key: keyFilter || undefined,
        has_analysis: hasAnalysis === 'true' ? true : hasAnalysis === 'false' ? false : undefined,
        sort_by: sortBy,
        limit: PAGE_SIZE,
        offset,
      }),
  })

  const missingCount = useQuery({
    queryKey: ['tracks-missing-count'],
    queryFn: () => api.listTracks({ has_analysis: false, limit: 1, offset: 0 }),
  })

  const analyzeMissing = useMutation({
    mutationFn: () => api.analyzeMissingTracks(50),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tracks'] })
      queryClient.invalidateQueries({ queryKey: ['tracks-missing-count'] })
    },
  })

  function updateParams(updates: Record<string, string | null>) {
    const next = new URLSearchParams(searchParams)
    for (const [key, value] of Object.entries(updates)) {
      if (value == null || value === '') next.delete(key)
      else next.set(key, value)
    }
    next.set('offset', '0')
    setSearchParams(next)
  }

  function applySearch() {
    updateParams({ search: searchInput || null })
  }

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-2xl font-semibold text-white">Tracks</h2>
        <p className="text-slate-400">Search, filter by BPM/key, browse your catalog</p>
      </div>

      <div className="flex flex-wrap gap-3">
        <input
          type="search"
          placeholder="Search title, artist, album…"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && applySearch()}
          className="min-w-[200px] rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
        />
        <button type="button" onClick={applySearch} className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500">
          Search
        </button>
        <select
          value={sourceIdParam ?? ''}
          onChange={(e) => updateParams({ source_id: e.target.value || null })}
          className="rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
        >
          <option value="">All sources</option>
          {sources.data?.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
        <input
          type="number"
          placeholder="BPM min"
          value={bpmMin ?? ''}
          onChange={(e) => updateParams({ bpm_min: e.target.value || null })}
          className="w-24 rounded-md border border-slate-600 bg-slate-900 px-2 py-2 text-sm"
        />
        <input
          type="number"
          placeholder="BPM max"
          value={bpmMax ?? ''}
          onChange={(e) => updateParams({ bpm_max: e.target.value || null })}
          className="w-24 rounded-md border border-slate-600 bg-slate-900 px-2 py-2 text-sm"
        />
        <input
          type="text"
          placeholder="Key / Camelot"
          value={keyFilter}
          onChange={(e) => updateParams({ key: e.target.value || null })}
          className="w-28 rounded-md border border-slate-600 bg-slate-900 px-2 py-2 text-sm"
        />
        <select
          value={hasAnalysis ?? ''}
          onChange={(e) => updateParams({ has_analysis: e.target.value || null })}
          className="rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
        >
          <option value="">Any analysis</option>
          <option value="true">Has BPM/key</option>
          <option value="false">Missing analysis</option>
        </select>
        <select
          value={sortBy}
          onChange={(e) => updateParams({ sort_by: e.target.value })}
          className="rounded-md border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
        >
          <option value="artist">Sort: Artist</option>
          <option value="title">Sort: Title</option>
          <option value="bpm">Sort: BPM</option>
          <option value="energy">Sort: Energy</option>
          <option value="imported_at">Sort: Date added</option>
        </select>
        {(missingCount.data?.total ?? 0) > 0 && (
          <button
            type="button"
            disabled={analyzeMissing.isPending}
            onClick={() => analyzeMissing.mutate()}
            className="rounded-md border border-amber-700 px-4 py-2 text-sm text-amber-200 hover:bg-amber-950/40 disabled:opacity-50"
          >
            {analyzeMissing.isPending
              ? 'Analyzing…'
              : `Analyze missing (${missingCount.data?.total})`}
          </button>
        )}
      </div>

      {analyzeMissing.data && (
        <p className="text-sm text-slate-400">
          Analyzed {analyzeMissing.data.analyzed} tracks
          {analyzeMissing.data.failed > 0 && ` · ${analyzeMissing.data.failed} failed`}
        </p>
      )}

      {tracks.isLoading && <p className="text-slate-400">Loading tracks…</p>}
      {tracks.error && <p className="text-red-400">{(tracks.error as Error).message}</p>}

      {tracks.data && (
        <>
          <Pagination
            total={tracks.data.total}
            limit={tracks.data.limit}
            offset={tracks.data.offset}
            onPageChange={(newOffset) => {
              const next = new URLSearchParams(searchParams)
              next.set('offset', String(newOffset))
              setSearchParams(next)
            }}
          />
          <div className="overflow-hidden rounded-lg border border-slate-700">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-800/80 text-slate-300">
                <tr>
                  <th className="px-4 py-2">Title</th>
                  <th className="px-4 py-2">Artist</th>
                  <th className="px-4 py-2">BPM</th>
                  <th className="px-4 py-2">Key</th>
                  <th className="px-4 py-2">Duration</th>
                  <th className="px-4 py-2">Preview</th>
                  <th className="px-4 py-2">Set</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {tracks.data.items.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                      No tracks found. <Link to="/onboarding" className="text-blue-400">Connect Spotify</Link> to get started.
                    </td>
                  </tr>
                )}
                {tracks.data.items.map((track) => (
                  <tr key={track.id} className="hover:bg-slate-800/50">
                    <td className="px-4 py-2">
                      <Link to={`/tracks/${track.id}`} className="font-medium text-blue-400 hover:text-blue-300">
                        {track.title}
                      </Link>
                    </td>
                    <td className="px-4 py-2 text-slate-300">{track.artist ?? '—'}</td>
                    <td className="px-4 py-2 text-slate-300">
                      {track.effective_bpm?.toFixed(1) ?? '—'}
                      {trackAnalysisStatus(track).status === 'failed' && (
                        <span className="ml-1 text-orange-400" title="Analysis failed">⚠</span>
                      )}
                    </td>
                    <td className="px-4 py-2 text-slate-300">{track.effective_key ?? '—'}</td>
                    <td className="px-4 py-2 text-slate-300">{formatDuration(track.duration_seconds)}</td>
                    <td className="px-4 py-2">
                      <TrackPlayer track={track} compact />
                    </td>
                    <td className="px-4 py-2">
                      <AddToSetMenu trackId={track.id} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
