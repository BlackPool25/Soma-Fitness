import {
  useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode,
  type SelectHTMLAttributes, type TextareaHTMLAttributes,
} from 'react'
import { createPortal } from 'react-dom'
import { CircleNotch, X } from '@phosphor-icons/react'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'
type Size = 'sm' | 'md' | 'lg'

interface BtnProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  size?: Size
  icon?: ReactNode
  loading?: boolean
  block?: boolean
}

export function Button({ variant = 'secondary', size = 'md', icon, loading, block, children, className = '', disabled, ...rest }: BtnProps) {
  const cls = [
    'btn', `btn-${variant}`,
    size === 'sm' ? 'btn-sm' : size === 'lg' ? 'btn-lg' : '',
    block ? 'btn-block' : '',
    !children ? 'btn-icon' : '',
    className,
  ].filter(Boolean).join(' ')
  return (
    <button type="button" className={cls} disabled={disabled || loading} {...rest}>
      {loading ? <CircleNotch size={16} className="spin" /> : icon}
      {children}
    </button>
  )
}

export function Card({ children, className = '', ...rest }: { children: ReactNode; className?: string } & React.HTMLAttributes<HTMLDivElement>) {
  return <div className={`card ${className}`} {...rest}>{children}</div>
}

export function Segmented<T extends string>({ options, value, onChange, ariaLabel }: {
  options: Array<{ value: T; label: string | ReactNode }>
  value: T
  onChange: (v: T) => void
  ariaLabel?: string
}) {
  return (
    <div className="segmented" role="group" aria-label={ariaLabel}>
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          className={`segment ${value === o.value ? 'active' : ''}`}
          aria-pressed={value === o.value}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}

export function Chip({ active, children, onClick, title, type = 'button' }: {
  active?: boolean; children: ReactNode; onClick?: () => void; title?: string; type?: 'button' | 'submit'
}) {
  return <button type={type} title={title} className={`chip ${active ? 'active' : ''}`} onClick={onClick}>{children}</button>
}

export function ProgressBar({ value, color = 'var(--ice)', height }: { value: number; color?: string; height?: number }) {
  const clamped = Math.max(0, Math.min(100, value))
  return (
    <div className="progress" style={height ? { height } : undefined} role="progressbar" aria-valuenow={Math.round(clamped)} aria-valuemin={0} aria-valuemax={100}>
      <span style={{ transform: `scaleX(${clamped / 100})`, background: color }} />
    </div>
  )
}

export function Ring({ value, size = 128, stroke = 10, color = 'var(--ice)', track = 'var(--surface-hover)', children, ariaLabel }: {
  value: number; size?: number; stroke?: number; color?: string; track?: string; children?: ReactNode; ariaLabel?: string
}) {
  const clamped = Math.max(0, Math.min(100, value))
  const r = (size - stroke) / 2
  const c = 2 * Math.PI * r
  return (
    <div className="ring-wrap" role="img" aria-label={ariaLabel || `${Math.round(clamped)} percent`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth={stroke} />
        <circle
          cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={stroke}
          strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - clamped / 100)}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
          style={{ transition: 'stroke-dashoffset 500ms var(--ease)' }}
        />
      </svg>
      <div className="ring-center">{children}</div>
    </div>
  )
}

export function Stat({ label, value, unit, sub, className = '' }: { label: string; value: ReactNode; unit?: string; sub?: ReactNode; className?: string }) {
  return (
    <div className={className}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}{unit && <span className="unit">{unit}</span>}</div>
      {sub && <div className="stat-sub">{sub}</div>}
    </div>
  )
}

export function Badge({ children, tone = 'neutral' }: { children: ReactNode; tone?: 'neutral' | 'ice' | 'sun' | 'ok' | 'warn' | 'bad' | 'info' }) {
  const cls = tone === 'neutral' ? '' : `badge-${tone}`
  return <span className={`badge ${cls}`}>{children}</span>
}

export function Field({ label, helper, error, children, className = '' }: {
  label: string; helper?: string; error?: string | null; children: ReactNode; className?: string
}) {
  return (
    <label className={`field ${className}`}>
      <span className="label">{label}</span>
      {children}
      {error ? <span className="error-text">{error}</span> : helper ? <span className="helper">{helper}</span> : null}
    </label>
  )
}

export function Input({ className = '', ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`input ${className}`} {...rest} />
}

