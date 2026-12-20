import { Suspense, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Barbell, ChartLineUp, ForkKnife, GearSix, House, List, Lightning, PersonSimpleRun,
  Plus, SignOut, TrendUp,
} from '@phosphor-icons/react'
import { useAuth } from '../state/AppContext'
import { useQuickAdd } from './QuickAdd'
import { Sheet } from './ui'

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

export function BrandMark({ size = 34 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" className="brand__mark" aria-hidden="true">
      <path d="M24 3.2 41.9 13.5v21L24 44.8 6.1 34.5v-21Z" fill="none" stroke="var(--ember)" strokeWidth="1.8" />
      <path d="M24 9.5 36.4 16.7v14.6L24 38.5 11.6 31.3V16.7Z" fill="none" stroke="var(--line-strong)" strokeWidth="1.1" />
      <path d="M14.5 31.8 24.2 23 33.8 14.4" fill="none" stroke="var(--text)" strokeWidth="2.2" strokeLinecap="square" />
      <rect x="30.9" y="13.1" width="4.2" height="4.2" fill="var(--ember)" transform="rotate(45 33 15.2)" />
      <rect x="13.3" y="30.6" width="2.6" height="2.6" fill="var(--ember)" />
    </svg>
  )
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
  const initial = (profile?.name || user?.email || 'O').trim().charAt(0).toUpperCase()
  const inSession = location.pathname.startsWith('/session/')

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
            <div className="brand__word">OS<span>MIUM</span></div>
            <span className="brand__tag">TRAINING LAB</span>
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
          <span className="sidebar__status-meta">SQLITE · :8787</span>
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

      <main id="main-content" className="main">
        <header className="mobile-topbar">
          <div className="mobile-topbar__brand">
            <BrandMark size={26} />
            <span className="mobile-topbar__word">OS<span>MIUM</span></span>
            <span className="mobile-topbar__rule" />
            <span className="mobile-topbar__page">{pageLabel(location.pathname)}</span>
          </div>
          <div className="mobile-topbar__actions">
            {!inSession && (
              <button type="button" className="btn btn-ghost btn-icon btn-sm" aria-label="Quick add" onClick={() => openQuickAdd()}>
                <Lightning size={19} />
              </button>
            )}
            <button type="button" className="avatar avatar--sm" style={{ border: 'none' }} aria-label="Settings" onClick={() => navigate('/settings')}>
              {initial}
            </button>
          </div>
        </header>

        <Suspense fallback={<div className="page"><div className="overline" style={{ paddingTop: 18 }}>Loading OSMIUM…</div></div>}>
          <Outlet />
        </Suspense>
      </main>

      {!inSession && (
        <button type="button" className="fab" aria-label="Quick add" onClick={() => openQuickAdd()}>
          <Plus size={25} weight="bold" />
        </button>
      )}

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
                <Icon size={20} className="text-ember" />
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
