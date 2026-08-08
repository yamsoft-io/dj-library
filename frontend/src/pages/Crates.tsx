import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { api } from '../api/client'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'

const GENRE_PRESETS: Record<string, { label: string; bpm_min: number; bpm_max: number }> = {
  house: { label: 'House', bpm_min: 120, bpm_max: 130 },
  techno: { label: 'Techno', bpm_min: 125, bpm_max: 145 },
  hip_hop: { label: 'Hip-hop', bpm_min: 70, bpm_max: 105 },
  drum_and_bass: { label: 'Drum & Bass', bpm_min: 165, bpm_max: 180 },
  open_format: { label: 'Open format', bpm_min: 0, bpm_max: 0 },
}

const ENERGY_OPTIONS = [
  { value: '', label: 'Any energy' },
  { value: 'low', label: 'Low energy' },
  { value: 'medium', label: 'Medium energy' },
  { value: 'high', label: 'High energy' },
  { value: 'mixed', label: 'Mixed energy' },
]

export default function Crates() {
  const { canEdit } = useWorkspaceRole()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const crates = useQuery({ queryKey: ['crates'], queryFn: api.listCrates })
  const [name, setName] = useState('')
  const [genre, setGenre] = useState('house')
  const [energyFocus, setEnergyFocus] = useState('')

  const create = useMutation({
    mutationFn: () => {
      const preset = GENRE_PRESETS[genre]
      return api.createCrate({
        name,
        genre: genre === 'open_format' ? 'open_format' : genre,
        bpm_min: genre === 'open_format' ? undefined : preset.bpm_min,
        bpm_max: genre === 'open_format' ? undefined : preset.bpm_max,
        energy_focus: energyFocus || undefined,
      })
    },
    onSuccess: (crate) => {
      queryClient.invalidateQueries({ queryKey: ['crates'] })
      setName('')
      navigate(`/crates/${crate.id}`)
    },
  })

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Crates</h2>
        <p className="text-slate-400">
          Dig pools for building sets — genre BPM windows, auto-fill, then build a set
        </p>
      </div>

      {canEdit && (
        <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <h3 className="mb-3 font-medium text-white">New crate</h3>
          <form
            className="flex flex-wrap gap-3"
            onSubmit={(e) => {
              e.preventDefault()
              create.mutate()
            }}
          >
            <input
              required
              placeholder="Crate name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            />
            <select
              value={genre}
              onChange={(e) => setGenre(e.target.value)}
              className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            >
              {Object.entries(GENRE_PRESETS).map(([key, preset]) => (
                <option key={key} value={key}>
                  {preset.label}
                  {key !== 'open_format' ? ` (${preset.bpm_min}–${preset.bpm_max} BPM)` : ''}
                </option>
              ))}
            </select>
            <select
              value={energyFocus}
              onChange={(e) => setEnergyFocus(e.target.value)}
              className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
            >
              {ENERGY_OPTIONS.map((opt) => (
                <option key={opt.value || 'any'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
            <button
              type="submit"
              disabled={create.isPending}
              className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
            >
              {create.isPending ? 'Creating…' : 'Create crate'}
            </button>
          </form>
        </section>
      )}

      {crates.isLoading && <p className="text-slate-400">Loading crates…</p>}
      {crates.error && (
        <p className="text-red-400">{(crates.error as Error).message}</p>
      )}

      <ul className="space-y-2">
        {(crates.data ?? []).map((crate) => (
          <li key={crate.id}>
            <Link
              to={`/crates/${crate.id}`}
              className="block rounded-lg border border-slate-700 bg-slate-900/40 px-4 py-3 hover:border-slate-600"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-medium text-white">{crate.name}</span>
                <span className="text-xs text-slate-500">
                  {crate.tracks.length} track{crate.tracks.length === 1 ? '' : 's'}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                {crate.genre ?? 'any genre'}
                {crate.bpm_min != null && crate.bpm_max != null
                  ? ` · ${crate.bpm_min}–${crate.bpm_max} BPM`
                  : ''}
                {crate.energy_focus ? ` · ${crate.energy_focus} energy` : ''}
              </p>
            </Link>
          </li>
        ))}
      </ul>
      {!crates.isLoading && (crates.data?.length ?? 0) === 0 && (
        <p className="text-sm text-slate-500">No crates yet — create one to start digging.</p>
      )}
    </div>
  )
}
