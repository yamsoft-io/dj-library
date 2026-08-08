import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'

export default function PublicSetLandingPage() {
  const { slug, token } = useParams<{ slug: string; token: string }>()
  const profile = useQuery({
    queryKey: ['public-profile', slug],
    queryFn: () => api.getPublicProfile(slug!),
    enabled: !!slug,
  })
  const shared = useQuery({
    queryKey: ['shared', token],
    queryFn: () => api.getSharedPlaylist(token!),
    enabled: !!token,
  })

  useEffect(() => {
    if (!shared.data) return
    document.title = `${shared.data.name} — ${slug}`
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
    setMeta('og:url', window.location.href)
  }, [shared.data, slug])

  if (profile.isLoading || shared.isLoading) return <p className="p-6 text-slate-400">Loading…</p>
  if (profile.error || shared.error) {
    return <p className="p-6 text-red-400">Set not found</p>
  }

  const dj = profile.data
  const set = shared.data

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <header>
        <Link to={`/dj/${slug}`} className="text-sm text-blue-400 hover:underline">
          {dj?.display_name || dj?.slug}
        </Link>
        <h1 className="mt-2 text-3xl font-bold text-white">{set?.name}</h1>
        {set?.description && <p className="mt-2 text-slate-400">{set.description}</p>}
      </header>
      <ul className="space-y-2 text-sm text-slate-300">
        {set?.tracks.map((t, i) => (
          <li key={t.id} className="rounded border border-slate-700 px-3 py-2">
            <span className="text-slate-500">{i + 1}.</span> {t.title}
            {t.artist && <span className="text-slate-500"> — {t.artist}</span>}
          </li>
        ))}
      </ul>
      {token && (
        <p className="text-xs text-slate-500">
          Embed: <code className="text-slate-400">&lt;iframe src="/embed/set/{token}" /&gt;</code>
        </p>
      )}
    </div>
  )
}
