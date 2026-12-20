import { Suspense, useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Barbell, ChartLineUp, ForkKnife, GearSix, House, List, PersonSimpleRun,
  Plus, SignOut, TrendUp,
} from '@phosphor-icons/react'
import { useAuth } from '../state/AppContext'
import { outboxCount } from '../lib/api'
import { useQuickAdd } from './QuickAdd'
import { Sheet } from './ui'
import somaMark from '../assets/soma-mark.webp'

const NAV = [
  { to: '/', label: 'Today', icon: House },
  { to: '/nutrition', label: 'Nutrition', icon: ForkKnife },
  { to: '/training', label: 'Training', icon: Barbell },
  { to: '/body', label: 'Body', icon: TrendUp },
  { to: '/cardio', label: 'Cardio', icon: PersonSimpleRun },
  { to: '/insights', label: 'Insights', icon: ChartLineUp },
  { to: '/settings', label: 'Settings', icon: GearSix },
]

const MOBILE_PRIMARY = [
  { to: '/', label: 'Today', icon: House },
  { to: '/nutrition', label: 'Food', icon: ForkKnife },
  { to: '/training', label: 'Train', icon: Barbell },
  { to: '/body', label: 'Body', icon: TrendUp },
]

const MOBILE_MORE = [
  { to: '/insights', label: 'Insights & Coach', icon: ChartLineUp },
  { to: '/cardio', label: 'Cardio & Runs', icon: PersonSimpleRun },
  { to: '/settings', label: 'Settings & Reminders', icon: GearSix },
]

export function BrandMark({ size = 36 }: { size?: number }) {
  return <img src={somaMark} width={size} height={size} className="brand__mark" alt="" aria-hidden="true" draggable={false} />
}

function pageLabel(path: string): string {
  if (path.startsWith('/nutrition')) return 'Nutrition'
  if (path.startsWith('/training')) return 'Training'
  if (path.startsWith('/session')) return 'Session'
  if (path.startsWith('/body')) return 'Body'
  if (path.startsWith('/cardio')) return 'Cardio'
  if (path.startsWith('/insights')) return 'Insights'
  if (path.startsWith('/settings')) return 'Settings'
  return 'Today'
}

