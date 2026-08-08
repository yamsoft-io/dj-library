const TOKEN_KEY = 'djlib_access_token'
const EMAIL_KEY = 'djlib_user_email'
const ROLE_KEY = 'djlib_user_role'
const WORKSPACE_ID_KEY = 'djlib_workspace_id'
const WORKSPACE_NAME_KEY = 'djlib_workspace_name'

export function getAccessToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setAccessToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function getUserEmail(): string | null {
  return localStorage.getItem(EMAIL_KEY)
}

export function setUserEmail(email: string) {
  localStorage.setItem(EMAIL_KEY, email)
}

export function getUserRole(): string | null {
  return localStorage.getItem(ROLE_KEY)
}

export function setUserRole(role: string) {
  localStorage.setItem(ROLE_KEY, role)
}

export function getWorkspaceId(): number | null {
  const value = localStorage.getItem(WORKSPACE_ID_KEY)
  return value ? Number(value) : null
}

export function setWorkspaceId(workspaceId: number) {
  localStorage.setItem(WORKSPACE_ID_KEY, String(workspaceId))
}

export function getWorkspaceName(): string | null {
  return localStorage.getItem(WORKSPACE_NAME_KEY)
}

export function setWorkspaceName(name: string) {
  localStorage.setItem(WORKSPACE_NAME_KEY, name)
}

export function setAuthSession(data: {
  access_token: string
  email: string
  role?: string
  workspace_id?: number
  workspace_name?: string
}) {
  setAccessToken(data.access_token)
  setUserEmail(data.email)
  if (data.role) setUserRole(data.role)
  if (data.workspace_id != null) setWorkspaceId(data.workspace_id)
  if (data.workspace_name) setWorkspaceName(data.workspace_name)
}

export function clearAccessToken() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(EMAIL_KEY)
  localStorage.removeItem(ROLE_KEY)
  localStorage.removeItem(WORKSPACE_ID_KEY)
  localStorage.removeItem(WORKSPACE_NAME_KEY)
}

export function canEdit(): boolean {
  const role = getUserRole()
  if (!role) return true
  return role === 'admin' || role === 'editor'
}

export function isAdmin(): boolean {
  return getUserRole() === 'admin'
}
