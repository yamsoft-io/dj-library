import { canEdit, getUserRole, isAdmin } from '../api/auth'

export function useWorkspaceRole() {
  const role = getUserRole()
  return {
    role,
    canEdit: canEdit(),
    isAdmin: isAdmin(),
    isViewer: role === 'viewer',
  }
}
