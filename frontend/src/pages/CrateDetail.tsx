import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'
import Pagination from '../components/Pagination'
import { trackEnergy } from '../utils/mix'

const PAGE_SIZE = 25

const ENERGY_OPTIONS = [
  { value: '', label: 'Any energy' },
  { value: 'low', label: 'Low (0–45%)' },
  { value: 'medium', label: 'Medium (35–65%)' },
  { value: 'high', label: 'High (55–100%)' },
  { value: 'mixed', label: 'Mixed' },
]

export default function CrateDetail() {
  const { canEdit } = useWorkspaceRole()
  const { id } = useParams<{ id: string }>()
  const crateId = Number(id)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [offset, setOffset] = useState(0)
  const [addingTrackId, setAddingTrackId] = useState<number | null>(null)
  const [bpmMin, setBpmMin] = useState('')
  const [bpmMax, setBpmMax] = useState('')
  const [energyFocus, setEnergyFocus] = useState('')

  const crate = useQuery({
    queryKey: ['crate', crateId],
    queryFn: () => api.getCrate(crateId),
    enabled: !Number.isNaN(crateId),
  })

  useEffect(() => {
    if (!crate.data) return
    setBpmMin(crate.data.bpm_min != null ? String(crate.data.bpm_min) : '')
    setBpmMax(crate.data.bpm_max != null ? String(crate.data.bpm_max) : '')
    setEnergyFocus(crate.data.energy_focus ?? '')
  }, [crate.data])

  const crateTrackIds = useMemo(
    () => new Set((crate.data?.tracks ?? []).map((t) => t.track_id)),
    [crate.data?.tracks],
  )

  const matching = useQuery({
    queryKey: ['crate-matching', crateId, crate.data?.updated_at],
    queryFn: () => api.getCrateMatchingTracks(crateId, 20),
    enabled: !!crate.data,
  })

  const library = useQuery({
    queryKey: ['crate-browse', crateId, search, offset, crate.data?.bpm_min, crate.data?.bpm_max],
    queryFn: () =>
      api.listTracks({
        search: search || undefined,
        bpm_min: crate.data?.bpm_min ?? undefined,
        bpm_max: crate.data?.bpm_max ?? undefined,
        limit: PAGE_SIZE,
        offset,
        sort_by: 'artist',
      }),
    enabled: !!crate.data,
  })

  const saveFeel = useMutation({
    mutationFn: () =>
      api.patchCrate(crateId, {
        bpm_min: bpmMin ? Number(bpmMin) : null,
        bpm_max: bpmMax ? Number(bpmMax) : null,
        energy_focus: energyFocus || null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['crate', crateId] })
      queryClient.invalidateQueries({ queryKey: ['crate-matching', crateId] })
    },
  })

  const addTrack = useMutation({
    mutationFn: (trackId: number) => api.addTrackToCrate(crateId, trackId),
    onMutate: (trackId) => setAddingTrackId(trackId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['crate', crateId] })
      queryClient.invalidateQueries({ queryKey: ['crate-matching', crateId] })
    },
    onSettled: () => setAddingTrackId(null),
  })

  const removeTrack = useMutation({
    mutationFn: (trackId: number) => api.removeTrackFromCrate(crateId, trackId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['crate', crateId] }),
  })

  const autoFill = useMutation({
    mutationFn: () => api.autoFillCrate(crateId, 30),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['crate', crateId] })
      queryClient.invalidateQueries({ queryKey: ['crate-matching', crateId] })
    },
  })

  const buildSet = useMutation({
    mutationFn: () => api.createSetFromCrate(crateId),
    onSuccess: (playlist) => navigate(`/sets/${playlist.id}`),
  })

  const deleteCrate = useMutation({
    mutationFn: () => api.deleteCrate(crateId),
    onSuccess: () => navigate('/crates'),
  })

  const crateTracks = useQuery({
    queryKey: ['crate-track-details', crateId, crate.data?.tracks],
    queryFn: async () => {
      const entries = crate.data?.tracks ?? []
      return Promise.all(entries.map((e) => api.getTrack(e.track_id)))
    },
    enabled: !!crate.data?.tracks?.length,
  })

  if (crate.isLoading) return <p className="text-slate-400">Loading crate…</p>
  if (crate.error) return <p className="text-red-400">{(crate.error as Error).message}</p>
  if (!crate.data) return <p className="text-slate-400">Crate not found.</p>

  const c = crate.data

  return (
    <div className="space-y-6">
      <Link to="/crates" className="text-sm text-blue-400 hover:text-blue-300">
        ← All crates
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold text-white">{c.name}</h2>
          {c.description && <p className="text-slate-400">{c.description}</p>}
          <p className="mt-1 text-sm text-slate-500">
            {c.genre ?? 'any genre'}
            {c.bpm_min != null && c.bpm_max != null
              ? ` · ${c.bpm_min}–${c.bpm_max} BPM`
              : ''}
            {c.energy_focus ? ` · ${c.energy_focus} energy` : ''}
            {' · '}
            {c.tracks.length} track{c.tracks.length === 1 ? '' : 's'}
          </p>
        </div>
        {canEdit && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={autoFill.isPending}
              onClick={() => autoFill.mutate()}
              className="rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800 disabled:opacity-50"
            >
              {autoFill.isPending ? 'Matching…' : 'Auto-fill matching tracks'}
            </button>
            <button
              type="button"
              disabled={buildSet.isPending}
              onClick={() => buildSet.mutate()}
              className="rounded-md bg-blue-600 px-3 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
            >
              {buildSet.isPending ? 'Creating…' : 'Build set from crate'}
            </button>
            <button
              type="button"
              onClick={() => {
                if (window.confirm('Delete this crate?')) deleteCrate.mutate()
              }}
              className="rounded-md border border-red-800 px-3 py-2 text-sm text-red-300 hover:bg-red-950/50"
            >
              Delete
            </button>
          </div>
        )}
      </div>

      {canEdit && (
        <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <h3 className="mb-3 font-medium text-white">Crate feel</h3>
          <p className="mb-3 text-sm text-slate-400">
            Define BPM and energy targets. Auto-fill picks tracks from your library whose metadata
            matches this feel.
          </p>
          <div className="flex flex-wrap gap-3">
            <input
              placeholder="BPM min"
              value={bpmMin}
              onChange={(e) => setBpmMin(e.target.value)}
              className="w-24 rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            />
            <input
              placeholder="BPM max"
              value={bpmMax}
              onChange={(e) => setBpmMax(e.target.value)}
              className="w-24 rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            />
            <select
              value={energyFocus}
              onChange={(e) => setEnergyFocus(e.target.value)}
              className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            >
              {ENERGY_OPTIONS.map((opt) => (
                <option key={opt.value || 'any'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              disabled={saveFeel.isPending}
              onClick={() => saveFeel.mutate()}
              className="rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800"
            >
              {saveFeel.isPending ? 'Saving…' : 'Save feel'}
            </button>
          </div>
        </section>
      )}

      {(matching.data?.length ?? 0) > 0 && (
        <section className="rounded-lg border border-violet-800/50 bg-violet-950/20 p-4">
          <h3 className="mb-2 font-medium text-white">Matching tracks preview</h3>
          <p className="mb-3 text-xs text-slate-400">
            Tracks in your library that fit this crate&apos;s BPM + energy profile (not yet in the
            crate).
          </p>
          <ul className="space-y-1 text-sm">
            {matching.data?.map((track) => (
              <li key={track.id} className="flex items-center justify-between gap-2">
                <span>
                  {track.title}
                  <span className="ml-2 text-xs text-slate-500">
                    {track.artist} · {track.effective_bpm?.toFixed(0) ?? '—'} BPM
                    {trackEnergy(track) != null && ` · E${Math.round(trackEnergy(track)! * 100)}`}
                  </span>
                </span>
                {canEdit && (
                  <button
                    type="button"
                    onClick={() => addTrack.mutate(track.id)}
                    className="rounded border border-slate-600 px-2 py-0.5 text-xs hover:bg-slate-800"
                  >
                    Add
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <h3 className="mb-3 font-medium text-white">Dig pool</h3>
          {c.tracks.length === 0 ? (
            <p className="text-sm text-slate-400">Empty — set the feel above and auto-fill, or browse manually.</p>
          ) : (
            <ul className="space-y-2">
              {(crateTracks.data ?? []).map((track) => (
                <li
                  key={track.id}
                  className="flex items-center justify-between gap-2 rounded border border-slate-700 px-3 py-2 text-sm"
                >
                  <div>
                    <Link to={`/tracks/${track.id}`} className="text-slate-200 hover:text-white">
                      {track.title}
                    </Link>
                    <span className="ml-2 text-xs text-slate-500">
                      {track.artist} · {track.effective_bpm?.toFixed(0) ?? '—'} BPM
                    </span>
                  </div>
                  {canEdit && (
                    <button
                      type="button"
                      onClick={() => removeTrack.mutate(track.id)}
                      className="text-xs text-red-400 hover:text-red-300"
                    >
                      Remove
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>

        {canEdit && (
          <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
            <h3 className="mb-3 font-medium text-white">Add from library</h3>
            <input
              placeholder="Search tracks…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setOffset(0)
              }}
              className="mb-3 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            />
            <ul className="space-y-1">
              {(library.data?.items ?? []).map((track) => (
                <li
                  key={track.id}
                  className="flex items-center justify-between gap-2 rounded px-2 py-1.5 text-sm hover:bg-slate-800/50"
                >
                  <div className="min-w-0">
                    <span className="text-slate-200">{track.title}</span>
                    <span className="ml-2 text-xs text-slate-500">
                      {track.artist} · {track.effective_bpm?.toFixed(0) ?? '—'} BPM
                    </span>
                  </div>
                  {crateTrackIds.has(track.id) ? (
                    <span className="text-xs text-slate-500">In crate</span>
                  ) : (
                    <button
                      type="button"
                      disabled={addingTrackId === track.id}
                      onClick={() => addTrack.mutate(track.id)}
                      className="shrink-0 rounded border border-slate-600 px-2 py-0.5 text-xs hover:bg-slate-800"
                    >
                      Add
                    </button>
                  )}
                </li>
              ))}
            </ul>
            {library.data && (
              <Pagination
                offset={offset}
                limit={PAGE_SIZE}
                total={library.data.total}
                onPageChange={setOffset}
              />
            )}
          </section>
        )}
      </div>
    </div>
  )
}
