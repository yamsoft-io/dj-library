import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../api/client'
import { isAdmin } from '../api/auth'

export default function TeamPage() {
  const queryClient = useQueryClient()
  const members = useQuery({ queryKey: ['workspace-members'], queryFn: api.listWorkspaceMembers })
  const invites = useQuery({ queryKey: ['workspace-invites'], queryFn: api.listWorkspaceInvites })
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('editor')
  const admin = isAdmin()

  const invite = useMutation({
    mutationFn: () => api.inviteWorkspaceMember(email, role),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['workspace-invites'] })
      setEmail('')
      if (data.invite_token) {
        const link = `${window.location.origin}/invite/${data.invite_token}`
        navigator.clipboard?.writeText(link)
      }
    },
  })

  const removeMember = useMutation({
    mutationFn: (userId: number) => api.removeWorkspaceMember(userId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['workspace-members'] }),
  })

  const changeRole = useMutation({
    mutationFn: ({ userId, newRole }: { userId: number; newRole: string }) =>
      api.changeWorkspaceMemberRole(userId, newRole),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['workspace-members'] }),
  })

  const revokeInvite = useMutation({
    mutationFn: (inviteId: number) => api.revokeWorkspaceInvite(inviteId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['workspace-invites'] }),
  })

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Team workspace</h2>
        <p className="text-slate-400">Invite collaborators to share your library and sets</p>
      </div>

      <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-6">
        <h3 className="font-medium text-white">Members</h3>
        <ul className="mt-3 space-y-2 text-sm">
          {(members.data ?? []).map((m) => (
            <li key={m.user_id} className="flex flex-wrap items-center justify-between gap-2 text-slate-300">
              <span>{m.email}</span>
              <div className="flex items-center gap-2">
                {admin ? (
                  <select
                    value={m.role}
                    onChange={(e) =>
                      changeRole.mutate({ userId: m.user_id, newRole: e.target.value })
                    }
                    className="rounded border border-slate-600 bg-slate-900 px-2 py-1 text-xs"
                  >
                    <option value="admin">admin</option>
                    <option value="editor">editor</option>
                    <option value="viewer">viewer</option>
                  </select>
                ) : (
                  <span className="text-slate-500">{m.role}</span>
                )}
                {admin && (
                  <button
                    type="button"
                    onClick={() => removeMember.mutate(m.user_id)}
                    className="text-xs text-red-400 hover:text-red-300"
                  >
                    Remove
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </div>

      {admin && (
        <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-6 space-y-3">
          <h3 className="font-medium text-white">Invite member</h3>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="collaborator@email.com"
            className="w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
          />
          <select
            value={role}
            onChange={(e) => setRole(e.target.value)}
            className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-white"
          >
            <option value="editor">Editor</option>
            <option value="admin">Admin</option>
            <option value="viewer">Viewer</option>
          </select>
          <button
            type="button"
            onClick={() => invite.mutate()}
            disabled={!email || invite.isPending}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
          >
            Send invite
          </button>
          <p className="text-xs text-slate-500">
            Invite link is copied to clipboard when created. Share /invite/&lt;token&gt; with your
            teammate.
          </p>
          {(invites.data ?? []).length > 0 && (
            <div className="mt-4">
              <p className="text-xs text-slate-500">Pending invites</p>
              <ul className="mt-2 space-y-1 text-sm text-slate-400">
                {invites.data?.map((i) => (
                  <li key={i.id ?? i.email} className="flex justify-between gap-2">
                    <span>
                      {i.email} · {i.role} · expires {i.expires_at?.slice(0, 10)}
                    </span>
                    <button
                      type="button"
                      onClick={() => i.id != null && revokeInvite.mutate(i.id)}
                      className="text-xs text-red-400"
                    >
                      Revoke
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
