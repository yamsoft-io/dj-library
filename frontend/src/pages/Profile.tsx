import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { api } from '../api/client'

export default function ProfilePage() {
  const queryClient = useQueryClient()
  const profile = useQuery({ queryKey: ['profile'], queryFn: api.getProfile })
  const playlists = useQuery({ queryKey: ['playlists'], queryFn: api.listPlaylists })

  const [displayName, setDisplayName] = useState('')
  const [slug, setSlug] = useState('')
  const [bio, setBio] = useState('')
  const [genres, setGenres] = useState('')
  const [featured, setFeatured] = useState<number[]>([])

  useEffect(() => {
    if (!profile.data) return
    setBio(profile.data.bio ?? '')
    setDisplayName(profile.data.display_name ?? '')
    setSlug(profile.data.public_slug ?? '')
    setGenres((profile.data.genres ?? []).join(', '))
    setFeatured(profile.data.featured_playlist_ids ?? [])
  }, [profile.data])

  const save = useMutation({
    mutationFn: () =>
      api.updateProfile({
        bio,
        display_name: displayName || null,
        public_slug: slug,
        genres: genres
          .split(',')
          .map((g) => g.trim())
          .filter(Boolean),
        featured_playlist_ids: featured,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['profile'] }),
  })

  if (profile.isLoading) return <p className="text-slate-400">Loading profile…</p>

  const publicUrl =
    slug && typeof window !== 'undefined'
      ? `${window.location.origin}/dj/${slug}`
      : null

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">DJ profile</h2>
        <p className="text-slate-400">Public page for promoters and fans</p>
      </div>

      <div className="space-y-4 rounded-lg border border-slate-700 bg-slate-900/50 p-6">
        <label className="block">
          <span className="text-sm text-slate-400">Display name</span>
          <input
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
            placeholder="DJ name shown on public profile"
          />
        </label>
        <label className="block">
          <span className="text-sm text-slate-400">Public slug</span>
          <input
            value={slug}
            onChange={(e) => setSlug(e.target.value)}
            className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
            placeholder="your-dj-name"
          />
        </label>
        {publicUrl && (
          <p className="text-xs text-emerald-400">
            Public URL: <a href={publicUrl}>{publicUrl}</a>
          </p>
        )}
        <label className="block">
          <span className="text-sm text-slate-400">Bio</span>
          <textarea
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            rows={3}
            className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
          />
        </label>
        <label className="block">
          <span className="text-sm text-slate-400">Genres (comma-separated)</span>
          <input
            value={genres}
            onChange={(e) => setGenres(e.target.value)}
            className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
            placeholder="house, techno, disco"
          />
        </label>
        <div>
          <span className="text-sm text-slate-400">Featured public sets</span>
          <ul className="mt-2 space-y-1">
            {(playlists.data ?? []).map((pl) => (
              <li key={pl.id} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={featured.includes(pl.id)}
                  disabled={!pl.is_public}
                  onChange={(e) => {
                    if (e.target.checked) setFeatured((ids) => [...ids, pl.id])
                    else setFeatured((ids) => ids.filter((id) => id !== pl.id))
                  }}
                />
                <span className={pl.is_public ? 'text-slate-200' : 'text-slate-500'}>
                  {pl.name} {pl.is_public ? '' : '(enable sharing first)'}
                </span>
              </li>
            ))}
          </ul>
        </div>
        <button
          type="button"
          onClick={() => save.mutate()}
          disabled={save.isPending}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500"
        >
          {save.isPending ? 'Saving…' : 'Save profile'}
        </button>
      </div>
    </div>
  )
}
