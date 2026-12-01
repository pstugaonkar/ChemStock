import { useLocation } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { navigationFor } from '@/lib/navigation'
import { useAuth } from '@/lib/auth'

export function LaterPhasePage() {
  const { user } = useAuth()
  const location = useLocation()
  const item = user
    ? navigationFor(user.role_codes).find((entry) => entry.to === location.pathname)
    : undefined

  return (
    <Card className="mx-auto max-w-2xl">
      <CardHeader>
        <CardTitle>{item?.label ?? 'This section'}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-sm leading-6 text-slate-600">
          {item?.phase ?? 'A later phase'} adds this workflow. Your sign-in, role, and assignments on the overview are already coming from the API.
        </p>
      </CardContent>
    </Card>
  )
}
