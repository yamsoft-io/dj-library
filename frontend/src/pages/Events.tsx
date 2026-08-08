import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { useState } from 'react'
import { api } from '../api/client'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'

export default function EventsPage() {
  const { canEdit } = useWorkspaceRole()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [venue, setVenue] = useState('')

  const events = useQuery({
    queryKey: ['events'],
    queryFn: api.listEvents,
  })

  const templates = useQuery({
    queryKey: ['set-templates'],
    queryFn: api.listSetTemplates,
  })

  const createEvent = useMutation({
    mutationFn: () => api.createEvent({ name, venue }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
      setName('')
      setVenue('')
    },
  })

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Gigs</h2>
        <p className="text-slate-400">Plan gigs, link sets, and track performances</p>
      </div>

      {canEdit && (
        <form
          className="flex flex-wrap gap-3 rounded-lg border border-slate-700 bg-slate-900/50 p-4"
          onSubmit={(e) => {
            e.preventDefault()
            createEvent.mutate()
          }}
        >
          <input
            required
            placeholder="Event name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
          />
          <input
            placeholder="Venue"
            value={venue}
            onChange={(e) => setVenue(e.target.value)}
            className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
          />
          <button
            type="submit"
            disabled={createEvent.isPending}
            className="rounded bg-blue-600 px-4 py-2 text-sm hover:bg-blue-500 disabled:opacity-50"
          >
            Create event
          </button>
        </form>
      )}

      <section>
        <h3 className="font-medium text-white">Upcoming / past</h3>
        <ul className="mt-2 space-y-2 text-sm">
          {(events.data ?? []).map((ev: { id: number; name: string; venue?: string; playlist_id?: number }) => (
            <li key={ev.id} className="rounded border border-slate-700 px-3 py-2 text-slate-300">
              {ev.name}
              {ev.venue ? ` · ${ev.venue}` : ''}
              {ev.playlist_id && (
                <>
                  {' · '}
                  <Link to={`/sets/${ev.playlist_id}`} className="text-blue-400 hover:underline">
                    View set
                  </Link>
                </>
              )}
            </li>
          ))}
          {!events.data?.length && <li className="text-slate-500">No events yet.</li>}
        </ul>
      </section>

      <section>
        <h3 className="font-medium text-white">Set templates</h3>
        <ul className="mt-2 space-y-2 text-sm text-slate-300">
          {(templates.data ?? []).map((t: { id: number; name: string; duration_minutes?: number }) => (
            <li key={t.id}>
              {t.name}
              {t.duration_minutes ? ` (${t.duration_minutes} min)` : ''}
            </li>
          ))}
          {!templates.data?.length && <li className="text-slate-500">No templates yet.</li>}
        </ul>
      </section>
    </div>
  )
}
