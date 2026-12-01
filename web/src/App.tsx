import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from '@/components/shell'
import { useAuth } from '@/lib/auth'
import { LaterPhasePage } from '@/pages/later'
import { LoginPage } from '@/pages/login'
import { OverviewPage } from '@/pages/overview'
import { PeoplePage } from '@/pages/people'

function RequireAuth() {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center text-sm text-slate-600">
        Checking session…
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return <AppShell />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireAuth />}>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/inventory" element={<LaterPhasePage />} />
        <Route path="/projects" element={<LaterPhasePage />} />
        <Route path="/requisitions" element={<LaterPhasePage />} />
        <Route path="/reports" element={<LaterPhasePage />} />
        <Route path="/people" element={<PeoplePage />} />
        <Route path="/catalogue" element={<LaterPhasePage />} />
        <Route path="/allocations" element={<LaterPhasePage />} />
        <Route path="/distribution" element={<LaterPhasePage />} />
        <Route path="/my-chemicals" element={<LaterPhasePage />} />
        <Route path="/usage" element={<LaterPhasePage />} />
        <Route path="/sds" element={<LaterPhasePage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
