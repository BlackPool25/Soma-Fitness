export class ApiError extends Error {
  status: number
  queued?: boolean
  constructor(message: string, status: number, queued = false) {
    super(message)
    this.status = status
    this.queued = queued
    this.name = 'ApiError'
  }
}

type ApiOpts = Omit<RequestInit, 'body'> & { json?: unknown; body?: BodyInit | null }

/* ---------- offline read cache + mutation outbox (localStorage, single user) ---------- */
const CACHE_PREFIX = 'soma-cache-v1:'
const OUTBOX_KEY = 'soma-outbox-v1'
const AUTH_CACHE_KEY = 'soma-auth-v1'

export interface OutboxItem {
  id: string
  method: string
  path: string
  json: unknown
  ts: number
}

function storageGet<T>(key: string): T | null {
  try {
    const raw = window.localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : null
  } catch { return null }
}
function storageSet(key: string, value: unknown): void {
  try { window.localStorage.setItem(key, JSON.stringify(value)) } catch { /* quota/private mode */ }
}
function emitOutbox(): void {
  const count = readOutbox().length
  window.dispatchEvent(new CustomEvent('soma:outbox', { detail: { count } }))
}
function readOutbox(): OutboxItem[] {
  return storageGet<OutboxItem[]>(OUTBOX_KEY) || []
}
function writeOutbox(items: OutboxItem[]): void {
  storageSet(OUTBOX_KEY, items)
  emitOutbox()
}

export function getOutbox(): OutboxItem[] { return readOutbox() }
export function outboxCount(): number { return readOutbox().length }
export function readAuthCache(): { status: { has_user: boolean; authenticated: boolean; user: { id: number; email: string } | null }; profile: unknown } | null {
  return storageGet(AUTH_CACHE_KEY)
}
export function writeAuthCache(data: { status: { has_user: boolean; authenticated: boolean; user: { id: number; email: string } | null }; profile: unknown }): void {
  storageSet(AUTH_CACHE_KEY, data)
}
export function clearAuthCache(): void {
  try { window.localStorage.removeItem(AUTH_CACHE_KEY) } catch { /* ignore */ }
}
export function clearReadCache(): void {
  try {
    const keys: string[] = []
    for (let i = 0; i < window.localStorage.length; i++) {
      const k = window.localStorage.key(i)
      if (k && k.startsWith(CACHE_PREFIX)) keys.push(k)
    }
    keys.forEach((k) => window.localStorage.removeItem(k))
  } catch { /* ignore */ }
}

export function queueable(path: string, method: string, json?: unknown): boolean {
  void json
  if (method === 'GET') return false
  if (!path.startsWith('/api/')) return false
  // Auth, AI generation and exports/imports need a live server. Everything else
  // (incl. body-less POST/DELETE and session finish) is queueable offline.
  if (path.startsWith('/api/auth/') || path.startsWith('/api/ai/') || path.startsWith('/api/profile/export') || path.startsWith('/api/profile/import')) return false
  return true
}

export function newClientId(): string {
  try {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') return crypto.randomUUID()
  } catch { /* fall through */ }
  return `cid-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

function enqueue(method: string, path: string, json: unknown): void {
  const items = readOutbox()
  let body: unknown = json === undefined ? null : json
  if (method === 'POST' && /\/session\/\d+\/sets$/.test(path) && body && typeof body === 'object' && !Array.isArray(body)) {
    const obj = body as Record<string, unknown>
    if (!obj.client_id) body = { ...obj, client_id: newClientId() }
  }
  items.push({ id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`, method, path, json: body, ts: Date.now() })
  writeOutbox(items)
}

