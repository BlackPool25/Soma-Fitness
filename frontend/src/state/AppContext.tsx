import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { get, post, errorMessage } from '../lib/api'
import type { Profile, User } from '../lib/types'
import { CircleNotch, Info, WarningCircle, CheckCircle } from '@phosphor-icons/react'

type ToastTone = 'ok' | 'warn' | 'err' | 'info'
interface ToastItem { id: number; msg: string; tone: ToastTone }

interface ToastCtx {
  toast: (msg: string, tone?: ToastTone) => void
}
const ToastContext = createContext<ToastCtx>({ toast: () => {} })
export function useToast() { return useContext(ToastContext) }

interface AuthCtx {
  loading: boolean
  hasUser: boolean
  user: User | null
  profile: Profile | null
  refresh: () => Promise<void>
  setProfile: (p: Profile) => void
  logout: () => Promise<void>
}
const AuthContext = createContext<AuthCtx>({
  loading: true, hasUser: false, user: null, profile: null,
  refresh: async () => {}, setProfile: () => {}, logout: async () => {},
})
export function useAuth() { return useContext(AuthContext) }

export function AppProviders({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const toast = useCallback((msg: string, tone: ToastTone = 'info') => {
    const id = Date.now() + Math.random()
    setToasts((t) => [...t, { id, msg, tone }])
    window.setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800)
  }, [])

  const [loading, setLoading] = useState(true)
  const [hasUser, setHasUser] = useState(false)
  const [user, setUser] = useState<User | null>(null)
  const [profile, setProfile] = useState<Profile | null>(null)

  const refresh = useCallback(async () => {
    try {
      const st = await get<{ has_user: boolean; authenticated: boolean; user: User | null }>('/api/auth/status')
      setHasUser(st.has_user)
      if (st.authenticated && st.user) {
        setUser(st.user)
        try {
          const p = await get<{ profile: Profile }>('/api/profile')
          setProfile(p.profile)
        } catch {
          setProfile(null)
        }
      } else {
        setUser(null)
        setProfile(null)
      }
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setLoading(false)
    }
  }, [toast])

  useEffect(() => { void refresh() }, [refresh])

  useEffect(() => {
    const onUnauthorized = () => {
      setUser(null)
      setProfile(null)
    }
    window.addEventListener('osmium:unauthorized', onUnauthorized)
    return () => window.removeEventListener('osmium:unauthorized', onUnauthorized)
  }, [])

  const logout = useCallback(async () => {
    try { await post('/api/auth/logout') } catch { /* ignore */ }
    setUser(null)
    setProfile(null)
  }, [])

  const authValue = useMemo<AuthCtx>(() => ({
    loading, hasUser, user, profile, refresh, setProfile, logout,
  }), [loading, hasUser, user, profile, refresh, logout])

  return (
    <ToastContext.Provider value={{ toast }}>
      <AuthContext.Provider value={authValue}>
        {children}
        <div className="toast-host" aria-live="polite">
          {toasts.map((t) => (
            <div className="toast" key={t.id} role="status">
              {t.tone === 'ok' && <CheckCircle size={18} weight="fill" className="tone-ok" />}
              {t.tone === 'warn' && <WarningCircle size={18} weight="fill" className="tone-warn" />}
              {t.tone === 'err' && <WarningCircle size={18} weight="fill" style={{ color: 'var(--bad)' }} />}
              {t.tone === 'info' && <Info size={18} weight="fill" className="tone-info" />}
              <span>{t.msg}</span>
            </div>
          ))}
        </div>
      </AuthContext.Provider>
    </ToastContext.Provider>
  )
}

export function LoadingScreen({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="min-h-[100dvh] grid place-items-center">
      <div className="flex flex-col items-center gap-3 text-text2">
        <CircleNotch size={26} className="animate-spin tone-ember" />
        <span className="overline">{label}</span>
      </div>
    </div>
  )
}
