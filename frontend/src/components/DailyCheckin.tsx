import { useEffect, useState } from 'react'
import { useToast } from '../state/AppContext'
import { errorMessage, get, put } from '../lib/api'
import type { DailyLog } from '../lib/types'
import { Button, Field, Input, Sheet, Toggle } from './ui'

const SCALES: Array<{ key: keyof DailyLog; label: string; low: string; high: string }> = [
  { key: 'sleep_quality', label: 'Sleep quality', low: 'Poor', high: 'Deep' },
  { key: 'soreness', label: 'Soreness', low: 'None', high: 'Wrecked' },
  { key: 'energy', label: 'Energy', low: 'Flat', high: 'Electric' },
  { key: 'mood', label: 'Mood', low: 'Low', high: 'Great' },
]

export default function DailyCheckinSheet({
  open, onClose, date, onSaved,
}: { open: boolean; onClose: () => void; date: string; onSaved: () => void }) {
  const { toast } = useToast()
  const [sleepHours, setSleepHours] = useState('7.5')
  const [sleepQuality, setSleepQuality] = useState(3)
  const [soreness, setSoreness] = useState(2)
  const [energy, setEnergy] = useState(3)
  const [mood, setMood] = useState(3)
  const [steps, setSteps] = useState('')
  const [creatine, setCreatine] = useState(false)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!open) return
    let alive = true
    get<DailyLog>(`/api/daily/${date}`).then((d) => {
      if (!alive) return
      setSleepHours(d.sleep_hours != null ? String(d.sleep_hours) : '7.5')
      setSleepQuality(d.sleep_quality ?? 3)
      setSoreness(d.soreness ?? 2)
      setEnergy(d.energy ?? 3)
      setMood(d.mood ?? 3)
      setSteps(d.steps != null ? String(d.steps) : '')
      setCreatine(!!d.creatine)
    }).catch(() => { /* defaults */ })
    return () => { alive = false }
  }, [open, date])

  async function save() {
    setBusy(true)
    try {
      const body: Record<string, unknown> = {
        sleep_hours: parseFloat(sleepHours) || null,
        sleep_quality: sleepQuality, soreness, energy, mood, creatine: creatine ? 1 : 0,
      }
      if (steps !== '') body.steps = parseInt(steps) || 0
      await put(`/api/daily/${date}`, body)
      toast('Check-in saved — readiness updated', 'ok')
      onSaved()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title="Daily check-in"
      footer={<Button variant="primary" block loading={busy} onClick={save}>Save check-in</Button>}
    >
      <div className="stack">
        <p className="helper" style={{ marginTop: -4 }}>Takes 15 seconds. Feeds the readiness score and today's training autoregulation.</p>
        <div className="form-grid">
          <Field label="Sleep last night (hours)">
            <Input type="number" inputMode="decimal" step="0.25" min="0" max="16" value={sleepHours} onChange={(e) => setSleepHours(e.target.value)} />
          </Field>
          <Field label="Steps so far today">
            <Input type="number" inputMode="numeric" placeholder="e.g. 6500" value={steps} onChange={(e) => setSteps(e.target.value)} />
          </Field>
        </div>
        {SCALES.map((s) => {
          const val = s.key === 'sleep_quality' ? sleepQuality : s.key === 'soreness' ? soreness : s.key === 'energy' ? energy : mood
          const setter = s.key === 'sleep_quality' ? setSleepQuality : s.key === 'soreness' ? setSoreness : s.key === 'energy' ? setEnergy : setMood
          return (
            <div key={s.key} className="field">
              <div className="flex justify-between items-center">
                <span className="label">{s.label}</span>
                <span className="dim text-xs">{s.low} → {s.high}</span>
              </div>
              <div className="grid grid-cols-5 gap-1.5">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button key={n} type="button" onClick={() => setter(n)} aria-pressed={val === n}
                    className={`btn ${val === n ? 'btn-primary' : 'btn-secondary'} btn-sm`} style={{ minHeight: 42 }}>
                    {n}
                  </button>
                ))}
              </div>
            </div>
          )
        })}
        <div className="setting-row" style={{ paddingTop: 4 }}>
          <div>
            <div className="setting-row__label">Creatine 3–5 g taken</div>
            <div className="setting-row__sub">Daily consistency beats timing.</div>
          </div>
          <Toggle on={creatine} onChange={setCreatine} label="Creatine taken" />
        </div>
      </div>
    </Sheet>
  )
}
