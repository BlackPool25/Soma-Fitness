import { useEffect, useState } from 'react'
import {
  Bell, CheckCircle, CloudArrowUp, DownloadSimple, SignOut, Sparkle, WarningCircle,
} from '@phosphor-icons/react'
import {
  Badge, Button, Card, Empty, Field, Input, PageHeader, Segmented, Select, Skeleton, Toggle,
} from '../components/ui'
import { useFetch } from '../lib/useFetch'
import { errorMessage, get, post, put, todayISO } from '../lib/api'
import { fmt, fmt1, WEEKDAYS } from '../lib/format'
import { useAuth, useToast } from '../state/AppContext'
import type { Profile } from '../lib/types'

interface Reminder { id: number; key: string; label: string; time_hhmm: string; days_mask: number; enabled: number; message: string }
interface Baseline { id: number; exercise_id: number; name: string; muscle_group: string; weight_kg: number; reps: number; rir: number }
interface AiStatus { online: boolean; text_model: string; vision_model: string; text_available: boolean; vision_available: boolean; models: string[] }

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(base64)
  const arr = new Uint8Array(raw.length)
  for (let i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i)
  return arr
}

function bufToB64(buf: ArrayBuffer | null): string {
  if (!buf) return ''
  const bytes = new Uint8Array(buf)
  let bin = ''
  bytes.forEach((b) => { bin += String.fromCharCode(b) })
  return btoa(bin)
}

function ReminderRow({ r, onSave }: { r: Reminder; onSave: (id: number, body: Record<string, unknown>) => Promise<void> }) {
  const [time, setTime] = useState(r.time_hhmm)
  useEffect(() => { setTime(r.time_hhmm) }, [r.time_hhmm])
  const daily = r.days_mask === 127
  const days = WEEKDAYS.filter((_, i) => ((r.days_mask >> i) & 1) === 1).join(' ')
  return (
    <div className="reminder-row">
      <input className="input" type="time" value={time} aria-label={`${r.label} time`}
        onChange={(e) => setTime(e.target.value)}
        onBlur={() => { if (time !== r.time_hhmm && /^\d{2}:\d{2}$/.test(time)) void onSave(r.id, { time_hhmm: time }) }} />
      <div className="min-w-0">
        <div className="text-[13.5px] font-medium">{r.label}</div>
        <div className="helper truncate">{r.message || 'Reminder'} · {daily ? 'Daily' : days}</div>
      </div>
      <Toggle on={!!r.enabled} label={`${r.label} enabled`} onChange={(v) => void onSave(r.id, { enabled: v ? 1 : 0 })} />
    </div>
  )
}

