import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, EyeSlash, LockKey, ShieldCheck } from '@phosphor-icons/react'
import { useAuth } from '../state/AppContext'
import { post, errorMessage } from '../lib/api'
import { BrandMark } from '../components/Shell'

function octPoints(radius: number, turn = 22.5): string {
  return Array.from({ length: 8 }, (_, i) => {
    const a = ((turn + i * 45) * Math.PI) / 180
    return `${(Math.cos(a) * radius).toFixed(1)},${(Math.sin(a) * radius).toFixed(1)}`
  }).join(' ')
}

const CAPS = [
  { n: '01', title: 'Forecast, not guesswork', body: 'Adaptive TDEE and a 12-week trajectory cone from real intake and weigh-ins.' },
  { n: '02', title: 'The next load is written', body: 'Per-exercise weight, reps and RIR targets adapt to the last session and today’s readiness.' },
  { n: '03', title: 'Local by construction', body: 'SQLite, local models, compressed backups. No account, no cloud, no telemetry.' },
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
    if (!email.trim() || !email.includes('@')) { setError('Enter the email for this instance.'); return }
    if (password.length < 8) { setError('Password must be at least 8 characters.'); return }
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

  return (
    <div className="login">
      <section className="login__art" aria-label="OSMIUM — local training lab">
        <div className="login__texture" aria-hidden="true" />
        <div className="login__ruler" aria-hidden="true" />

        <header className="login__bar">
          <div className="login__brand">
            <BrandMark size={34} />
            <div>
              <div className="login__word">OS<span>MIUM</span></div>
              <div className="login__tag">TRAINING LAB</div>
            </div>
          </div>
          <div className="login__index">OBSIDIAN + EMBER <span>/</span> 01</div>
        </header>

        <div className="login__figure" aria-hidden="true">
          <svg viewBox="-400 -400 800 800">
            <g fill="none">
              <polygon points={octPoints(350)} stroke="rgba(242,239,231,0.07)" strokeWidth="1" />
              <polygon points={octPoints(278, 0)} stroke="rgba(242,239,231,0.06)" strokeWidth="1" />
              <polygon points={octPoints(212)} stroke="rgba(242,239,231,0.09)" strokeWidth="1" />
              <polygon points={octPoints(150, 0)} stroke="rgba(255,107,44,0.24)" strokeWidth="1" />
              {[-400, 400].map((v) => (
                <g key={v}>
                  <line x1={v} y1="-400" x2={v} y2="400" stroke="rgba(242,239,231,0.05)" />
                  <line x1="-400" y1={v} x2="400" y2={v} stroke="rgba(242,239,231,0.05)" />
                </g>
              ))}
              <path d="M-320 150 L-238 98 L-176 132 L-92 42 L-18 78 L68 -26 L132 8 L230 -112" stroke="var(--ember)" strokeWidth="2.2" strokeLinecap="square" strokeLinejoin="miter" />
              <path d="M-320 150 L-320 400 L230 400 L230 -112" stroke="rgba(255,107,44,0.12)" strokeWidth="1.2" strokeDasharray="3 7" />
              <rect x="222" y="-120" width="16" height="16" fill="var(--ember)" />
              {Array.from({ length: 36 }, (_, i) => {
                const a = (i * 10 * Math.PI) / 180
                const r1 = 366
                const r2 = i % 3 === 0 ? 382 : 374
                return <line key={i} x1={Math.cos(a) * r1} y1={Math.sin(a) * r1} x2={Math.cos(a) * r2} y2={Math.sin(a) * r2} stroke="rgba(242,239,231,0.18)" strokeWidth="1" />
              })}
            </g>
          </svg>
        </div>

        <div className="login__hero">
          <div className="page-kicker"><span className="page-kicker__tick" /> PRIVATE TRAINING INSTRUMENT · EST. 2026</div>
          <h1 className="login__headline">
            <span>YOUR BODY</span>
            <span>IS A <em>SYSTEM.</em></span>
            <span>READ IT.</span>
          </h1>
          <p className="login__lede">
            Log the work — lifts, meals, sleep, weigh-ins. OSMIUM turns the noise into one clear signal: what to eat, what to lift next, and when to hold steady.
          </p>
        </div>

        <footer className="login__foot">
          <div className="login__caps">
            {CAPS.map((c) => (
              <div className="login__cap" key={c.n}>
                <div className="login__cap-num">{c.n}</div>
                <div>
                  <div className="login__cap-title">{c.title}</div>
                  <div className="login__cap-body">{c.body}</div>
                </div>
              </div>
            ))}
          </div>
          <div className="login__meta">
            <span className="status-dot" />
            <span>LOCAL ENGINE</span>
            <span className="login__meta-dim">SQLITE · PRIVATE · :8787</span>
          </div>
        </footer>
      </section>

      <main className="login__panel">
        <div className="login__panel-inner">
          <div className="login__mobile-brand">
            <BrandMark size={30} />
            <div>
              <div className="login__word">OS<span>MIUM</span></div>
              <div className="login__tag">TRAINING LAB</div>
            </div>
          </div>
          <div className="login__mobile-hero">
            <div className="page-kicker"><span className="page-kicker__tick" /> PRIVATE TRAINING INSTRUMENT</div>
            <div className="login__mobile-headline">YOUR BODY IS A <em>SYSTEM.</em></div>
          </div>

          <div className="login__step">
            <span>ACCESS</span>
            <span className="login__step-line" />
            <span>{registering ? 'CREATE ACCOUNT' : 'RETURNING ATHLETE'}</span>
          </div>

          <h2 className="login__title">{registering ? 'Claim this instance.' : 'Sign in.'}</h2>
          <p className="login__sub">
            {registering
              ? 'This OSMIUM lives on your machine. Create the only account — once claimed, registration closes.'
              : 'Your log, plan, photos and models are exactly where you left them. This machine only.'}
          </p>

          <form className="login__form" onSubmit={submit} noValidate>
            <label className="login__field">
              <span className="login__label">Email</span>
              <input
                className="login__input" type="email" inputMode="email" autoComplete="email" required
                placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)}
                aria-invalid={error && !email.includes('@') ? true : undefined}
              />
            </label>
            <label className="login__field">
              <span className="login__label">Password</span>
              <span className="login__pw">
                <input
                  className="login__input" type={showPw ? 'text' : 'password'}
                  autoComplete={registering ? 'new-password' : 'current-password'}
                  required minLength={8} placeholder={registering ? 'At least 8 characters' : 'Your password'}
                  value={password} onChange={(e) => setPassword(e.target.value)}
                />
                <button
                  type="button" className="login__eye" aria-label={showPw ? 'Hide password' : 'Show password'}
                  onClick={() => setShowPw((s) => !s)}
                >
                  {showPw ? <EyeSlash size={18} /> : <Eye size={18} />}
                </button>
              </span>
            </label>

            {error && (
              <div className="login__error" role="alert">
                <LockKey size={15} weight="bold" />
                <span>{error}</span>
              </div>
            )}

            <button type="submit" className="btn btn-primary btn-lg login__submit" disabled={busy}>
              {busy ? <span className="login__spinner" aria-hidden="true" /> : null}
              <span>{registering ? 'Create the account' : 'Enter OSMIUM'}</span>
              {!busy && <ArrowRight size={18} weight="bold" />}
            </button>
          </form>

          <div className="login__security">
            <ShieldCheck size={18} className="tone-ember" />
            <p><b>Single-user &amp; local.</b> Hashed password, http-only session cookie, data in a Docker volume. Open Food Facts is contacted only if you scan a barcode; everything else runs here.</p>
          </div>

          <div className="login__bottom">
            <span>OSMIUM v1.1</span>
            <span>OBSIDIAN + EMBER</span>
          </div>
        </div>
      </main>
    </div>
  )
}
