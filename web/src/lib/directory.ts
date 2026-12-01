import { api } from '@/lib/api'

export type Assignment = {
  id: string
  role_code: string
  scope_type: string
  scope_id: string
  scope_label: string
}

export type UserAccount = {
  id: string
  email: string
  full_name: string
  status: string
  assignments: Assignment[]
}

export type PermissionInfo = {
  code: string
  description: string
  module: string
}

export type RoleAccess = {
  code: string
  name: string
  configurable: boolean
  permissions: string[]
}

export type RolesPayload = {
  catalog: PermissionInfo[]
  roles: RoleAccess[]
}

export type ProjectOption = {
  id: string
  name: string
  code: string
  status: string
  laboratory_id: string
}

export type AuditEntry = {
  id: string
  action: string
  entity_type: string
  entity_id: string
  actor_id: string | null
  created_at: string
  after: Record<string, unknown> | null
}

export function listUsers() {
  return api<UserAccount[]>('/api/v1/users')
}

export function createUser(body: {
  email: string
  full_name: string
  password: string
  role_code: string
  laboratory_id?: string
  project_id?: string
}) {
  return api<UserAccount>('/api/v1/users', { method: 'POST', body: JSON.stringify(body) })
}

export function updateUser(id: string, body: { status?: string; full_name?: string; password?: string }) {
  return api<UserAccount>(`/api/v1/users/${id}`, { method: 'PATCH', body: JSON.stringify(body) })
}

export function assignRole(id: string, body: { role_code: string; project_id?: string; laboratory_id?: string }) {
  return api<UserAccount>(`/api/v1/users/${id}/roles`, { method: 'POST', body: JSON.stringify(body) })
}

export function removeRole(userId: string, assignmentId: string) {
  return api<UserAccount>(`/api/v1/users/${userId}/roles/${assignmentId}`, { method: 'DELETE' })
}

export function listProjects() {
  return api<ProjectOption[]>('/api/v1/projects')
}

export function listRoles() {
  return api<RolesPayload>('/api/v1/roles')
}

export function updateRolePermissions(roleCode: string, permissions: string[]) {
  return api<RoleAccess>(`/api/v1/roles/${roleCode}/permissions`, {
    method: 'PUT',
    body: JSON.stringify({ permissions }),
  })
}

export function listAudit() {
  return api<AuditEntry[]>('/api/v1/audit-logs')
}
