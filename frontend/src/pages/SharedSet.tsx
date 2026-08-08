import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { api, trackSpotifyMeta } from '../api/client'
import AudioPreview from '../components/AudioPreview'

function formatDuration(seconds: number | null) {
  if (seconds == null) return '—'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export default function SharedSet() {
  const { token } = useParams<{ token: string }>()
  const shared = useQuery({
    queryKey: ['shared', token],
    queryFn: () => api.getSharedPlaylist(token!),
    enabled: !!token,
  })

  useEffect(() => {
    if (!shared.data) return
    document.title = `${shared.data.name} — DJ Library Copilot`
    const setMeta = (property: string, content: string) => {
      let el = document.querySelector(`meta[property="${property}"]`)
      if (!el) {
        el = document.createElement('meta')
        el.setAttribute('property', property)
        document.head.appendChild(el)
      }
      el.setAttribute('content', content)
    }
    setMeta('og:title', shared.data.name)
    setMeta('og:description', shared.data.description || `${shared.data.tracks.length} tracks`)
    setMeta('og:type', 'website')
  }, [shared.data])

  if (shared.isLoading) return <p className="text-slate-400 p-6">Loading shared set…</p>
  if (shared.error) {
    return <p className="p-6 text-red-400">{(shared.error as Error).message}</p>
  }
  if (!shared.data) return null

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">{shared.data.name}</h1>
        {shared.data.description && (
          <p className="mt-1 text-slate-400">{shared.data.description}</p>
        )}
        <p className="mt-2 text-xs text-slate-500">{shared.data.tracks.length} tracks · Shared set</p>
      </div>
      <ol className="divide-y divide-slate-700 rounded-lg border border-slate-700">
        {shared.data.tracks.map((track, index) => {
          const meta = trackSpotifyMeta(track)
          const camelot = typeof meta.camelot === 'string' ? meta.camelot : track.effective_key
          return (
            <li key={track.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <div className="min-w-0 flex-1">
                <span className="text-slate-500 mr-2">{index + 1}.</span>
                <span className="font-medium text-white">{track.title}</span>
                <span className="ml-2 text-slate-400">{track.artist ?? ''}</span>
                <div className="mt-1 flex gap-3 text-xs text-slate-500">
                  <span>{track.effective_bpm?.toFixed(0) ?? '—'} BPM</span>
                  <span>{camelot ?? '—'}</span>
                  <span>{formatDuration(track.duration_seconds)}</span>
                </div>
              </div>
              <AudioPreview track={track} />
            </li>
          )
        })}
      </ol>
    </div>
  )
}
