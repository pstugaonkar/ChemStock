import { type FormEvent, useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/lib/auth'
import {
  assignRole,
  createUser,
  listAudit,
  listProjects,
  listRoles,
  listUsers,
  removeRole,
  updateRolePermissions,
  updateUser,
  type AuditEntry,
  type ProjectOption,
  type RoleAccess,
  type RolesPayload,
  type UserAccount,
} from '@/lib/directory'
import { ROLE_LABELS } from '@/lib/navigation'

const fieldClass =
  'flex h-10 w-full rounded-md border border-line bg-white px-3 text-sm text-ink outline-none focus-visible:border-teal'

export function PeoplePage() {
  const { user, refreshProfile } = useAuth()
  const canAdmins = user?.permissions.includes('users.manage_admins') ?? false
  const canStaff = user?.permissions.includes('users.manage_project_staff') ?? false
  const canAudit = user?.permissions.includes('audit.read') ?? false
  const [people, setPeople] = useState<UserAccount[]>([])
  const [projects, setProjects] = useState<ProjectOption[]>([])
  const [access, setAccess] = useState<RolesPayload | null>(null)
  const [drafts, setDrafts] = useState<Record<string, string[]>>({})
  const [audit, setAudit] = useState<AuditEntry[]>([])
  const [error, setError] = useState<string | null>(null)
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [roleCode, setRoleCode] = useState(canAdmins ? 'LAB_ADMIN' : 'PROJECT_LEAD')
  const [laboratoryId, setLaboratoryId] = useState(user?.laboratories[0]?.id ?? '')
  const [projectId, setProjectId] = useState('')
  const [extraProject, setExtraProject] = useState<Record<string, string>>({})
  const [pendingDisable, setPendingDisable] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  async function reload() {
    if (!user || (!canAdmins && !canStaff)) return
    const [accounts, rolePayload, projectRows, auditRows] = await Promise.all([
      listUsers(),
      canAdmins ? listRoles() : Promise.resolve(null),
      canStaff ? listProjects() : Promise.resolve([]),
      canAudit ? listAudit() : Promise.resolve([]),
    ])
    setPeople(accounts)
    setProjects(projectRows)
    setAudit(auditRows)
    if (rolePayload) {
      setAccess(rolePayload)
      setDrafts(Object.fromEntries(rolePayload.roles.map((role) => [role.code, role.permissions])))
    }
  }

  useEffect(() => {
    let active = true
    reload()
      .catch((caught: unknown) => {
        if (active) setError(caught instanceof Error ? caught.message : 'Could not load people.')
      })
    return () => {
      active = false
    }
    // Reload when the signed-in account changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id])

  useEffect(() => {
    if (!projectId && projects[0]) setProjectId(projects[0].id)
  }, [projectId, projects])

  if (!user) return null
  if (!canAdmins && !canStaff) {
    return (
      <Card className="mx-auto max-w-2xl">
        <CardHeader>
          <CardTitle>People</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-slate-600">Your role cannot manage accounts.</p>
        </CardContent>
      </Card>
    )
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSaving(true)
    try {
      await createUser({
        email,
        full_name: fullName,
        password,
        role_code: roleCode,
        laboratory_id: roleCode === 'LAB_ADMIN' ? laboratoryId : undefined,
        project_id: roleCode === 'LAB_ADMIN' ? undefined : projectId,
      })
      setFullName('')
      setEmail('')
      setPassword('')
      await reload()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not create the account.')
    } finally {
      setSaving(false)
    }
  }

  async function changeStatus(account: UserAccount) {
    setError(null)
    const next = account.status === 'ACTIVE' ? 'DISABLED' : 'ACTIVE'
    if (next === 'DISABLED' && pendingDisable !== account.id) {
      setPendingDisable(account.id)
      return
    }
    try {
      await updateUser(account.id, { status: next })
      setPendingDisable(null)
      await reload()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not update the account.')
    }
  }

  async function addProject(account: UserAccount) {
    const selected = extraProject[account.id] ?? projects.find((project) => !account.assignments.some((item) => item.scope_id === project.id))?.id
    if (!selected) return
    setError(null)
    try {
      await assignRole(account.id, { role_code: 'PROJECT_LEAD', project_id: selected })
      await reload()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not assign the project.')
    }
  }

  async function dropAssignment(account: UserAccount, assignmentId: string) {
    setError(null)
    try {
      await removeRole(account.id, assignmentId)
      await reload()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not remove the role.')
    }
  }

  function togglePermission(role: string, code: string) {
    if (role === 'LAB_HEAD' && code === 'users.manage_admins') return
    setDrafts((current) => {
      const existing = current[role] ?? []
      const next = existing.includes(code) ? existing.filter((item) => item !== code) : [...existing, code]
      return { ...current, [role]: next }
    })
  }

  async function saveAccess(role: RoleAccess) {
    setError(null)
    const permissions = drafts[role.code] ?? []
    try {
      await updateRolePermissions(role.code, permissions)
      await refreshProfile()
      await reload()
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not save access.')
    }
  }

  const roleOptions = [
    ...(canAdmins ? [['LAB_ADMIN', 'Laboratory Admin']] : []),
    ...(canStaff
      ? [
          ['PROJECT_LEAD', 'Project Lead'],
          ['PROJECT_COORDINATOR', 'Project Coordinator'],
        ]
      : []),
  ]

  return (
    <div className="mx-auto grid max-w-5xl gap-6">
      <div>
        <h1 className="text-2xl font-medium">People</h1>
        <p className="mt-1 text-sm text-slate-600">
          {canAdmins
            ? 'Manage laboratory admins, and the access each administrative role has.'
            : 'Manage project leads and coordinators in your laboratory.'}
        </p>
      </div>
      {error && (
        <p className="text-sm text-red-700" role="alert">
          {error}
        </p>
      )}
      <Card>
        <CardHeader>
          <CardTitle>New account</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="grid gap-4 md:grid-cols-2" onSubmit={onCreate}>
            <div className="grid gap-2">
              <Label htmlFor="full-name">Full name</Label>
              <Input id="full-name" required value={fullName} onChange={(event) => setFullName(event.target.value)} />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="account-email">Email</Label>
              <Input
                id="account-email"
                type="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="temporary-password">Temporary password</Label>
              <Input
                id="temporary-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="role">Role</Label>
              <select id="role" className={fieldClass} value={roleCode} onChange={(event) => setRoleCode(event.target.value)}>
                {roleOptions.map(([code, label]) => (
                  <option key={code} value={code}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
            {roleCode === 'LAB_ADMIN' ? (
              <div className="grid gap-2 md:col-span-2">
                <Label htmlFor="laboratory">Laboratory</Label>
                <select
                  id="laboratory"
                  className={fieldClass}
                  value={laboratoryId}
                  onChange={(event) => setLaboratoryId(event.target.value)}
                  required
                >
                  {user.laboratories.map((lab) => (
                    <option key={lab.id} value={lab.id}>
                      {lab.name}
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div className="grid gap-2 md:col-span-2">
                <Label htmlFor="project">Project</Label>
                <select
                  id="project"
                  className={fieldClass}
                  value={projectId}
                  onChange={(event) => setProjectId(event.target.value)}
                  required
                >
                  {projects.map((project) => (
                    <option key={project.id} value={project.id}>
                      {project.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div>
              <Button type="submit" disabled={saving}>
                {saving ? 'Creating…' : 'Create account'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
      <div className="overflow-x-auto rounded-lg border border-line bg-white">
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead className="border-b border-line text-slate-500">
            <tr>
              <th className="px-4 py-3 font-medium">Name</th>
              <th className="px-4 py-3 font-medium">Access</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {people.length === 0 ? (
              <tr>
                <td className="px-4 py-4 text-slate-600" colSpan={4}>
                  No accounts you can manage yet.
                </td>
              </tr>
            ) : (
              people.map((account) => {
                const isLead = account.assignments.some((item) => item.role_code === 'PROJECT_LEAD')
                const taken = new Set(account.assignments.map((item) => item.scope_id))
                const remaining = projects.filter((project) => !taken.has(project.id))
                return (
                  <tr key={account.id} className="border-b border-line align-top last:border-0">
                    <td className="px-4 py-3">
                      <p>{account.full_name}</p>
                      <p className="text-slate-500">{account.email}</p>
                    </td>
                    <td className="px-4 py-3">
                      <ul className="grid gap-2">
                        {account.assignments.map((assignment) => (
                          <li key={assignment.id} className="flex flex-wrap items-center gap-2">
                            <span>
                              {ROLE_LABELS[assignment.role_code] ?? assignment.role_code}
                              {assignment.scope_label ? ` · ${assignment.scope_label}` : ''}
                            </span>
                            {assignment.scope_type === 'PROJECT' && (
                              <button
                                type="button"
                                className="text-xs text-teal-2 underline"
                                onClick={() => void dropAssignment(account, assignment.id)}
                              >
                                Remove
                              </button>
                            )}
                          </li>
                        ))}
                      </ul>
                      {isLead && remaining.length > 0 && (
                        <div className="mt-3 flex gap-2">
                          <select
                            aria-label={`Another project for ${account.full_name}`}
                            className={fieldClass}
                            value={extraProject[account.id] ?? remaining[0].id}
                            onChange={(event) =>
                              setExtraProject((current) => ({ ...current, [account.id]: event.target.value }))
                            }
                          >
                            {remaining.map((project) => (
                              <option key={project.id} value={project.id}>
                                {project.name}
                              </option>
                            ))}
                          </select>
                          <Button type="button" variant="outline" onClick={() => void addProject(account)}>
                            Add
                          </Button>
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">{account.status === 'ACTIVE' ? 'Active' : 'Disabled'}</td>
                    <td className="px-4 py-3">
                      <Button type="button" variant="outline" onClick={() => void changeStatus(account)}>
                        {account.status === 'ACTIVE'
                          ? pendingDisable === account.id
                            ? 'Confirm disable'
                            : 'Disable'
                          : 'Enable'}
                      </Button>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
      {canAdmins && access && (
        <section className="grid gap-4">
          <h2 className="text-lg font-medium">Administrative access</h2>
          <p className="text-sm text-slate-600">
            Laboratory Head and Laboratory Admin can be changed separately. Project roles stay fixed.
          </p>
          {access.roles
            .filter((role) => role.configurable)
            .map((role) => (
              <Card key={role.code}>
                <CardHeader>
                  <CardTitle>{role.name}</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-4 md:grid-cols-2">
                    {modules(access.catalog).map(([module, permissions]) => (
                      <fieldset key={module} className="grid gap-2">
                        <legend className="text-sm font-medium capitalize">{module}</legend>
                        {permissions.map((permission) => {
                          const locked = role.code === 'LAB_HEAD' && permission.code === 'users.manage_admins'
                          const checked = (drafts[role.code] ?? []).includes(permission.code) || locked
                          return (
                            <label key={permission.code} className="flex items-start gap-2 text-sm">
                              <input
                                type="checkbox"
                                className="mt-1"
                                checked={checked}
                                disabled={locked}
                                onChange={() => togglePermission(role.code, permission.code)}
                              />
                              <span>
                                {permission.description}
                                {locked && <span className="block text-xs text-slate-500">Required for the head</span>}
                              </span>
                            </label>
                          )
                        })}
                      </fieldset>
                    ))}
                  </div>
                  <Button className="mt-4" type="button" onClick={() => void saveAccess(role)}>
                    Save {role.name}
                  </Button>
                </CardContent>
              </Card>
            ))}
        </section>
      )}
      {canAudit && (
        <Card>
          <CardHeader>
            <CardTitle>Recent account changes</CardTitle>
          </CardHeader>
          <CardContent>
            {audit.length === 0 ? (
              <p className="text-sm text-slate-600">No account changes yet.</p>
            ) : (
              <ul className="grid gap-2 text-sm">
                {audit.map((entry) => (
                  <li key={entry.id}>
                    {entry.action.replaceAll('.', ' ')} · {new Date(entry.created_at).toLocaleString()}
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  )
}

function modules(catalog: RolesPayload['catalog']) {
  const grouped = new Map<string, RolesPayload['catalog']>()
  for (const permission of catalog) {
    const rows = grouped.get(permission.module) ?? []
    rows.push(permission)
    grouped.set(permission.module, rows)
  }
  return [...grouped.entries()]
}