export function Select({ className = '', children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={`select ${className}`} {...rest}>{children}</select>
}

export function Textarea({ className = '', ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`textarea ${className}`} {...rest} />
}

export function Sheet({ open, onClose, title, children, footer, wide, className = '' }: {
  open: boolean; onClose: () => void; title: ReactNode; children: ReactNode; footer?: ReactNode; wide?: boolean; className?: string
}) {
  const titleId = useId()
  const panelRef = useRef<HTMLDivElement>(null)
  const closeRef = useRef(onClose)
  closeRef.current = onClose
  const prevFocusRef = useRef<HTMLElement | null>(null)
  const wasOpenRef = useRef(false)
  // Capture the trigger during render, before children with autoFocus mount inside the portal.
  if (open && !wasOpenRef.current) {
    const ae = document.activeElement as HTMLElement | null
    if (ae && !ae.closest('.sheet')) prevFocusRef.current = ae
  }
  wasOpenRef.current = open

  useEffect(() => {
    if (!open) return
    const root = document.getElementById('root')
    const panel = panelRef.current
    const focusables = () => panel
      ? Array.from(panel.querySelectorAll<HTMLElement>('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'))
          .filter((el) => !el.hasAttribute('disabled') && !el.hasAttribute('hidden'))
      : []
    // Move focus into the dialog (close button first so screen readers announce the labelled dialog).
    window.setTimeout(() => {
      const f = focusables()
      ;(f[0] || panel)?.focus()
    }, 0)
    root?.setAttribute('inert', '')
    root?.setAttribute('aria-hidden', 'true')
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); closeRef.current(); return }
      if (e.key !== 'Tab') return
      const f = focusables()
      if (!f.length) { e.preventDefault(); panel?.focus(); return }
      const first = f[0]
      const last = f[f.length - 1]
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
    }
    document.addEventListener('keydown', onKey)
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = prevOverflow
      root?.removeAttribute('inert')
      root?.removeAttribute('aria-hidden')
      const target = prevFocusRef.current
      if (target && document.contains(target)) target.focus({ preventScroll: true })
    }
  }, [open])

  if (!open) return null
  return createPortal(
    <div className="sheet-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div
        ref={panelRef}
        className={`sheet ${wide ? 'sheet--wide' : ''} ${className}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
      >
        <div className="sheet__grab" />
        <div className="sheet__head">
          <h2 className="sheet__title" id={titleId}>{title}</h2>
          <Button variant="ghost" size="sm" icon={<X size={18} />} aria-label="Close" onClick={onClose} />
        </div>
        <div className="sheet__body">{children}</div>
        {footer && <div className="sheet__foot">{footer}</div>}
      </div>
    </div>,
    document.body,
  )
}

export function Empty({ icon, title, children, action }: { icon?: ReactNode; title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty">
      {icon}
      <div className="empty__title">{title}</div>
      {children && <div style={{ fontSize: 13, maxWidth: '38ch' }}>{children}</div>}
      {action}
    </div>
  )
}

export function Skeleton({ height = 20, width = '100%', radius = 8, style }: { height?: number | string; width?: number | string; radius?: number; style?: React.CSSProperties }) {
  return <div className="skeleton" style={{ height, width, borderRadius: radius, ...style }} aria-hidden="true" />
}

export function Spinner({ size = 20 }: { size?: number }) {
  return <CircleNotch size={size} className="spin tone-ice" aria-label="Loading" />
}

export function Toggle({ on, onChange, label }: { on: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button type="button" role="switch" aria-checked={on} aria-label={label} className={`switch ${on ? 'on' : ''}`}
      onClick={() => onChange(!on)} />
  )
}

export function PageHeader({ title, sub, actions, kicker }: { title: string; sub?: ReactNode; actions?: ReactNode; kicker?: ReactNode }) {
  return (
    <header className="page-header">
      <div className="page-header__lead">
        {kicker && <div className="page-kicker"><span className="page-kicker__tick" />{kicker}</div>}
        <h1 className="page-title">{title}</h1>
        {sub && <div className="page-sub">{sub}</div>}
      </div>
      {actions && <div className="page-header__actions">{actions}</div>}
    </header>
  )
}

export function useIdSafe(prefix: string): string {
  const id = useId()
  return `${prefix}-${id.replace(/[^a-zA-Z0-9_-]/g, '')}`
}

/** Small debounced loading wrapper state for AI parse calls. */
export function useAsyncAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  async function run<T>(fn: () => Promise<T>): Promise<T | undefined> {
    setBusy(true)
    setError(null)
    try {
      return await fn()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong')
      return undefined
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, setError, run }
}
