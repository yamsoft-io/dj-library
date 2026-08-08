import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { api } from '../api/client'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'

export default function Sets() {
  const { canEdit } = useWorkspaceRole()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const playlists = useQuery({ queryKey: ['playlists'], queryFn: api.listPlaylists })
  const crates = useQuery({ queryKey: ['crates'], queryFn: api.listCrates, enabled: canEdit })
  const templates = useQuery({
    queryKey: ['set-templates'],
    queryFn: api.listSetTemplates,
    enabled: canEdit,
  })
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [selectedCrateIds, setSelectedCrateIds] = useState<number[]>([])

  const create = useMutation({
    mutationFn: () => {
      if (selectedCrateIds.length > 1) {
        return api.createSetFromCrates(
          selectedCrateIds,
          name,
          description || undefined,
        )
      }
      return api.createSet(name, description || undefined, selectedCrateIds)
    },
    onSuccess: (playlist) => {
      queryClient.invalidateQueries({ queryKey: ['playlists'] })
      setName('')
      setDescription('')
      setSelectedCrateIds([])
      navigate(`/sets/${playlist.id}`)
    },
  })

  function toggleCrate(crateId: number) {
    setSelectedCrateIds((current) =>
      current.includes(crateId)
        ? current.filter((id) => id !== crateId)
        : [...current, crateId],
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Sets</h2>
        <p className="text-slate-400">Build and share DJ sets from your catalog</p>
      </div>

      {canEdit && (
      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-3 font-medium text-white">New set</h3>
        <p className="mb-3 text-sm text-slate-400">
          Name your set and optionally link one or more crates. Linked crates define the dig pool,
          BPM window, and smart suggestions while you build.
        </p>
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            create.mutate()
          }}
        >
          <div className="flex flex-wrap gap-3">
            <input
              required
              placeholder="Set name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            />
            <input
              placeholder="Description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="min-w-[200px] rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={create.isPending}
              className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
            >
              {create.isPending ? 'Creating…' : 'Create & build set'}
            </button>
          </div>

          {(crates.data?.length ?? 0) > 0 && (
            <div>
              <p className="mb-2 text-xs text-slate-500">Link crates (optional, multi-select)</p>
              <div className="flex flex-wrap gap-2">
                {crates.data?.map((crate) => {
                  const selected = selectedCrateIds.includes(crate.id)
                  return (
                    <button
                      key={crate.id}
                      type="button"
                      onClick={() => toggleCrate(crate.id)}
                      className={`rounded border px-3 py-1.5 text-xs ${
                        selected
                          ? 'border-blue-500 bg-blue-950/50 text-blue-200'
                          : 'border-slate-600 text-slate-300 hover:bg-slate-800'
                      }`}
                    >
                      {crate.name}
                      {crate.bpm_min != null && crate.bpm_max != null
                        ? ` · ${crate.bpm_min}–${crate.bpm_max}`
                        : ''}
                    </button>
                  )
                })}
              </div>
            </div>
          )}
        </form>
        {(templates.data?.length ?? 0) > 0 && (
          <div className="mt-4 border-t border-slate-700 pt-4">
            <p className="text-xs text-slate-500 mb-2">Or start from a template</p>
            <div className="flex flex-wrap gap-2">
              {templates.data?.map((t) => (
                <button
                  key={t.id as number}
                  type="button"
                  onClick={async () => {
                    const result = await api.createSetFromTemplate(t.id as number)
                    navigate(`/sets/${result.playlist_id}`)
                  }}
                  className="rounded border border-slate-600 px-3 py-1.5 text-xs hover:bg-slate-800"
                >
                  {t.name as string} ({t.duration_minutes as number} min)
                </button>
              ))}
            </div>
          </div>
        )}
      </section>
      )}

      <div className="grid gap-3 sm:grid-cols-2">
        {playlists.data?.map((playlist) => (
          <Link
            key={playlist.id}
            to={`/sets/${playlist.id}`}
            className="rounded-lg border border-slate-700 bg-slate-900/50 p-4 hover:border-slate-500"
          >
            <h3 className="font-medium text-white">
              {playlist.name}
              {playlist.version_number > 1 && (
                <span className="ml-1 text-xs text-violet-400">v{playlist.version_number}</span>
              )}
            </h3>
            {playlist.description && (
              <p className="mt-1 text-sm text-slate-400">{playlist.description}</p>
            )}
            <p className="mt-2 text-xs text-slate-500">
              {playlist.tracks.length} tracks
              {(playlist.crate_ids?.length ?? 0) > 0 &&
                ` · ${playlist.crate_ids.length} crate${playlist.crate_ids.length === 1 ? '' : 's'}`}
              {playlist.is_public && playlist.share_token && ' · shared'}
            </p>
          </Link>
        ))}
      </div>
    </div>
  )
}
