import { type FormEvent, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/lib/auth'

export function LoginPage() {
  const { user, loading, login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (!loading && user) return <Navigate to="/" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await login(email, password)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Sign in failed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="hidden bg-navy px-12 py-16 text-white lg:flex lg:flex-col lg:justify-between">
        <p className="text-sm tracking-[0.18em] text-teal-200">CHEMSTOCK</p>
        <div>
          <h1 className="max-w-md text-4xl font-medium leading-tight">
            Chemical inventory for the laboratory, not a shared spreadsheet.
          </h1>
          <p className="mt-4 max-w-md text-sm leading-6 text-white/70">
            Heads and admins see the laboratory. Project leads see their projects. Coordinators see only the chemicals allotted to them.
          </p>
        </div>
        <p className="text-xs text-white/50">Phase 1 · Sign in and role shell</p>
      </section>
      <section className="flex items-center justify-center px-6 py-16">
        <form className="w-full max-w-sm" onSubmit={onSubmit}>
          <h1 className="text-2xl font-medium">Sign in</h1>
          <p className="mt-2 text-sm text-slate-600">Use the account issued by your laboratory.</p>
          <div className="mt-8 grid gap-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              autoComplete="username"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </div>
          <div className="mt-4 grid gap-2">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </div>
          {error && (
            <p className="mt-4 text-sm text-red-700" role="alert">
              {error}
            </p>
          )}
          <Button className="mt-6 w-full" type="submit" disabled={submitting || loading}>
            {submitting ? 'Signing in…' : 'Sign in'}
          </Button>
          {import.meta.env.DEV && (
            <p className="mt-6 text-xs leading-5 text-slate-500">
              Local seed password is ChangeMe!234. Accounts: head@chemstock.dev, admin@chemstock.dev, lead@chemstock.dev, coordinator@chemstock.dev.
            </p>
          )}
        </form>
      </section>
    </div>
  )
}
