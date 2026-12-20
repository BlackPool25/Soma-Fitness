import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, EyeSlash, LockKey, ShieldCheck } from '@phosphor-icons/react'
import { useAuth } from '../state/AppContext'
import { post, errorMessage } from '../lib/api'
import { Button, Field, Input } from '../components/ui'
import { BrandMark } from '../components/Shell'

const TRAJ = [
  { x: 20, y: 190 }, { x: 70, y: 178 }, { x: 120, y: 182 }, { x: 170, y: 160 },
  { x: 220, y: 164 }, { x: 270, y: 140 }, { x: 320, y: 128 }, { x: 360, y: 120 },
]
const FC = [
  { x: 360, y: 120, lo: 120, hi: 120 }, { x: 400, y: 112, lo: 100, hi: 124 },
  { x: 440, y: 102, lo: 88, hi: 116 }, { x: 480, y: 92, lo: 78, hi: 106 }, { x: 520, y: 82, lo: 68, hi: 98 },
]

export default function Login() {
  const { hasUser, user, refresh } = useAuth()
  const navigate = useNavigate()
  const [registering, setRegistering] = useState(!hasUser)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => { setRegistering(!hasUser) }, [hasUser])
  useEffect(() => { if (user) navigate('/', { replace: true }) }, [user, navigate])

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      if (registering) {
        await post('/api/auth/register', { email: email.trim(), password })
      } else {
        await post('/api/auth/login', { email: email.trim(), password })
      }
      await refresh()
      navigate('/', { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const linePath = TRAJ.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x},${p.y}`).join(' ')
  const upper = FC.map((p) => `L${p.x},${p.hi}`).join(' ')
  const lower = [...FC].reverse().map((p) => `L${p.x},${p.lo}`).join(' ')
  const fcLine = FC.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x},${p.y}`).join(' ')
  const last = TRAJ[TRAJ.length - 1]

  return (
    <div className="auth-page">
      <section className="auth-art" aria-label="OSMIUM">
        <div className="auth-art__grid" />
        <div>
          <div className="brand" style={{ padding: 0 }}>
            <BrandMark size={38} />
            <div>
              <div className="brand__word" style={{ fontSize: 30 }}>OS<span>MIUM</span></div>
              <span className="brand__tag">TRAINING LAB</span>
            </div>
          </div>
          <h1 className="auth-art__word" style={{ marginTop: 'clamp(40px, 8vh, 90px)' }}>OS<span>MIUM</span></h1>
          <p className="auth-art__copy" style={{ marginTop: 18 }}>
            The densest version of your training data. Every meal, every set, every kilogram — measured, forecast, and turned into the next move.
          </p>
        </div>
        <svg viewBox="0 0 560 220" className="auth-trajectory" aria-hidden="true">
          <defs>
            <linearGradient id="trajArea" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--volt)" stopOpacity="0.22" />
              <stop offset="100%" stopColor="var(--volt)" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="trajBand" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="var(--volt)" stopOpacity="0.25" />
              <stop offset="100%" stopColor="var(--volt)" stopOpacity="0.06" />
            </linearGradient>
          </defs>
          {[40, 90, 140, 190].map((y) => (
            <line key={y} x1="0" x2="560" y1={y} y2={y} stroke="var(--line)" strokeWidth="1" />
          ))}
          <path d={`${linePath} L360,210 L20,210 Z`} fill="url(#trajArea)" />
          <path d={`M${last.x},${last.y} ${upper} ${lower} Z`} fill="url(#trajBand)" />
          <path d={linePath} fill="none" stroke="var(--volt)" strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d={fcLine} fill="none" stroke="var(--volt)" strokeWidth="2" strokeDasharray="5 5" opacity="0.85" />
          {TRAJ.map((p, i) => (
            <circle key={i} cx={p.x} cy={p.y} r={i === TRAJ.length - 1 ? 5 : 3} fill={i === TRAJ.length - 1 ? 'var(--volt)' : 'var(--text-3)'} />
          ))}
          <circle cx="520" cy="82" r="4" fill="var(--bg)" stroke="var(--volt)" strokeWidth="2" />
          <text x="20" y="34" fill="var(--text-3)" fontSize="11" fontFamily="Barlow Condensed" letterSpacing="2">TREND WEIGHT · 12-WEEK FORECAST</text>
          <text x="540" y="46" fill="var(--volt)" fontSize="11" fontFamily="Barlow Condensed" letterSpacing="1.5" textAnchor="end">MODEL OUTPUT</text>
        </svg>
        <div className="flex flex-wrap gap-2">
          <span className="badge">Local ML models</span>
          <span className="badge">Private by design</span>
          <span className="badge">Installable PWA</span>
        </div>
      </section>

      <main className="auth-panel">
        <div className="auth-card">
          <div className="brand" style={{ display: 'flex' }}>
            <BrandMark size={34} />
            <div>
              <div className="brand__word">OS<span>MIUM</span></div>
              <span className="brand__tag">TRAINING LAB</span>
            </div>
          </div>
          <div className="overline" style={{ marginBottom: 8 }}>{registering ? 'First run · single-user' : 'Welcome back'}</div>
          <h1 className="auth-title">{registering ? 'Claim your instance' : 'Sign in'}</h1>
          <p className="auth-sub">
            {registering
              ? 'This OSMIUM instance lives on your PC. Create your one account — it cannot be registered again.'
              : 'Your data stays on your machine. Sign in to continue the trajectory.'}
          </p>
          <form onSubmit={submit} className="stack" noValidate>
            <Field label="Email">
              <Input
                type="email" inputMode="email" autoComplete="email" required placeholder="you@example.com"
                value={email} onChange={(e) => setEmail(e.target.value)}
              />
            </Field>
            <Field label="Password" helper={registering ? 'At least 8 characters.' : undefined}>
              <div className="input-wrap">
                <Input
                  type={showPw ? 'text' : 'password'} autoComplete={registering ? 'new-password' : 'current-password'}
                  required minLength={8} placeholder={registering ? 'Create a strong password' : 'Your password'}
                  value={password} onChange={(e) => setPassword(e.target.value)} style={{ paddingRight: 46 }}
                />
                <button
                  type="button" className="btn btn-ghost btn-sm btn-icon"
                  style={{ position: 'absolute', right: 3, top: '50%', transform: 'translateY(-50%)', minHeight: 38 }}
                  aria-label={showPw ? 'Hide password' : 'Show password'} onClick={() => setShowPw((s) => !s)}
                >
                  {showPw ? <EyeSlash size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </Field>
            {error && <div className="error-text" role="alert" style={{ display: 'flex', gap: 6, alignItems: 'center' }}><LockKey size={15} /> {error}</div>}
            <Button type="submit" variant="primary" size="lg" block loading={busy} icon={<ArrowRight size={18} weight="bold" />}>
              {registering ? 'Create account' : 'Enter the lab'}
            </Button>
          </form>
          <div className="divider" />
          <div className="flex items-center justify-between gap-2 text-[12.5px] text-text2">
            <span className="flex items-center gap-1.5"><ShieldCheck size={16} className="tone-volt" /> Stored on your PC only</span>
            {!registering && <span className="dim">Account already claimed</span>}
          </div>
        </div>
      </main>
    </div>
  )
}
