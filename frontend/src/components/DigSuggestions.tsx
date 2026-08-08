import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function DigSuggestions({
  playlistId,
  onAdd,
  addingTrackId,
}: {
  playlistId: number
  onAdd: (trackId: number) => void
  addingTrackId: number | null
}) {
  const suggestions = useQuery({
    queryKey: ['set-suggestions', playlistId],
    queryFn: () => api.getSetSuggestions(playlistId, 5),
  })
  const hiddenGems = useQuery({
    queryKey: ['hidden-gems'],
    queryFn: () => api.getHiddenGems(5),
  })
  const stale = useQuery({
    queryKey: ['stale-tracks'],
    queryFn: () => api.getStaleTracks(90, 5),
  })

  return (
    <div className="space-y-4 rounded-lg border border-slate-700 bg-slate-900/40 p-4 text-sm">
      <h4 className="font-medium text-white">Dig suggestions</h4>

      <SuggestionList
        title="Dig next track (energy + BPM + key)"
        tracks={suggestions.data}
        loading={suggestions.isLoading}
        onAdd={onAdd}
        addingTrackId={addingTrackId}
      />
      <SuggestionList
        title="Hidden gems (not in any set)"
        tracks={hiddenGems.data}
        loading={hiddenGems.isLoading}
        onAdd={onAdd}
        addingTrackId={addingTrackId}
      />
      <SuggestionList
        title="Stale picks (90+ days)"
        tracks={stale.data}
        loading={stale.isLoading}
        onAdd={onAdd}
        addingTrackId={addingTrackId}
      />
    </div>
  )
}

function SuggestionList({
  title,
  tracks,
  loading,
  onAdd,
  addingTrackId,
}: {
  title: string
  tracks?: { id: number; title: string; artist: string | null; effective_bpm: number | null }[]
  loading: boolean
  onAdd: (id: number) => void
  addingTrackId: number | null
}) {
  if (loading) return <p className="text-xs text-slate-500">{title}…</p>
  if (!tracks?.length) return null
  return (
    <div>
      <p className="text-xs text-slate-500">{title}</p>
      <ul className="mt-1 space-y-1">
        {tracks.map((track) => (
          <li key={track.id} className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <Link to={`/tracks/${track.id}`} className="text-slate-200 hover:text-white">
                {track.title}
              </Link>
              <span className="ml-2 text-xs text-slate-500">
                {track.artist} · {track.effective_bpm?.toFixed(0) ?? '—'} BPM
              </span>
            </div>
            <button
              type="button"
              disabled={addingTrackId === track.id}
              onClick={() => onAdd(track.id)}
              className="shrink-0 rounded border border-slate-600 px-2 py-0.5 text-xs hover:bg-slate-800"
            >
              Add
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
