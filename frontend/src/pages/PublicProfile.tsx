import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'

export default function PublicProfilePage() {
  const { slug } = useParams<{ slug: string }>()
  const profile = useQuery({
    queryKey: ['public-profile', slug],
    queryFn: () => api.getPublicProfile(slug!),
    enabled: !!slug,
  })

  if (profile.isLoading) return <p className="p-6 text-slate-400">Loading…</p>
  if (profile.error) return <p className="p-6 text-red-400">{(profile.error as Error).message}</p>
  if (!profile.data) return null

  const data = profile.data

  return (
    <div className="mx-auto max-w-3xl space-y-8 p-6">
      <header>
        <h1 className="text-3xl font-bold text-white">{data.display_name || data.slug}</h1>
        {data.bio && <p className="mt-2 text-slate-400">{data.bio}</p>}
        {data.genres.length > 0 && (
          <p className="mt-2 text-sm text-slate-500">{data.genres.join(' · ')}</p>
        )}
      </header>

      <section>
        <h2 className="text-lg font-medium text-white">Featured sets</h2>
        <ul className="mt-4 space-y-3">
          {data.featured_sets.map((set) => (
            <li
              key={set.id}
              className="rounded-lg border border-slate-700 bg-slate-900/50 px-4 py-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium text-white">{set.name}</p>
                  {set.description && (
                    <p className="text-sm text-slate-400">{set.description}</p>
                  )}
                  <p className="text-xs text-slate-500">{set.track_count} tracks</p>
                </div>
                {set.share_token && (
                  <div className="flex gap-2">
                    <Link
                      to={`/dj/${slug}/set/${set.share_token}`}
                      className="rounded border border-slate-600 px-3 py-1.5 text-sm hover:bg-slate-800"
                    >
                      View set
                    </Link>
                    <Link
                      to={`/shared/${set.share_token}/gig`}
                      className="rounded bg-violet-600 px-3 py-1.5 text-sm hover:bg-violet-500"
                    >
                      Gig mode
                    </Link>
                  </div>
                )}
              </div>
            </li>
          ))}
        </ul>
      </section>

      {data.featured_sets.some((s) => s.share_token) && (
        <section className="rounded-lg border border-slate-700 p-4 text-sm text-slate-400">
          <p className="font-medium text-white">Embed a set</p>
          <p className="mt-1 text-xs">
            Share link:{' '}
            <code className="text-emerald-300">
              {typeof window !== 'undefined' &&
                data.featured_sets[0]?.share_token &&
                `${window.location.origin}/embed/set/${data.featured_sets[0].share_token}`}
            </code>
          </p>
        </section>
      )}
    </div>
  )
}
