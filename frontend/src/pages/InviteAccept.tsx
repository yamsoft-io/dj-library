import { useMutation } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'
import { setAuthSession, getUserEmail } from '../api/auth'
import { api } from '../api/client'

export default function InviteAcceptPage() {
  const { token } = useParams<{ token: string }>()
  const navigate = useNavigate()

  const accept = useMutation({
    mutationFn: () => api.acceptWorkspaceInvite(token!),
    onSuccess: (data) => {
      setAuthSession({
        access_token: data.access_token,
        email: getUserEmail() || '',
        role: data.role,
        workspace_id: data.workspace_id,
        workspace_name: data.workspace_name,
      })
      navigate('/team')
    },
  })

  if (!token) return <p className="p-6 text-red-400">Invalid invite link</p>

  return (
    <div className="mx-auto max-w-md space-y-4 p-6">
      <h2 className="text-xl font-semibold text-white">Workspace invite</h2>
      <p className="text-sm text-slate-400">
        Accept this invite to join a shared workspace. You must be signed in with the invited email.
      </p>
      <button
        type="button"
        onClick={() => accept.mutate()}
        disabled={accept.isPending}
        className="rounded-md bg-blue-600 px-4 py-2 text-sm hover:bg-blue-500 disabled:opacity-50"
      >
        Accept invite
      </button>
      {accept.error && <p className="text-sm text-red-400">{(accept.error as Error).message}</p>}
    </div>
  )
}
