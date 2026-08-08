import { useQuery } from '@tanstack/react-query'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { api } from '../api/client'
import { getAccessToken } from '../api/auth'

export default function AuthGuard() {
  const location = useLocation()
  const config = useQuery({ queryKey: ['app-config'], queryFn: api.appConfig })
  const token = getAccessToken()

  if (config.isLoading) {
    return <p className="p-6 text-slate-400">Loading…</p>
  }

  const requireAuth = config.data?.require_auth ?? false
  if (requireAuth && !token) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  return <Outlet />
}
