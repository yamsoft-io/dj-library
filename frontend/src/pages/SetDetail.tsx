import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import SetTrackBrowser from '../components/SetTrackBrowser'
import SetStatsBar from '../components/SetStatsBar'
import DigSuggestions from '../components/DigSuggestions'
import SetHealthPanel from '../components/SetHealthPanel'
import EnergyArc from '../components/EnergyArc'
import { SetTrackListHeader, SetTrackListRow } from '../components/SetTrackListRow'
import { transitionKey, transitionMapFromResults, useTransitionMap } from '../hooks/useTransitionMap'
import { useMixGuide } from '../hooks/useMixGuide'
import { formatDuration } from '../utils/format'
import GigFeedbackPanel from '../components/GigFeedbackPanel'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'

export default function SetDetail() {
  const { canEdit } = useWorkspaceRole()
  const { id } = useParams<{ id: string }>()
  const playlistId = Number(id)
  const queryClient = useQueryClient()
  const [dragIndex, setDragIndex] = useState<number | null>(null)
  const [addingTrackId, setAddingTrackId] = useState<number | null>(null)
  const [anchorTrackId, setAnchorTrackId] = useState<number | null>(null)
  const mixGuideQuery = useMixGuide()
  const guide = mixGuideQuery.data

  const playlist = useQuery({
    queryKey: ['playlist', playlistId],
    queryFn: () => api.getSet(playlistId),
    enabled: !Number.isNaN(playlistId),
  })

  const cratePool = useQuery({
    queryKey: ['set-crate-pool', playlistId, playlist.data?.crate_ids],
    queryFn: () => api.getSetCratePool(playlistId),
    enabled: !Number.isNaN(playlistId) && (playlist.data?.crate_ids?.length ?? 0) > 0,
  })

  const linkedCrates = useQuery({
    queryKey: ['linked-crates', playlist.data?.crate_ids],
    queryFn: async () => {
      const ids = playlist.data?.crate_ids ?? []
      return Promise.all(ids.map((id) => api.getCrate(id)))
    },
    enabled: (playlist.data?.crate_ids?.length ?? 0) > 0,
  })

  const trackQueries = useQuery({
    queryKey: ['playlist-tracks', playlistId, playlist.data?.tracks],
    queryFn: async () => {
      const entries = playlist.data?.tracks ?? []
      const tracks = await Promise.all(entries.map((e) => api.getTrack(e.track_id)))
      return tracks
    },
    enabled: !!playlist.data,
  })

  const share = useMutation({
    mutationFn: () => api.sharePlaylist(playlistId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] }),
  })

  const unshare = useMutation({
    mutationFn: () => api.unsharePlaylist(playlistId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] }),
  })

  const removeTrack = useMutation({
    mutationFn: (trackId: number) => api.removeTrackFromPlaylist(playlistId, trackId),
    onSuccess: (_data, trackId) => {
      queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['playlist-tracks', playlistId] })
      if (trackId === anchorTrackId) setAnchorTrackId(null)
    },
  })

  const moveTrack = useMutation({
    mutationFn: (trackIds: number[]) => api.reorderPlaylist(playlistId, trackIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['playlist-tracks', playlistId] })
    },
  })

  const optimizeOrder = useMutation({
    mutationFn: () => api.optimizeSetOrder(playlistId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['playlist-tracks', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['energy-arc', playlistId] })
    },
  })

  const balanceEnergy = useMutation({
    mutationFn: () => api.balancePlaylistEnergy(playlistId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['playlist-tracks', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['energy-arc', playlistId] })
    },
  })

  const energyArc = useQuery({
    queryKey: ['energy-arc', playlistId],
    queryFn: () => api.getPlaylistEnergyArc(playlistId),
    enabled: !Number.isNaN(playlistId) && !!playlist.data?.tracks?.length,
  })

  const updateNotes = useMutation({
    mutationFn: ({ trackId, notes }: { trackId: number; notes: string | null }) =>
      api.updatePlaylistTrackNotes(playlistId, trackId, notes),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] }),
  })

  const addTrack = useMutation({
    mutationFn: (trackId: number) => api.addTrackToPlaylist(playlistId, trackId),
    onMutate: (trackId) => setAddingTrackId(trackId),
    onSuccess: (_data, trackId) => {
      queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] })
      queryClient.invalidateQueries({ queryKey: ['playlist-tracks', playlistId] })
      setAnchorTrackId(trackId)
    },
    onSettled: () => setAddingTrackId(null),
  })

  const playlistTrackIds = useMemo(
    () => new Set((playlist.data?.tracks ?? []).map((t) => t.track_id)),
    [playlist.data?.tracks],
  )

  const ordered = useMemo(
    () => [...(playlist.data?.tracks ?? [])].sort((a, b) => a.position - b.position),
    [playlist.data?.tracks],
  )

  const tracks = trackQueries.data ?? []
  const tracksById = useMemo(
    () => new Map(tracks.map((t) => [t.id, { title: t.title, artist: t.artist }])),
    [tracks],
  )
  const orderedTracks = useMemo(
    () =>
      ordered
        .map((e) => tracks.find((t) => t.id === e.track_id))
        .filter((t): t is NonNullable<typeof t> => t != null),
    [ordered, tracks],
  )
  const lastTrack = orderedTracks.length > 0 ? orderedTracks[orderedTracks.length - 1] : null

  const anchorTrack = useMemo(() => {
    if (anchorTrackId != null) {
      const selected = orderedTracks.find((t) => t.id === anchorTrackId)
      if (selected) return selected
    }
    return lastTrack
  }, [anchorTrackId, orderedTracks, lastTrack])

  useEffect(() => {
    if (orderedTracks.length === 0) {
      setAnchorTrackId(null)
      return
    }
    const anchorStillInSet =
      anchorTrackId != null && orderedTracks.some((t) => t.id === anchorTrackId)
    if (!anchorStillInSet) {
      setAnchorTrackId(orderedTracks[orderedTracks.length - 1].id)
    }
  }, [orderedTracks, anchorTrackId])

  const setTransitionPairs = useMemo(() => {
    const pairs = []
    for (let i = 1; i < ordered.length; i += 1) {
      pairs.push({
        from_track_id: ordered[i - 1].track_id,
        to_track_id: ordered[i].track_id,
      })
    }
    return pairs
  }, [ordered])

  const setTransitions = useTransitionMap(setTransitionPairs)
  const setTransitionMap = useMemo(
    () => transitionMapFromResults(setTransitions.data ?? []),
    [setTransitions.data],
  )

  if (playlist.isLoading) return <p className="text-slate-400">Loading set…</p>
  if (playlist.error) {
    return <p className="text-red-400">{(playlist.error as Error).message}</p>
  }
  if (!playlist.data) return <p className="text-slate-400">Set not found.</p>

  const pl = playlist.data

  const shareUrl =
    pl.share_token && typeof window !== 'undefined'
      ? `${window.location.origin}/shared/${pl.share_token}`
      : null

  const totalDuration = orderedTracks.reduce((sum, t) => sum + (t.duration_seconds ?? 0), 0)

  function reorder(from: number, to: number) {
    if (from === to) return
    const ids = ordered.map((e) => e.track_id)
    const [moved] = ids.splice(from, 1)
    ids.splice(to, 0, moved)
    moveTrack.mutate(ids)
  }

  return (
    <div className="space-y-6">
      <Link to="/sets" className="text-sm text-blue-400 hover:text-blue-300">
        ← All sets
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold text-white">
            {pl.name}
            {pl.version_number > 1 && (
              <span className="ml-2 text-sm font-normal text-violet-400">
                v{pl.version_number}
              </span>
            )}
          </h2>
          {pl.description && <p className="text-slate-400">{pl.description}</p>}
          {linkedCrates.data && linkedCrates.data.length > 0 && (
            <p className="mt-1 text-sm text-slate-500">
              Source crates:{' '}
              {linkedCrates.data.map((crate, index) => (
                <span key={crate.id}>
                  {index > 0 && ', '}
                  <Link to={`/crates/${crate.id}`} className="text-blue-400 hover:text-blue-300">
                    {crate.name}
                  </Link>
                </span>
              ))}
              {cratePool.data?.bpm_min != null && cratePool.data?.bpm_max != null && (
                <span>
                  {' '}
                  · {cratePool.data.bpm_min}–{cratePool.data.bpm_max} BPM
                </span>
              )}
              {cratePool.data && cratePool.data.track_count > 0 && (
                <span> · {cratePool.data.track_count} tracks in dig pool</span>
              )}
            </p>
          )}
          <p className="mt-1 text-sm text-slate-500">
            {ordered.length} track{ordered.length === 1 ? '' : 's'}
            {totalDuration > 0 && ` · ${formatDuration(totalDuration)} total`}
          </p>
          {orderedTracks.length > 0 && (
            <div className="mt-2">
              <SetStatsBar tracks={orderedTracks} />
            </div>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          {canEdit && (
            <>
              <button
                type="button"
                onClick={() => share.mutate()}
                className="rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800"
              >
                {pl.is_public ? 'Update share link' : 'Enable sharing'}
              </button>
              {pl.is_public && (
                <button
                  type="button"
                  onClick={() => unshare.mutate()}
                  className="rounded-md border border-slate-600 px-3 py-2 text-sm text-slate-400 hover:bg-slate-800"
                >
                  Disable sharing
                </button>
              )}
            </>
          )}
          <Link
            to={`/sets/${pl.id}/gig`}
            className="rounded-md border border-violet-700 px-3 py-2 text-sm text-violet-300 hover:bg-violet-950/50"
          >
            Gig mode
          </Link>
          <Link
            to={`/export?playlist_id=${pl.id}`}
            className="rounded-md bg-blue-600 px-3 py-2 text-sm font-medium hover:bg-blue-500"
          >
            Export set
          </Link>
        </div>
      </div>

      {shareUrl && (
        <div className="rounded border border-slate-700 bg-slate-900/50 p-3 text-sm space-y-2">
          <p className="text-slate-400">Share link</p>
          <code className="break-all text-emerald-300">{shareUrl}</code>
          {pl.share_token && (
            <p className="text-xs text-slate-500">
              Embed:{' '}
              <code className="text-slate-400">
                {`<iframe src="${typeof window !== 'undefined' ? window.location.origin : ''}/embed/set/${pl.share_token}" width="400" height="500" />`}
              </code>
            </p>
          )}
        </div>
      )}

      {canEdit && (
        <GigFeedbackPanel
          playlist={pl}
          tracksById={tracksById}
          onVersionCreated={() => {
            queryClient.invalidateQueries({ queryKey: ['playlists'] })
            queryClient.invalidateQueries({ queryKey: ['playlist', playlistId] })
          }}
        />
      )}

      {orderedTracks.length > 1 && <SetHealthPanel playlistId={playlistId} />}

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2 xl:gap-6">
        <div className="min-w-0">
        {canEdit ? (
        <SetTrackBrowser
          playlistTrackIds={playlistTrackIds}
          onAdd={(trackId) => addTrack.mutate(trackId)}
          addingTrackId={addingTrackId}
          anchorTrack={anchorTrack}
          defaultBpmMin={cratePool.data?.bpm_min ?? undefined}
          defaultBpmMax={cratePool.data?.bpm_max ?? undefined}
          cratePoolTrackIds={
            cratePool.data?.track_ids?.length
              ? new Set(cratePool.data.track_ids)
              : undefined
          }
        />
        ) : (
          <p className="rounded-lg border border-slate-700 bg-slate-900/50 p-6 text-sm text-slate-400">
            Viewer access — browse the current set on the right. You cannot add tracks.
          </p>
        )}
        </div>

        <div className="flex min-h-[28rem] min-w-0 flex-col rounded-lg border border-slate-700 bg-slate-900/50">
          <div className="border-b border-slate-700 p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 className="font-medium text-white">Current set</h3>
                <p className="mt-1 text-xs text-slate-400">
                  Drag to reorder. Click ⚓ to anchor suggestions — mix column scores vs the track above.
                </p>
              </div>
              {ordered.length > 2 && canEdit && (
                <button
                  type="button"
                  disabled={optimizeOrder.isPending}
                  onClick={() => optimizeOrder.mutate()}
                  className="rounded-md border border-violet-700 px-3 py-1.5 text-xs text-violet-300 hover:bg-violet-950/50 disabled:opacity-50"
                  title="Reorder tracks to improve transitions (keeps your opening track first)"
                >
                  {optimizeOrder.isPending ? 'Smoothing…' : 'Smooth transitions'}
                </button>
              )}
            </div>
            {orderedTracks.length > 0 && energyArc.data && (
              <div className="mt-3">
                <EnergyArc
                  arc={energyArc.data}
                  onBalance={canEdit ? () => balanceEnergy.mutate() : undefined}
                  balancing={balanceEnergy.isPending}
                />
              </div>
            )}
          </div>

          <div className="flex-1 overflow-y-auto overflow-x-auto">
            {ordered.length === 0 ? (
              <p className="p-8 text-center text-sm text-slate-400">
                No tracks yet — search your library on the left and click Add.
              </p>
            ) : (
              <div className="min-w-[34rem]">
                <SetTrackListHeader variant="set" guide={guide} />
                {ordered.map((entry, index) => {
                  const track = tracks.find((t) => t.id === entry.track_id)
                  if (!track) return null
                  const prevId = index > 0 ? ordered[index - 1].track_id : null
                  const transition =
                    prevId != null
                      ? setTransitionMap.get(transitionKey(prevId, entry.track_id))
                      : undefined
                  return (
                    <SetTrackListRow
                      key={entry.track_id}
                      track={track}
                      index={index + 1}
                      guide={guide}
                      quality={transition?.status ?? (index === 0 ? null : 'unknown')}
                      transitionSummary={transition?.summary}
                      pitchAdjustPercent={transition?.pitch_adjust_percent}
                      notes={entry.notes}
                      onNotesChange={(value) =>
                        canEdit &&
                        updateNotes.mutate({
                          trackId: entry.track_id,
                          notes: value.trim() || null,
                        })
                      }
                      variant="set"
                      linkTitle={false}
                      isAnchor={anchorTrack?.id === track.id}
                      onSetAnchor={() => setAnchorTrackId(track.id)}
                      draggable={canEdit}
                      dimmed={dragIndex === index}
                      onDragStart={() => setDragIndex(index)}
                      onDragOver={(e) => e.preventDefault()}
                      onDrop={() => {
                        if (dragIndex != null) reorder(dragIndex, index)
                        setDragIndex(null)
                      }}
                      onRemove={() => canEdit && removeTrack.mutate(entry.track_id)}
                    />
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      <DigSuggestions
        playlistId={playlistId}
        onAdd={(trackId) => addTrack.mutate(trackId)}
        addingTrackId={addingTrackId}
      />
    </div>
  )
}