export default function Settings() {
  const { profile, user, setProfile, logout } = useAuth()
  const { toast } = useToast()
  const today = todayISO()
  const remQ = useFetch<{ reminders: Reminder[] }>('/api/reminders')
  const baseQ = useFetch<{ baselines: Baseline[] }>('/api/workouts/baselines')
  const aiQ = useFetch<AiStatus>('/api/ai/status')
  const [profileForm, setProfileForm] = useState({ name: '', sex: 'male', age: '25', height_cm: '175', activity_level: 'moderate', goal_weight_kg: '75', goal_rate_kg_wk: '0.5', bedtime: '22:45', wake_time: '06:00' })
  const [targets, setTargets] = useState({ target_calories: '', protein_target_g: '', fat_target_g: '', carb_target_g: '', fiber_target_g: '', water_target_ml: '', steps_target: '', sleep_target_h: '' })
  const [busy, setBusy] = useState<string | null>(null)
  const [subCount, setSubCount] = useState(0)
  const [pushBusy, setPushBusy] = useState(false)
  const [pushMsg, setPushMsg] = useState<string | null>(null)
  const [autoInfo, setAutoInfo] = useState<string | null>(null)

  useEffect(() => {
    if (!profile) return
    setProfileForm({
      name: profile.name || '', sex: profile.sex, age: String(profile.age), height_cm: String(profile.height_cm),
      activity_level: profile.activity_level, goal_weight_kg: String(profile.goal_weight_kg ?? ''),
      goal_rate_kg_wk: String(profile.goal_rate_kg_wk), bedtime: profile.bedtime || '22:45', wake_time: profile.wake_time || '06:00',
    })
    setTargets({
      target_calories: profile.target_calories != null ? String(profile.target_calories) : '',
      protein_target_g: profile.protein_target_g != null ? String(profile.protein_target_g) : '',
      fat_target_g: profile.fat_target_g != null ? String(profile.fat_target_g) : '',
      carb_target_g: profile.carb_target_g != null ? String(profile.carb_target_g) : '',
      fiber_target_g: profile.fiber_target_g != null ? String(profile.fiber_target_g) : '',
      water_target_ml: profile.water_target_ml != null ? String(profile.water_target_ml) : '',
      steps_target: profile.steps_target != null ? String(profile.steps_target) : '',
      sleep_target_h: profile.sleep_target_h != null ? String(profile.sleep_target_h) : '',
    })
  }, [profile])

  useEffect(() => {
    get<{ subscriptions: number }>('/api/push/public-key').then((r) => setSubCount(r.subscriptions)).catch(() => { /* ignore */ })
  }, [])

  async function saveProfile() {
    setBusy('profile')
    try {
      const res = await put<{ profile: Profile }>('/api/profile', {
        ...profileForm, age: parseInt(profileForm.age), height_cm: parseFloat(profileForm.height_cm),
        goal_weight_kg: parseFloat(profileForm.goal_weight_kg), goal_rate_kg_wk: parseFloat(profileForm.goal_rate_kg_wk),
      })
      setProfile(res.profile)
      toast('Profile updated', 'ok')
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(null) }
  }

  function setT(k: keyof typeof targets, v: string) { setTargets((t) => ({ ...t, [k]: v })) }

  async function saveTargets() {
    setBusy('targets')
    try {
      const numeric: Record<string, number> = {}
      for (const [k, v] of Object.entries(targets)) {
        if (v !== '') numeric[k] = parseFloat(v)
      }
      const res = await put<{ profile: Profile }>('/api/profile', numeric)
      setProfile(res.profile)
      toast('Targets saved', 'ok')
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(null) }
  }

  async function autoTargets() {
    setBusy('targets')
    try {
      const an = await get<{ latest: { weight_kg: number | null; trend_weight_kg: number }; recommendation: { calories: number } }>(`/api/body/analysis?date=${today}`)
      const w = an.latest.weight_kg || an.latest.trend_weight_kg
      const cal = an.recommendation.calories
      const protein = Math.round(Math.max(140, Math.min(175, 1.8 * w)))
      const fat = Math.round(Math.max(50, Math.min(80, 0.75 * w)))
      const carbs = Math.round(Math.max(120, (cal - protein * 4 - fat * 9) / 4))
      setTargets((t) => ({ ...t, target_calories: String(cal), protein_target_g: String(protein), fat_target_g: String(fat), carb_target_g: String(carbs) }))
      setAutoInfo(`Model: TDEE ${fmt(cal)} kcal target for ~${fmt1(profile?.goal_rate_kg_wk ?? 0.5)} kg/wk · protein ${protein} g (1.8 g/kg at ${fmt1(w)} kg) · fat ${fat} g · remaining carbs ${carbs} g.`)
      toast('Targets filled from the model — save to apply', 'info')
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(null) }
  }

  async function saveReminder(id: number, body: Record<string, unknown>) {
    try {
      await put(`/api/reminders/${id}`, body)
      remQ.refetch()
    } catch (e) { toast(errorMessage(e), 'err') }
  }

  async function enablePush() {
    setPushMsg(null)
    if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) {
      setPushMsg('This browser does not support Web Push. On Android use Chrome, install OSMIUM to home screen, and try again.')
      return
    }
    setPushBusy(true)
    try {
      const perm = await Notification.requestPermission()
      if (perm !== 'granted') { setPushMsg('Notification permission was not granted. Allow it in browser site settings and retry.'); return }
      let reg = await navigator.serviceWorker.getRegistration()
      if (!reg) reg = await navigator.serviceWorker.register('/sw.js')
      await navigator.serviceWorker.ready
      const keyRes = await get<{ public_key: string }>('/api/push/public-key')
      const exists = await reg.pushManager.getSubscription()
      const sub = exists || await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: urlBase64ToUint8Array(keyRes.public_key).buffer as ArrayBuffer })
      await post('/api/push/subscribe', { endpoint: sub.endpoint, keys: { p256dh: bufToB64(sub.getKey('p256dh')), auth: bufToB64(sub.getKey('auth')) } })
      const k = await get<{ subscriptions: number }>('/api/push/public-key')
      setSubCount(k.subscriptions)
      setPushMsg('Notifications enabled on this device. OSMIUM runs on your PC — the PC and tunnel must be online for reminders to arrive.')
      toast('Push notifications enabled', 'ok')
    } catch (e) {
      setPushMsg(errorMessage(e))
    } finally {
      setPushBusy(false)
    }
  }

  async function sendTest() {
    setPushBusy(true)
    try {
      const res = await post<{ sent: number; failed: number; subscriptions: number }>('/api/push/test')
      if (!res.subscriptions) { setPushMsg('No devices subscribed yet — tap Enable notifications on this device first.'); return }
      setPushMsg(`Test sent: ${res.sent} delivered, ${res.failed} failed.`)
    } catch (e) { setPushMsg(errorMessage(e)) } finally { setPushBusy(false) }
  }

  async function exportData() {
    try {
      const data = await get<Record<string, unknown>>('/api/profile/export')
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `osmium-export-${today}.json`
      a.click()
      URL.revokeObjectURL(url)
      toast('Data exported as JSON', 'ok')
    } catch (e) { toast(errorMessage(e), 'err') }
  }

  const [pwCurrent, setPwCurrent] = useState('')
  const [pwNew, setPwNew] = useState('')
  const [pwBusy, setPwBusy] = useState(false)

  async function changePassword() {
    if (!pwCurrent || pwNew.length < 8) { toast('Enter current password and a new password of at least 8 characters.', 'warn'); return }
    setPwBusy(true)
    try {
      await post('/api/auth/change-password', { current_password: pwCurrent, new_password: pwNew })
      toast('Password updated', 'ok')
      setPwCurrent(''); setPwNew('')
    } catch (e) { toast(errorMessage(e), 'err') } finally { setPwBusy(false) }
  }

  async function doLogout() { await logout(); window.location.href = '/login' }

  const [baseEdit, setBaseEdit] = useState<Record<number, { weight: string; reps: string; rir: string }>>({})
  useEffect(() => {
    const m: Record<number, { weight: string; reps: string; rir: string }> = {}
    for (const b of baseQ.data?.baselines || []) m[b.exercise_id] = { weight: String(b.weight_kg), reps: String(b.reps), rir: String(b.rir) }
    setBaseEdit(m)
  }, [baseQ.data])

  async function saveBaselines() {
    setBusy('baselines')
    try {
      const items = Object.entries(baseEdit).flatMap(([id, v]) => {
        const w = parseFloat(v.weight)
        if (!(w > 0)) return []
        return [{ exercise_id: Number(id), weight_kg: w, reps: parseInt(v.reps) || 8, rir: parseFloat(v.rir) || 2 }]
      })
      await put('/api/workouts/baselines', { items })
      baseQ.refetch()
      toast('Baselines updated — next-session targets recomputed', 'ok')
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(null) }
  }

  if (!profile) return <div className="page"><PageHeader title="Settings" /><Skeleton height={240} /></div>

  return (
    <div className="page">
      <PageHeader kicker="System" title="Settings" sub="Profile, targets, reminders, local AI and data" />

      <div className="settings-grid">
        <div className="stack">
          <Card>
            <div className="card-head"><div className="card-title">Profile & goal</div></div>
            <div className="form-grid">
              <Field label="Name"><Input value={profileForm.name} onChange={(e) => setProfileForm((f) => ({ ...f, name: e.target.value }))} /></Field>
              <Field label="Sex">
                <Select value={profileForm.sex} onChange={(e) => setProfileForm((f) => ({ ...f, sex: e.target.value }))}>
                  <option value="male">Male</option><option value="female">Female</option>
                </Select>
              </Field>
              <Field label="Age"><Input type="number" inputMode="numeric" value={profileForm.age} onChange={(e) => setProfileForm((f) => ({ ...f, age: e.target.value }))} /></Field>
              <Field label="Height (cm)"><Input type="number" inputMode="decimal" value={profileForm.height_cm} onChange={(e) => setProfileForm((f) => ({ ...f, height_cm: e.target.value }))} /></Field>
              <Field label="Goal weight (kg)"><Input type="number" inputMode="decimal" step="0.1" value={profileForm.goal_weight_kg} onChange={(e) => setProfileForm((f) => ({ ...f, goal_weight_kg: e.target.value }))} /></Field>
              <Field label="Loss pace (kg/week)">
                <Select value={profileForm.goal_rate_kg_wk} onChange={(e) => setProfileForm((f) => ({ ...f, goal_rate_kg_wk: e.target.value }))}>
                  <option value="0.25">0.25 — gentle</option><option value="0.5">0.5 — steady</option><option value="0.75">0.75 — aggressive</option>
                </Select>
              </Field>
              <Field label="Activity level">
                <Select value={profileForm.activity_level} onChange={(e) => setProfileForm((f) => ({ ...f, activity_level: e.target.value }))}>
                  <option value="sedentary">Sedentary</option><option value="light">Light</option><option value="moderate">Moderate</option>
                  <option value="very">Very active</option><option value="athlete">Athlete</option>
                </Select>
              </Field>
              <div className="span-2 form-grid">
                <Field label="Bedtime"><Input type="time" value={profileForm.bedtime} onChange={(e) => setProfileForm((f) => ({ ...f, bedtime: e.target.value }))} /></Field>
                <Field label="Wake time"><Input type="time" value={profileForm.wake_time} onChange={(e) => setProfileForm((f) => ({ ...f, wake_time: e.target.value }))} /></Field>
              </div>
            </div>
            <Button variant="primary" className="mt-4" loading={busy === 'profile'} onClick={saveProfile}>Save profile</Button>
          </Card>

          <Card>
            <div className="card-head">
              <div>
                <div className="card-title">Daily targets</div>
                <div className="helper">Auto-fill from adaptive TDEE, or set your own.</div>
              </div>
              <Button variant="secondary" size="sm" icon={<Sparkle size={15} />} loading={busy === 'targets'} onClick={autoTargets}>Auto-fill</Button>
            </div>
            {autoInfo && <div className="ai-box mb-3 text-[12.5px] text-text2">{autoInfo}</div>}
            <div className="form-grid">
              <Field label="Calories (kcal)"><Input type="number" inputMode="numeric" value={targets.target_calories} onChange={(e) => setT('target_calories', e.target.value)} /></Field>
              <Field label="Protein (g)"><Input type="number" inputMode="numeric" value={targets.protein_target_g} onChange={(e) => setT('protein_target_g', e.target.value)} /></Field>
              <Field label="Carbs (g)"><Input type="number" inputMode="numeric" value={targets.carb_target_g} onChange={(e) => setT('carb_target_g', e.target.value)} /></Field>
              <Field label="Fat (g)"><Input type="number" inputMode="numeric" value={targets.fat_target_g} onChange={(e) => setT('fat_target_g', e.target.value)} /></Field>
              <Field label="Fibre (g)"><Input type="number" inputMode="numeric" value={targets.fiber_target_g} onChange={(e) => setT('fiber_target_g', e.target.value)} /></Field>
              <Field label="Water (ml)"><Input type="number" inputMode="numeric" value={targets.water_target_ml} onChange={(e) => setT('water_target_ml', e.target.value)} /></Field>
              <Field label="Steps"><Input type="number" inputMode="numeric" value={targets.steps_target} onChange={(e) => setT('steps_target', e.target.value)} /></Field>
              <Field label="Sleep goal (h)"><Input type="number" inputMode="decimal" step="0.25" value={targets.sleep_target_h} onChange={(e) => setT('sleep_target_h', e.target.value)} /></Field>
            </div>
            <Button variant="primary" className="mt-4" loading={busy === 'targets'} onClick={saveTargets}>Save targets</Button>
          </Card>

          <Card>
            <div className="card-head">
              <div>
                <div className="card-title">Strength baselines</div>
                <div className="helper">Calibration priors for the next-session model. Edit when you have a better estimate.</div>
              </div>
              <Button variant="secondary" size="sm" loading={busy === 'baselines'} disabled={!baseQ.data?.baselines.length} onClick={saveBaselines}>Save baselines</Button>
            </div>
            {!baseQ.data?.baselines.length ? (
              <Empty title="No baselines yet">Log one session for any exercise — or baselines are optional. The model calibrates after the first set is logged.</Empty>
            ) : (
              <div className="baseline-grid">
                {baseQ.data.baselines.map((b) => {
                  const v = baseEdit[b.exercise_id] || { weight: String(b.weight_kg), reps: String(b.reps), rir: String(b.rir) }
                  return (
                    <div key={b.exercise_id} className="baseline-row">
                      <div className="baseline-row__name text-[13px] font-medium">{b.name}</div>
                      <Input aria-label={`${b.name} baseline weight`} type="number" value={v.weight} placeholder="kg" onChange={(e) => setBaseEdit((m) => ({ ...m, [b.exercise_id]: { ...v, weight: e.target.value } }))} />
                      <Input aria-label={`${b.name} baseline reps`} type="number" value={v.reps} placeholder="reps" onChange={(e) => setBaseEdit((m) => ({ ...m, [b.exercise_id]: { ...v, reps: e.target.value } }))} />
                      <Input aria-label={`${b.name} baseline RIR`} type="number" value={v.rir} placeholder="RIR" onChange={(e) => setBaseEdit((m) => ({ ...m, [b.exercise_id]: { ...v, rir: e.target.value } }))} />
                    </div>
                  )
                })}
              </div>
            )}
          </Card>
        </div>

        <div className="stack">
          <Card>
            <div className="card-head">
              <div>
                <div className="card-title">Notifications & reminders</div>
                <div className="helper">Web Push on Android Chrome · requires the HTTPS tunnel and the PC online</div>
              </div>
              <Badge tone={subCount > 0 ? 'ember' : 'neutral'}>{subCount} device{subCount === 1 ? '' : 's'}</Badge>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button variant="primary" icon={<Bell size={16} />} loading={pushBusy} onClick={enablePush}>Enable notifications on this device</Button>
              <Button variant="secondary" icon={<CloudArrowUp size={16} />} loading={pushBusy} onClick={sendTest}>Send test</Button>
            </div>
            {pushMsg && <div className="helper mt-2" style={{ color: pushMsg.includes('enabled') || pushMsg.includes('delivered') ? 'var(--ok)' : 'var(--warn)' }}>{pushMsg}</div>}
            <div className="divider" />
            {!remQ.data ? <Skeleton height={160} /> : (
              <div>
                {remQ.data.reminders.map((r) => <ReminderRow key={r.id} r={r} onSave={saveReminder} />)}
              </div>
            )}
            <p className="helper mt-3">Reminders fire in the timezone of the PC (Asia/Kolkata). Default: weigh-in 6:10am, gym 4:45pm on Mon/Tue/Thu/Fri/Sat, wind-down 10:15pm.</p>
          </Card>

          <Card>
            <div className="card-head">
              <div>
                <div className="card-title">Local AI engine</div>
                <div className="helper">Ollama on this PC · zero API cost</div>
              </div>
              <Badge tone={aiQ.data?.online ? 'ok' : 'warn'}>{aiQ.data?.online ? 'Online' : 'Offline'}</Badge>
            </div>
            {aiQ.data ? (
              <div className="list">
                <div className="list-row">
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Text model</div><div className="helper">{aiQ.data.text_model}</div></div>
                  <Badge tone={aiQ.data.text_available ? 'ok' : 'warn'}>{aiQ.data.text_available ? 'Ready' : 'Missing'}</Badge>
                </div>
                <div className="list-row">
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Vision model (food photos)</div><div className="helper">{aiQ.data.vision_model}</div></div>
                  <Badge tone={aiQ.data.vision_available ? 'ok' : 'warn'}>{aiQ.data.vision_available ? 'Ready' : 'Missing'}</Badge>
                </div>
                <div className="list-row">
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Installed Ollama models</div><div className="helper" style={{ overflowWrap: 'anywhere' }}>{aiQ.data.models.join(', ') || 'None found'}</div></div>
                </div>
              </div>
            ) : <Skeleton height={110} />}
            <p className="helper mt-2">Photo and text food parsing plus the coach summary run against these models. If Ollama is offline, food logging and rules-based insights still work.</p>
          </Card>

          <Card>
            <div className="card-title mb-2">Account & data</div>
            <div className="setting-row">
              <div><div className="setting-row__label">Signed in as</div><div className="setting-row__sub">{user?.email}</div></div>
              <Badge>Single-user</Badge>
            </div>
            <div className="border-t border-line pt-3 mt-1">
              <div className="text-[13px] font-semibold mb-2">Change password</div>
              <div className="form-grid">
                <Field label="Current password"><Input type="password" autoComplete="current-password" value={pwCurrent} onChange={(e) => setPwCurrent(e.target.value)} /></Field>
                <Field label="New password" helper="At least 8 characters."><Input type="password" autoComplete="new-password" value={pwNew} onChange={(e) => setPwNew(e.target.value)} /></Field>
              </div>
              <Button variant="secondary" size="sm" className="mt-2" loading={pwBusy} onClick={changePassword}>Update password</Button>
            </div>
            <div className="setting-row">
              <div><div className="setting-row__label">Export everything</div><div className="setting-row__sub">JSON backup of logs, targets, plan and measurements.</div></div>
              <Button variant="secondary" size="sm" icon={<DownloadSimple size={15} />} onClick={exportData}>Export</Button>
            </div>
            <div className="setting-row">
              <div><div className="setting-row__label">Sign out</div><div className="setting-row__sub">Ends this browser session.</div></div>
              <Button variant="danger" size="sm" icon={<SignOut size={15} />} onClick={doLogout}>Sign out</Button>
            </div>
            <div className="helper mt-3">Data lives in a local SQLite database on your PC. Nothing is sent to third parties except barcode lookups to Open Food Facts when you scan a packaged product's barcode.</div>
          </Card>
        </div>
      </div>
    </div>
  )
}
