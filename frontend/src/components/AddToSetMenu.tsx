import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function AddToSetMenu({ trackId }: { trackId: number }) {
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const playlists = useQuery({
    queryKey: ['playlists'],
    queryFn: api.listPlaylists,
    enabled: open,
  })

  const add = useMutation({
    mutationFn: (playlistId: number) => api.addTrackToPlaylist(playlistId, trackId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['playlists'] })
      setOpen(false)
    },
  })

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="rounded-md border border-slate-600 px-2 py-1 text-xs text-slate-300 hover:bg-slate-800"
      >
        Add to set
      </button>
    )
  }

  return (
    <div className="relative">
      <div className="absolute right-0 z-10 mt-1 min-w-[10rem] rounded-md border border-slate-600 bg-slate-900 py-1 shadow-lg">
        {playlists.isLoading && (
          <p className="px-3 py-2 text-xs text-slate-400">Loading sets…</p>
        )}
        {playlists.data?.length === 0 && (
          <p className="px-3 py-2 text-xs text-slate-400">
            No sets yet. <Link to="/sets" className="text-blue-400">Create one</Link>
          </p>
        )}
        {playlists.data?.map((pl) => {
          const inSet = pl.tracks.some((t) => t.track_id === trackId)
          return (
            <button
              key={pl.id}
              type="button"
              disabled={inSet || add.isPending}
              onClick={() => add.mutate(pl.id)}
              className="block w-full px-3 py-2 text-left text-xs hover:bg-slate-800 disabled:opacity-40"
            >
              {pl.name}
              {inSet && <span className="ml-1 text-slate-500">(added)</span>}
            </button>
          )
        })}
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="block w-full border-t border-slate-700 px-3 py-2 text-left text-xs text-slate-500 hover:bg-slate-800"
        >
          Cancel
        </button>
      </div>
      <button
        type="button"
        onClick={() => setOpen(false)}
        className="rounded-md border border-blue-600 px-2 py-1 text-xs text-blue-300"
      >
        …
      </button>
    </div>
  )
}
