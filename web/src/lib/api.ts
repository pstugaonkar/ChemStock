export type Me = {
  id: string
  email: string
  full_name: string
  status: string
  organization: { id: string; name: string; slug: string } | null
  laboratories: { id: string; name: string; code: string; role_code: string }[]
  projects: {
    id: string
    name: string
    code: string
    status: string
    member_role: string
    laboratory_id: string
  }[]
  role_codes: string[]
  permissions: string[]
}

export type ApiError = {
  error: {
    code: string
    message: string
    request_id?: string | null
  }
}

let accessToken: string | null = null
let refreshInFlight: Promise<boolean> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as ApiError
    return body.error?.message || 'Something went wrong.'
  } catch {
    return 'Something went wrong.'
  }
}

async function refreshSession(): Promise<boolean> {
  const response = await fetch('/api/v1/auth/refresh', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  })
  if (!response.ok) {
    accessToken = null
    return false
  }
  const body = (await response.json()) as { access_token: string }
  accessToken = body.access_token
  return true
}

export async function api<T>(path: string, init: RequestInit = {}, allowRefresh = true): Promise<T> {
  const headers = new Headers(init.headers)
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const response = await fetch(path, { ...init, headers, credentials: 'include' })
  if (response.status === 401 && allowRefresh && !path.endsWith('/auth/login')) {
    refreshInFlight ??= refreshSession().finally(() => {
      refreshInFlight = null
    })
    const refreshed = await refreshInFlight
    if (refreshed) return api<T>(path, init, false)
  }
  if (!response.ok) {
    throw new Error(await readError(response))
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export async function login(email: string, password: string): Promise<void> {
  const response = await fetch('/api/v1/auth/login', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  if (!response.ok) throw new Error(await readError(response))
  const body = (await response.json()) as { access_token: string }
  accessToken = body.access_token
}

export async function logout(): Promise<void> {
  await fetch('/api/v1/auth/logout', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  })
  accessToken = null
}

export function loadProfile(): Promise<Me> {
  return api<Me>('/api/v1/auth/me')
}
