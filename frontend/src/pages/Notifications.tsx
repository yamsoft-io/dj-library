import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function NotificationsPage() {
  const queryClient = useQueryClient()
  const notifications = useQuery({
    queryKey: ['notifications'],
    queryFn: () => api.listNotifications(50),
  })

  const sync = useMutation({
    mutationFn: () => api.syncSpotifySources(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const markRead = useMutation({
    mutationFn: (id: number) => api.markNotificationRead(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold text-white">Notifications</h2>
          <p className="text-slate-400">Import syncs and library updates</p>
        </div>
        <button
          type="button"
          onClick={() => sync.mutate()}
          disabled={sync.isPending}
          className="rounded-md border border-green-700 px-3 py-2 text-sm text-green-300 hover:bg-green-950/50"
        >
          {sync.isPending ? 'Syncing…' : 'Sync Spotify playlists'}
        </button>
      </div>

      <ul className="divide-y divide-slate-800 rounded-lg border border-slate-700">
        {(notifications.data ?? []).map((n) => (
          <li
            key={n.id}
            className={`px-4 py-3 ${n.read ? 'opacity-60' : ''}`}
          >
            <div className="flex justify-between gap-2">
              <div>
                <p className="font-medium text-white">{n.title}</p>
                {n.body && <p className="text-sm text-slate-400">{n.body}</p>}
                <p className="text-xs text-slate-600">{n.created_at.slice(0, 16)}</p>
              </div>
              {!n.read && n.id != null && (
                <button
                  type="button"
                  onClick={() => markRead.mutate(n.id!)}
                  className="text-xs text-blue-400"
                >
                  Mark read
                </button>
              )}
            </div>
          </li>
        ))}
        {notifications.data?.length === 0 && (
          <li className="px-4 py-8 text-center text-sm text-slate-500">No notifications yet</li>
        )}
      </ul>

      <p className="text-xs text-slate-500">
        Enable auto-sync on Spotify sources in{' '}
        <Link to="/sources" className="text-blue-400">Sources</Link>.
      </p>
    </div>
  )
}
