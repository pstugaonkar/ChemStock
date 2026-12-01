import { FlaskConical, LogOut, Menu, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/lib/auth'
import { navigationFor, primaryRole, ROLE_LABELS } from '@/lib/navigation'
import { cn } from '@/lib/utils'

export function AppShell() {
  const { user, logout } = useAuth()
  const [open, setOpen] = useState(false)
  if (!user) return null
  const role = primaryRole(user.role_codes)
  const items = navigationFor(user.role_codes)

  return (
    <div className="min-h-screen md:grid md:grid-cols-[240px_1fr]">
      {open && (
        <button
          className="fixed inset-0 z-20 bg-navy/40 md:hidden"
          aria-label="Close menu"
          onClick={() => setOpen(false)}
        />
      )}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-30 flex w-[240px] flex-col bg-navy text-white transition-transform md:static md:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex items-center gap-2 px-5 py-5">
          <FlaskConical className="size-5 text-teal-200" aria-hidden="true" />
          <div>
            <p className="text-sm font-medium tracking-wide">ChemStock</p>
            <p className="text-xs text-white/60">Laboratory inventory</p>
          </div>
        </div>
        <nav className="flex flex-1 flex-col gap-1 px-3" aria-label="Primary">
          {items.map((item) => (
            <NavLink
              key={item.label}
              to={item.to}
              end={item.to === '/'}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                cn(
                  'rounded-md px-3 py-2 text-sm text-white/80',
                  isActive && 'bg-white/10 text-white',
                )
              }
            >
              <span className="flex items-center justify-between gap-2">
                {item.label}
                {item.phase && <span className="text-[11px] text-white/45">{item.phase}</span>}
              </span>
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-white/10 px-4 py-4">
          <p className="text-sm">{user.full_name}</p>
          <p className="text-xs text-white/60">{ROLE_LABELS[role] ?? role}</p>
          <Button
            variant="ghost"
            size="sm"
            className="mt-3 w-full justify-start px-0 text-white hover:bg-transparent hover:text-white"
            type="button"
            onClick={() => void logout()}
          >
            <LogOut className="size-4" aria-hidden="true" />
            Sign out
          </Button>
        </div>
      </aside>
      <div className="min-w-0">
        <header className="flex items-center gap-3 border-b border-line bg-white px-4 py-3 md:px-8">
          <button
            className="rounded-md p-2 md:hidden"
            aria-label={open ? 'Close menu' : 'Open menu'}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
          <p className="text-sm text-slate-600">{user.organization?.name ?? 'ChemStock'}</p>
        </header>
        <main className="px-4 py-6 md:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
