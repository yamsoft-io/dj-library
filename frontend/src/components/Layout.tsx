import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, Outlet, useNavigate } from 'react-router-dom'
import { useEffect } from 'react'
import { api } from '../api/client'
import {
  clearAccessToken,
  getAccessToken,
  getUserEmail,
  getUserRole,
  getWorkspaceId,
  getWorkspaceName,
  setAuthSession,
  setWorkspaceName,
} from '../api/auth'
import WorkerBanner from './WorkerBanner'

const navItems = [
  { to: '/', label: 'Dashboard' },
  { to: '/tracks', label: 'Library' },
  { to: '/crates', label: 'Crates' },
  { to: '/sets', label: 'Sets' },
  { to: '/gigs', label: 'Gigs' },
  { to: '/analytics', label: 'Analytics' },
  { to: '/sources', label: 'Sources' },
  { to: '/imports', label: 'Imports' },
  { to: '/export', label: 'Export' },
  { to: '/billing', label: 'Billing' },
  { to: '/profile', label: 'Profile' },
  { to: '/team', label: 'Team' },
  { to: '/notifications', label: 'Alerts' },
]

export default function Layout() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const token = getAccessToken()
  const email = getUserEmail()
  const role = getUserRole()
  const workspaceName = getWorkspaceName()

  const billing = useQuery({
    queryKey: ['billing-status'],
    queryFn: api.billingStatus,
    enabled: !!token,
  })

  const workspaces = useQuery({
    queryKey: ['workspaces'],
    queryFn: api.listWorkspaces,
    enabled: !!token,
  })

  useEffect(() => {
    if (!workspaces.data?.length) return
    const current = workspaces.data.find((w) => w.workspace_id === getWorkspaceId())
    if (current?.workspace_name) setWorkspaceName(current.workspace_name)
  }, [workspaces.data])

  const switchWorkspace = useMutation({
    mutationFn: (workspaceId: number) => api.switchWorkspace(workspaceId),
    onSuccess: (data) => {
      setAuthSession({
        access_token: data.access_token,
        email: email || '',
        role: data.role,
        workspace_id: data.workspace_id,
        workspace_name: data.workspace_name,
      })
      queryClient.clear()
      navigate('/')
    },
  })

  function logout() {
    clearAccessToken()
    navigate('/login')
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-700 bg-slate-900/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-white">DJ Library Copilot</h1>
            <p className="text-xs text-slate-400">Plan sets · BPM/key · rekordbox export</p>
          </div>
          <nav className="flex flex-wrap items-center gap-1">
            {navItems.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className="rounded-md px-3 py-1.5 text-sm text-slate-300 transition hover:bg-slate-800 hover:text-white"
              >
                {item.label}
              </Link>
            ))}
            {token ? (
              <div className="ml-2 flex items-center gap-2 border-l border-slate-700 pl-2">
                {billing.data?.subscription_tier === 'free' && (
                  <Link
                    to="/billing"
                    className="rounded-md bg-violet-600 px-2 py-1 text-xs font-medium hover:bg-violet-500"
                  >
                    Upgrade
                  </Link>
                )}
                {(workspaces.data?.length ?? 0) > 1 && (
                  <select
                    value={workspaces.data?.find((w) => w.workspace_name === workspaceName)?.workspace_id ?? ''}
                    onChange={(e) => switchWorkspace.mutate(Number(e.target.value))}
                    className="rounded border border-slate-600 bg-slate-900 px-2 py-1 text-xs text-white"
                  >
                    {workspaces.data?.map((w) => (
                      <option key={w.workspace_id} value={w.workspace_id}>
                        {w.workspace_name}
                      </option>
                    ))}
                  </select>
                )}
                {workspaceName && (workspaces.data?.length ?? 0) <= 1 && (
                  <span className="text-xs text-slate-500">{workspaceName}</span>
                )}
                {role && (
                  <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-slate-400">{role}</span>
                )}
                <span className="text-xs text-slate-500">{email}</span>
                <button
                  type="button"
                  onClick={logout}
                  className="rounded-md px-2 py-1 text-xs text-slate-400 hover:text-white"
                >
                  Sign out
                </button>
              </div>
            ) : (
              <Link to="/login" className="ml-2 rounded-md px-3 py-1.5 text-sm text-blue-400">
                Sign in
              </Link>
            )}
          </nav>
        </div>
      </header>
      <WorkerBanner />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
      <footer className="border-t border-slate-800 py-4 text-center text-xs text-slate-500">
        BPM &amp; key data from{' '}
        <a
          href="https://getsongbpm.com"
          target="_blank"
          rel="noopener noreferrer"
          className="text-slate-400 underline hover:text-slate-300"
        >
          GetSongBPM
        </a>
      </footer>
    </div>
  )
}