export default function Shell() {
  const { user, profile, logout } = useAuth()
  const { openQuickAdd } = useQuickAdd()
  const location = useLocation()
  const navigate = useNavigate()
  const [moreOpen, setMoreOpen] = useState(false)
  const [online, setOnline] = useState(typeof navigator === 'undefined' ? true : navigator.onLine)
  const [pending, setPending] = useState(outboxCount())
  const [offlineCopy, setOfflineCopy] = useState(false)
  const mainRef = useRef<HTMLElement>(null)
  const initial = (profile?.name || user?.email || 'O').trim().charAt(0).toUpperCase()
  const inSession = location.pathname.startsWith('/session/')

  useEffect(() => {
    const onOnline = () => { setOnline(true); setOfflineCopy(false) }
    const onOffline = () => setOnline(false)
    const onOutbox = (e: Event) => setPending(((e as CustomEvent<{ count: number }>).detail?.count) ?? outboxCount())
    const onSynced = (e: Event) => { setPending(((e as CustomEvent<{ remaining: number }>).detail?.remaining) ?? outboxCount()); setOfflineCopy(false) }
    const onOfflineUsed = () => setOfflineCopy(true)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    window.addEventListener('soma:outbox', onOutbox)
    window.addEventListener('soma:synced', onSynced)
    window.addEventListener('soma:offline-used', onOfflineUsed)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
      window.removeEventListener('soma:outbox', onOutbox)
      window.removeEventListener('soma:synced', onSynced)
      window.removeEventListener('soma:offline-used', onOfflineUsed)
    }
  }, [])

  useEffect(() => {
    document.title = `${pageLabel(location.pathname)} · Soma`
    if (!inSession) window.scrollTo({ top: 0, behavior: 'auto' })
    const t = window.setTimeout(() => mainRef.current?.focus({ preventScroll: true }), 0)
    return () => window.clearTimeout(t)
  }, [location.pathname, inSession])

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <aside className="sidebar" aria-label="Primary navigation">
        <div className="brand">
          <BrandMark />
          <div>
            <div className="brand__word">Soma</div>
            <span className="brand__tag">BODY LAB</span>
          </div>
        </div>

        <div className="sidebar__label">WORKSPACE</div>
        <nav className="nav-list">
          {NAV.map((item, i) => {
            const Icon = item.icon
            return (
              <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <span className="nav-item__idx">{String(i + 1).padStart(2, '0')}</span>
                <Icon size={18} weight="regular" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>
        <div className="sidebar__spacer" />
        <div className="sidebar__status">
          <span className="live-dot" />
          <span>LOCAL ENGINE</span>
          <span className="sidebar__status-meta">SQLITE · :8642</span>
        </div>
        <div className="sidebar__quick">
          <button type="button" className="btn btn-primary btn-block btn-lg" onClick={() => openQuickAdd()}>
            <Plus size={17} weight="bold" /> Quick add
          </button>
        </div>
        <div className="sidebar__user">
          <div className="avatar">{initial}</div>
          <div style={{ minWidth: 0, flex: 1 }}>
            <div className="truncate" style={{ fontSize: 13, fontWeight: 600 }}>{profile?.name || 'Athlete'}</div>
            <div className="truncate dim" style={{ fontSize: 11 }}>{user?.email}</div>
          </div>
          <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label="Sign out" title="Sign out" onClick={handleLogout}>
            <SignOut size={17} />
          </button>
        </div>
      </aside>

      <main id="main-content" className="main" ref={mainRef} tabIndex={-1}>
        {(!online || offlineCopy || pending > 0) && (
          <div className="offline-bar" role="status" aria-live="polite">
            {!online || offlineCopy
              ? `Offline${pending > 0 ? ` — ${pending} change${pending === 1 ? '' : 's'} queued` : ' — showing saved data'}${offlineCopy && online ? ' · server unreachable' : ''}`
              : `Syncing ${pending} queued change${pending === 1 ? '' : 's'}…`}
          </div>
        )}
        <header className="mobile-topbar">
          <div className="mobile-topbar__brand">
            <BrandMark size={30} />
            <span className="mobile-topbar__word">Soma</span>
            <span className="mobile-topbar__rule" />
            <span className="mobile-topbar__page">{pageLabel(location.pathname)}</span>
          </div>
          <div className="mobile-topbar__actions">
            {!inSession && (
              <button type="button" className="mobile-add" aria-label="Quick add" onClick={() => openQuickAdd()}>
                <span className="mobile-add__pill"><Plus size={14} weight="bold" /> Add</span>
              </button>
            )}
            <button type="button" className="avatar avatar--sm" style={{ border: 'none' }} aria-label="Settings" onClick={() => navigate('/settings')}>
              {initial}
            </button>
          </div>
        </header>

        <Suspense fallback={<div className="page"><div className="overline" style={{ paddingTop: 18 }}>Loading Soma…</div></div>}>
          <Outlet />
        </Suspense>
      </main>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {MOBILE_PRIMARY.map((item) => {
          const Icon = item.icon
          return (
            <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => `mobile-nav__item ${isActive ? 'active' : ''}`}>
              <Icon size={20} weight="regular" />
              <span>{item.label}</span>
            </NavLink>
          )
        })}
        <button type="button" className="mobile-nav__item" onClick={() => setMoreOpen(true)} aria-label="More pages">
          <List size={20} />
          <span>More</span>
        </button>
      </nav>

      <Sheet open={moreOpen} onClose={() => setMoreOpen(false)} title="More">
        <div className="stack">
          {MOBILE_MORE.map((item) => {
            const Icon = item.icon
            return (
              <button
                key={item.to}
                type="button"
                className="card card-hover w-full flex items-center gap-3 text-left"
                style={{ padding: '14px 16px' }}
                onClick={() => { setMoreOpen(false); navigate(item.to) }}
              >
                <Icon size={20} className="text-ice" />
                <span style={{ fontWeight: 600 }}>{item.label}</span>
              </button>
            )
          })}
          <button type="button" className="card card-hover w-full flex items-center gap-3 text-left" style={{ padding: '14px 16px' }} onClick={handleLogout}>
            <SignOut size={20} className="tone-bad" />
            <span style={{ fontWeight: 600 }}>Sign out</span>
          </button>
        </div>
      </Sheet>
    </div>
  )
}