export async function flushOutbox(): Promise<{ synced: number; dropped: number; remaining: number }> {
  const items = readOutbox()
  if (!items.length) return { synced: 0, dropped: 0, remaining: 0 }
  let synced = 0
  let dropped = 0
  let stopped401 = false
  const remaining: OutboxItem[] = []
  for (let i = 0; i < items.length; i++) {
    const it = items[i]
    try {
      const hasBody = it.json !== null && it.json !== undefined
      const res = await fetch(it.path, {
        method: it.method, credentials: 'include',
        headers: hasBody ? { 'Content-Type': 'application/json' } : undefined,
        body: hasBody ? JSON.stringify(it.json) : undefined,
      })
      if (res.ok || res.status === 204) { synced += 1; continue }
      if (res.status === 401) {
        // Session expired: keep the whole remaining queue for after re-login.
        clearReadCache()
        stopped401 = true
        remaining.push(it, ...items.slice(i + 1))
        break
      }
      if (res.status >= 400 && res.status < 500) { dropped += 1; continue }
      remaining.push(it, ...items.slice(i + 1))
      break
    } catch {
      remaining.push(it, ...items.slice(i + 1))
      break
    }
  }
  writeOutbox(remaining) // also dispatches soma:outbox
  const result = { synced, dropped, remaining: remaining.length }
  if (stopped401) window.dispatchEvent(new Event('soma:unauthorized'))
  if (synced > 0) {
    clearReadCache()
    window.dispatchEvent(new CustomEvent('soma:synced', { detail: result }))
  }
  return result
}

/* ---------- core fetch ---------- */
export async function api<T = unknown>(path: string, opts: ApiOpts = {}): Promise<T> {
  const { json, headers, ...rest } = opts
  const method = (rest.method || (json !== undefined ? 'POST' : 'GET')).toUpperCase()
  const hdrs: Record<string, string> = {}
  if (headers) {
    new Headers(headers).forEach((v, k) => { hdrs[k] = v })
  }
  let body: BodyInit | null | undefined = rest.body
  if (json !== undefined) {
    hdrs['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  }
  const cacheKey = `${CACHE_PREFIX}${path}`
  let res: Response
  try {
    res = await fetch(path, { credentials: 'include', ...rest, headers: hdrs, body })
  } catch {
    if (method === 'GET' && path.startsWith('/api/') && !path.startsWith('/api/auth/')) {
      const cached = storageGet<T>(cacheKey)
      if (cached !== null) {
        window.dispatchEvent(new CustomEvent('soma:offline-used'))
        return cached
      }
    }
    if (queueable(path, method, json)) {
      enqueue(method, path, json ?? null)
      return { queued: true } as T
    }
    throw new ApiError(
      method === 'GET' ? 'You are offline and this page has not been cached yet.' : 'You are offline — reconnect to send this change.',
      0, false,
    )
  }
  if (res.status === 204) {
    if (method !== 'GET') window.dispatchEvent(new CustomEvent('soma:mutated'))
    return undefined as T
  }
  const ct = res.headers.get('content-type') || ''
  let data: unknown
  if (ct.includes('application/json')) data = await res.json()
  else data = await res.text()
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith('/api/auth/login') && !path.startsWith('/api/auth/register')) {
      clearReadCache()
      window.dispatchEvent(new Event('soma:unauthorized'))
    }
    let msg = 'Something went wrong'
    if (typeof data === 'string' && data.trim()) msg = data
    else if (data && typeof data === 'object' && 'detail' in data) {
      const d = (data as { detail: unknown }).detail
      msg = typeof d === 'string' ? d : JSON.stringify(d)
    }
    throw new ApiError(msg, res.status)
  }
  if (method === 'GET' && path.startsWith('/api/') && !path.startsWith('/api/auth/') && data && typeof data === 'object') {
    storageSet(cacheKey, data)
  }
  if (method !== 'GET') window.dispatchEvent(new CustomEvent('soma:mutated'))
  return data as T
}

export const get = <T = unknown>(path: string) => api<T>(path)
export const post = <T = unknown>(path: string, json?: unknown) => api<T>(path, { method: 'POST', json })
export const put = <T = unknown>(path: string, json?: unknown) => api<T>(path, { method: 'PUT', json })
export const del = <T = unknown>(path: string, json?: unknown) => api<T>(path, { method: 'DELETE', json })

export function toISO(d: Date): string {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

export function todayISO(): string {
  return toISO(new Date())
}

export function addDays(iso: string, n: number): string {
  const d = new Date(iso + 'T12:00:00')
  d.setDate(d.getDate() + n)
  return toISO(d)
}

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) return e.message
  if (e instanceof Error) return e.message
  return 'Unexpected error'
}
