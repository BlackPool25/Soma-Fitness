export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

type ApiOpts = Omit<RequestInit, 'body'> & { json?: unknown; body?: BodyInit | null }

export async function api<T = unknown>(path: string, opts: ApiOpts = {}): Promise<T> {
  const { json, headers, ...rest } = opts
  const hdrs: Record<string, string> = {}
  if (headers) {
    new Headers(headers).forEach((v, k) => { hdrs[k] = v })
  }
  let body: BodyInit | null | undefined = rest.body
  if (json !== undefined) {
    hdrs['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  }
  let res: Response
  try {
    res = await fetch(path, { credentials: 'include', ...rest, headers: hdrs, body })
  } catch {
    throw new ApiError('Network error — is OSMIUM running?', 0)
  }
  if (res.status === 204) return undefined as T
  const ct = res.headers.get('content-type') || ''
  let data: unknown
  if (ct.includes('application/json')) data = await res.json()
  else data = await res.text()
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith('/api/auth/login') && !path.startsWith('/api/auth/register')) {
      window.dispatchEvent(new Event('osmium:unauthorized'))
    }
    let msg = 'Something went wrong'
    if (typeof data === 'string' && data.trim()) msg = data
    else if (data && typeof data === 'object' && 'detail' in data) {
      const d = (data as { detail: unknown }).detail
      msg = typeof d === 'string' ? d : JSON.stringify(d)
    }
    throw new ApiError(msg, res.status)
  }
  return data as T
}

export const get = <T = unknown>(path: string) => api<T>(path)
export const post = <T = unknown>(path: string, json?: unknown) => api<T>(path, { method: 'POST', json })
export const put = <T = unknown>(path: string, json?: unknown) => api<T>(path, { method: 'PUT', json })
export const del = <T = unknown>(path: string) => api<T>(path, { method: 'DELETE' })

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
