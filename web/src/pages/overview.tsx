import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuth } from '@/lib/auth'
import { primaryRole, ROLE_LABELS } from '@/lib/navigation'

export function OverviewPage() {
  const { user } = useAuth()
  if (!user) return null
  const role = primaryRole(user.role_codes)

  return (
    <div className="mx-auto grid max-w-5xl gap-6">
      <div>
        <h1 className="text-2xl font-medium">Overview</h1>
        <p className="mt-1 text-sm text-slate-600">
          {ROLE_LABELS[role]} · {user.email}
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Organization</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm">{user.organization?.name ?? 'No organization assigned'}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Laboratories</CardTitle>
          </CardHeader>
          <CardContent>
            {user.laboratories.length === 0 ? (
              <p className="text-sm text-slate-600">No direct laboratory role. Project access is listed below.</p>
            ) : (
              <ul className="grid gap-2 text-sm">
                {user.laboratories.map((lab) => (
                  <li key={lab.id}>
                    {lab.name} <span className="text-slate-500">({lab.code})</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Projects</CardTitle>
        </CardHeader>
        <CardContent>
          {user.projects.length === 0 ? (
            <p className="text-sm text-slate-600">
              No project assignment on this account. Laboratory supervision does not require one.
            </p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {user.projects.map((project) => (
                <li key={project.id} className="flex items-center justify-between gap-4 py-3">
                  <span>
                    {project.name} <span className="text-slate-500">{project.code}</span>
                  </span>
                  <span className="text-slate-600">{ROLE_LABELS[project.member_role] ?? project.member_role}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
