import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { api } from '../api/client'

export default function EmbedSetPage() {
  const { token } = useParams<{ token: string }>()
  const shared = useQuery({
    queryKey: ['shared', token],
    queryFn: () => api.getSharedPlaylist(token!),
    enabled: !!token,
  })

  if (shared.isLoading) return <p className="p-4 text-slate-400 text-sm">Loading…</p>
  if (!shared.data) return null

  return (
    <div className="min-h-0 bg-slate-950 p-3 text-sm text-slate-200">
      <p className="font-semibold text-white">{shared.data.name}</p>
      <ol className="mt-2 space-y-1">
        {shared.data.tracks.map((t, i) => (
          <li key={t.id}>
            {i + 1}. {t.title}
            {t.artist && <span className="text-slate-500"> — {t.artist}</span>}
          </li>
        ))}
      </ol>
    </div>
  )
}
