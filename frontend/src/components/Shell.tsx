import { Suspense, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Barbell, ChartLineUp, ForkKnife, GearSix, House, Lightning, List, PersonSimpleRun,
  Plus, SignOut, TrendUp, User, X,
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
      <polygon points="24,3 39,9.5 45,24 39,38.5 24,45 9,38.5 3,24 9,9.5" fill="none" stroke="var(--volt)" strokeWidth="2.4" />
      <path d="M14 31 L22 24 L32 15" fill="none" stroke="var(--volt)" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="32" cy="15" r="2.6" fill="var(--text)" />
      <circle cx="14" cy="31" r="1.8" fill="var(--volt)" />
    </svg>
  )
}

function pageTitle(path: string): string {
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
      <aside className="sidebar" aria-label="Primary navigation">
        <div className="brand">
          <BrandMark />
          <div>
            <div className="brand__word">OS<span>MIUM</span></div>
            <span className="brand__tag">TRAINING LAB</span>
          </div>
        </div>
        <nav className="nav-list">
          {NAV.map((item) => {
            const Icon = item.icon
            return (
              <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
                <Icon size={19} weight="regular" />
                <span>{item.label}</span>
              </NavLink>
            )
          })}
        </nav>
        <div className="sidebar__spacer" />
        <div className="sidebar__quick">
          <button type="button" className="btn btn-primary btn-block" onClick={() => openQuickAdd()}>
            <Plus size={18} weight="bold" /> Quick add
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

      <div className="main">
        <header className="mobile-topbar">
          <div className="flex items-center gap-2.5">
            <BrandMark size={28} />
            <span className="font-cond text-[19px] font-bold tracking-[0.12em] leading-none">OS<span className="text-volt">MIUM</span></span>
            <span className="dim text-[11px] font-cond font-semibold tracking-[0.1em] uppercase border-l border-line pl-2 ml-1">{pageTitle(location.pathname)}</span>
          </div>
          <div className="flex items-center gap-1">
            {!inSession && (
              <button type="button" className="btn btn-ghost btn-icon btn-sm" aria-label="Quick add" onClick={() => openQuickAdd()}>
                <Lightning size={19} />
              </button>
            )}
            <button type="button" className="avatar" style={{ border: 'none' }} aria-label="Settings" onClick={() => navigate('/settings')}>
              {initial}
            </button>
          </div>
        </header>

        <Suspense fallback={<div className="page"><div className="overline" style={{ paddingTop: 18 }}>Loading OSMIUM…</div></div>}>
          <Outlet />
        </Suspense>
      </div>

      {!inSession && (
        <button type="button" className="fab" aria-label="Quick add" onClick={() => openQuickAdd()}>
          <Plus size={26} weight="bold" />
        </button>
      )}

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {MOBILE_PRIMARY.map((item) => {
          const Icon = item.icon
          return (
            <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => `mobile-nav__item ${isActive ? 'active' : ''}`}>
              <Icon size={21} weight="regular" />
              <span>{item.label}</span>
            </NavLink>
          )
        })}
        <button type="button" className="mobile-nav__item" onClick={() => setMoreOpen(true)} aria-label="More pages">
          <List size={21} />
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
                <Icon size={21} className="text-volt" />
                <span style={{ fontWeight: 600 }}>{item.label}</span>
              </button>
            )
          })}
          <button type="button" className="card card-hover w-full flex items-center gap-3 text-left" style={{ padding: '14px 16px' }} onClick={handleLogout}>
            <SignOut size={21} className="tone-bad" />
            <span style={{ fontWeight: 600 }}>Sign out</span>
          </button>
        </div>
      </Sheet>
    </div>
  )
}
