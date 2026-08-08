import { useQuery } from '@tanstack/react-query'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import type { TrackResponse } from '../api/types'
import MixGuidePanel from './MixGuidePanel'
import CamelotMiniWheel from './CamelotMiniWheel'
import { SetTrackListHeader, SetTrackListRow } from './SetTrackListRow'
import { useMixGuide, mixFeature } from '../hooks/useMixGuide'
import { transitionKey, transitionMapFromResults, useTransitionMap } from '../hooks/useTransitionMap'
import Pagination from './Pagination'
import { trackCamelot, trackEnergy } from '../utils/mix'

const PAGE_SIZE = 25

type Props = {
  playlistTrackIds: Set<number>
  onAdd: (trackId: number) => void
  addingTrackId?: number | null
  anchorTrack?: TrackResponse | null
  defaultBpmMin?: number
  defaultBpmMax?: number
  cratePoolTrackIds?: Set<number>
}

export default function SetTrackBrowser({
  playlistTrackIds,
  onAdd,
  addingTrackId,
  anchorTrack,
  defaultBpmMin,
  defaultBpmMax,
  cratePoolTrackIds,
}: Props) {
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [bpmMin, setBpmMin] = useState(defaultBpmMin != null ? String(defaultBpmMin) : '')
  const [bpmMax, setBpmMax] = useState(defaultBpmMax != null ? String(defaultBpmMax) : '')
  const [keyFilter, setKeyFilter] = useState('')
  const [sortBy, setSortBy] = useState('artist')
  const [offset, setOffset] = useState(0)
  const [matchLast, setMatchLast] = useState(false)
  const [limitToCratePool, setLimitToCratePool] = useState(!!cratePoolTrackIds?.size)
  const mixGuideQuery = useMixGuide()
  const guide = mixGuideQuery.data
  const harmonicFeature = mixFeature(guide, 'harmonic_matches')
  const suggestFeature = mixFeature(guide, 'suggest_next')
  const wheelFeature = mixFeature(guide, 'camelot_wheel')

  useEffect(() => {
    if (defaultBpmMin != null) setBpmMin(String(defaultBpmMin))
    if (defaultBpmMax != null) setBpmMax(String(defaultBpmMax))
  }, [defaultBpmMin, defaultBpmMax])

  useEffect(() => {
    setLimitToCratePool(!!cratePoolTrackIds?.size)
  }, [cratePoolTrackIds])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim())
      setOffset(0)
    }, 300)
    return () => window.clearTimeout(timer)
  }, [searchInput])

  const effectiveBpmMin = bpmMin ? Number(bpmMin) : undefined
  const effectiveBpmMax = bpmMax ? Number(bpmMax) : undefined
  const effectiveKey = keyFilter.trim() || undefined

  const tracks = useQuery({
    queryKey: [
      'set-browser-tracks',
      search,
      effectiveBpmMin,
      effectiveBpmMax,
      effectiveKey,
      sortBy,
      offset,
    ],
    queryFn: () =>
      api.listTracks({
        search: search || undefined,
        bpm_min: effectiveBpmMin,
        bpm_max: effectiveBpmMax,
        key: effectiveKey,
        sort_by: sortBy,
        limit: PAGE_SIZE,
        offset,
      }),
  })

  const compatible = useQuery({
    queryKey: ['compatible-tracks', anchorTrack?.id],
    queryFn: () => api.getCompatibleTracks(anchorTrack!.id),
    enabled: matchLast && anchorTrack != null,
  })

  const filteredCompatible = useMemo(() => {
    if (!matchLast) return []
    let items = compatible.data ?? []
    if (search) {
      const q = search.toLowerCase()
      items = items.filter(
        (t) =>
          t.title.toLowerCase().includes(q) ||
          (t.artist?.toLowerCase().includes(q) ?? false) ||
          (t.album?.toLowerCase().includes(q) ?? false),
      )
    }
    if (effectiveBpmMin != null) {
      items = items.filter((t) => t.effective_bpm != null && t.effective_bpm >= effectiveBpmMin)
    }
    if (effectiveBpmMax != null) {
      items = items.filter((t) => t.effective_bpm != null && t.effective_bpm <= effectiveBpmMax)
    }
    if (effectiveKey) {
      const key = effectiveKey.toLowerCase()
      items = items.filter(
        (t) =>
          t.effective_key?.toLowerCase().includes(key) ||
          trackCamelot(t)?.toLowerCase().includes(key),
      )
    }
    const sorted = [...items]
    sorted.sort((a, b) => {
      switch (sortBy) {
        case 'title':
          return a.title.localeCompare(b.title)
        case 'bpm':
          return (a.effective_bpm ?? 0) - (b.effective_bpm ?? 0)
        case 'energy': {
          const ea = trackEnergy(a) ?? 0
          const eb = trackEnergy(b) ?? 0
          return eb - ea
        }
        case 'imported_at':
          return b.imported_at.localeCompare(a.imported_at)
        default:
          return (a.artist ?? '').localeCompare(b.artist ?? '')
      }
    })
    return sorted
  }, [
    matchLast,
    compatible.data,
    search,
    effectiveBpmMin,
    effectiveBpmMax,
    effectiveKey,
    sortBy,
  ])

  const displayItems = useMemo(() => {
    let items
    if (matchLast) {
      items = filteredCompatible
    } else {
      items = tracks.data?.items ?? []
    }
    if (limitToCratePool && cratePoolTrackIds?.size) {
      items = items.filter((track) => cratePoolTrackIds.has(track.id))
    }
    if (matchLast) {
      return items.slice(offset, offset + PAGE_SIZE)
    }
    return items
  }, [
    matchLast,
    filteredCompatible,
    offset,
    tracks.data?.items,
    limitToCratePool,
    cratePoolTrackIds,
  ])

  const transitionPairs = useMemo(() => {
    if (!anchorTrack) return []
    return displayItems.map((track) => ({
      from_track_id: anchorTrack.id,
      to_track_id: track.id,
    }))
  }, [anchorTrack, displayItems])

  const transitions = useTransitionMap(transitionPairs)
  const transitionMap = useMemo(
    () => transitionMapFromResults(transitions.data ?? []),
    [transitions.data],
  )

  function suggestNext() {
    if (!anchorTrack) return
    const tolerance = guide?.bpm_tolerance_percent ?? 6
    const bpm = anchorTrack.effective_bpm
    if (bpm != null) {
      setBpmMin(String(Math.max(0, Math.round(bpm - tolerance))))
      setBpmMax(String(Math.round(bpm + tolerance)))
    } else {
      setBpmMin('')
      setBpmMax('')
    }
    setKeyFilter('')
    setMatchLast(true)
    setSortBy('energy')
    setOffset(0)
  }

  function filterByWheelKey(key: string) {
    setKeyFilter(key)
    setMatchLast(false)
    setOffset(0)
  }

  function applyLastTrackFilters() {
    if (!anchorTrack) return
    const bpm = anchorTrack.effective_bpm
    if (bpm != null) {
      setBpmMin(String(Math.max(0, Math.round(bpm - 6))))
      setBpmMax(String(Math.round(bpm + 6)))
    }
    const key = trackCamelot(anchorTrack)
    if (key) setKeyFilter(key)
    setMatchLast(true)
    setOffset(0)
  }

  function clearFilters() {
    setSearchInput('')
    setSearch('')
    setBpmMin('')
    setBpmMax('')
    setKeyFilter('')
    setMatchLast(false)
    setOffset(0)
  }

  const total = matchLast ? filteredCompatible.length : (tracks.data?.total ?? 0)
  const hasFilters = Boolean(search || bpmMin || bpmMax || keyFilter || matchLast)

  return (
    <div className="flex h-full min-h-[28rem] flex-col rounded-lg border border-slate-700 bg-slate-900/50">
      {guide && <div className="border-b border-slate-700 p-3"><MixGuidePanel guide={guide} /></div>}
      <div className="border-b border-slate-700 p-4">
        <h3 className="font-medium text-white">Your library</h3>
        <p className="mt-1 text-xs text-slate-400">
          Search by title, artist, or album. Filter by BPM and key, then add tracks to your set.
        </p>

        {anchorTrack && (
          <div className="mt-4 space-y-3 rounded-md border border-slate-700/80 bg-slate-950/50 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs font-medium text-slate-300">
                {wheelFeature?.title ?? 'Camelot wheel'} — anchor: {anchorTrack.title}
              </p>
              <button
                type="button"
                onClick={suggestNext}
                title={suggestFeature?.description}
                className="rounded-md bg-violet-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-violet-500"
              >
                {suggestFeature?.title ?? 'Dig next track'}
              </button>
            </div>
            <CamelotMiniWheel
              trackId={anchorTrack.id}
              selectedKey={keyFilter || undefined}
              onSelectKey={filterByWheelKey}
            />
          </div>
        )}

        <div className="mt-3 space-y-2">
          <input
            type="search"
            placeholder="Search title, artist, album…"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="w-full rounded-md border border-slate-600 bg-slate-950 px-3 py-2 text-sm"
          />
          <div className="flex flex-wrap gap-2">
            <input
              type="number"
              placeholder="BPM min"
              value={bpmMin}
              onChange={(e) => {
                setBpmMin(e.target.value)
                setOffset(0)
                setMatchLast(false)
              }}
              className="w-24 rounded-md border border-slate-600 bg-slate-950 px-2 py-1.5 text-sm"
            />
            <input
              type="number"
              placeholder="BPM max"
              value={bpmMax}
              onChange={(e) => {
                setBpmMax(e.target.value)
                setOffset(0)
                setMatchLast(false)
              }}
              className="w-24 rounded-md border border-slate-600 bg-slate-950 px-2 py-1.5 text-sm"
            />
            <input
              type="text"
              placeholder="Key / Camelot"
              value={keyFilter}
              onChange={(e) => {
                setKeyFilter(e.target.value)
                setOffset(0)
                setMatchLast(false)
              }}
              className="w-28 rounded-md border border-slate-600 bg-slate-950 px-2 py-1.5 text-sm"
            />
            <select
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value)
                setOffset(0)
              }}
              className="rounded-md border border-slate-600 bg-slate-950 px-2 py-1.5 text-sm"
            >
              <option value="artist">Artist</option>
              <option value="title">Title</option>
              <option value="bpm">BPM</option>
              <option value="energy">Energy</option>
              <option value="imported_at">Date added</option>
            </select>
          </div>
          <div className="flex flex-wrap gap-2">
            {anchorTrack && (
              <button
                type="button"
                onClick={applyLastTrackFilters}
                className="rounded-md border border-violet-700 px-2 py-1 text-xs text-violet-300 hover:bg-violet-950/50"
              >
                Match anchor ({anchorTrack.title})
              </button>
            )}
            {anchorTrack && (
              <button
                type="button"
                onClick={() => {
                  setMatchLast((v) => !v)
                  setOffset(0)
                }}
                className={`rounded-md border px-2 py-1 text-xs ${
                  matchLast
                    ? 'border-emerald-600 bg-emerald-950/40 text-emerald-300'
                    : 'border-slate-600 text-slate-400 hover:bg-slate-800'
                }`}
                title={harmonicFeature?.description}
              >
                {matchLast
                  ? `Showing ${harmonicFeature?.title ?? 'harmonic matches'}`
                  : harmonicFeature?.title ?? 'Harmonic matches only'}
              </button>
            )}
            {cratePoolTrackIds && cratePoolTrackIds.size > 0 && (
              <label className="flex items-center gap-2 text-xs text-slate-400">
                <input
                  type="checkbox"
                  checked={limitToCratePool}
                  onChange={(e) => setLimitToCratePool(e.target.checked)}
                />
                Only linked crates ({cratePoolTrackIds.size})
              </label>
            )}
            {hasFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="rounded-md px-2 py-1 text-xs text-slate-400 hover:text-white"
              >
                Clear filters
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto overflow-x-auto">
        {tracks.isLoading && <p className="p-4 text-sm text-slate-400">Loading tracks…</p>}
        {tracks.error && (
          <p className="p-4 text-sm text-red-400">{(tracks.error as Error).message}</p>
        )}
        {matchLast && compatible.isLoading && (
          <p className="p-4 text-sm text-slate-400">Finding compatible tracks…</p>
        )}

        {!tracks.isLoading && displayItems.length === 0 && (
          <p className="p-8 text-center text-sm text-slate-400">
            No tracks match your filters.
            {hasFilters ? ' Try clearing filters.' : ' Import music from Sources first.'}
          </p>
        )}

        {displayItems.length > 0 && (
          <div className="min-w-[34rem]">
            <SetTrackListHeader guide={guide} />
            {displayItems.map((track) => {
              const inSet = playlistTrackIds.has(track.id)
              const transition =
                anchorTrack != null
                  ? transitionMap.get(transitionKey(anchorTrack.id, track.id))
                  : undefined
              return (
                <SetTrackListRow
                  key={track.id}
                  track={track}
                  guide={guide}
                  quality={transition?.status ?? null}
                  transitionSummary={transition?.summary}
                  pitchAdjustPercent={transition?.pitch_adjust_percent}
                  inSet={inSet}
                  adding={addingTrackId === track.id}
                  onAdd={() => onAdd(track.id)}
                />
              )
            })}
          </div>
        )}
      </div>

      {(matchLast ? filteredCompatible.length > PAGE_SIZE : tracks.data && tracks.data.total > PAGE_SIZE) && (
        <div className="border-t border-slate-700 p-3">
          <Pagination
            total={total}
            limit={PAGE_SIZE}
            offset={offset}
            onPageChange={setOffset}
          />
        </div>
      )}
    </div>
  )
}
