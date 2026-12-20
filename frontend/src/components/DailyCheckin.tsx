import { useEffect, useState } from 'react'
import { useToast } from '../state/AppContext'
import { errorMessage, get, put } from '../lib/api'
import { dateLabel } from '../lib/format'
import type { DailyLog } from '../lib/types'
import { Button, Field, Input, Sheet, Toggle } from './ui'

type ScaleKey = 'sleep_quality' | 'soreness' | 'energy' | 'mood'

const NIGHT_SCALES: Array<{ key: ScaleKey; label: string; low: string; high: string }> = [
  { key: 'sleep_quality', label: 'Sleep quality', low: 'Poor', high: 'Deep' },
]
const NOW_SCALES: Array<{ key: ScaleKey; label: string; low: string; high: string }> = [
  { key: 'soreness', label: 'Soreness', low: 'None', high: 'Wrecked' },
  { key: 'energy', label: 'Energy', low: 'Flat', high: 'Electric' },
  { key: 'mood', label: 'Mood', low: 'Low', high: 'Great' },
]

export default function DailyCheckinSheet({
  open, onClose, date, onSaved,
}: { open: boolean; onClose: () => void; date: string; onSaved: () => void }) {
  const { toast } = useToast()
  // Honest empty states: nothing is pre-filled or saved unless the user sets it.
  const [sleepHours, setSleepHours] = useState('')
  const [scales, setScales] = useState<Record<ScaleKey, number | null>>({
    sleep_quality: null, soreness: null, energy: null, mood: null,
  })
  const [steps, setSteps] = useState('')
  const [creatine, setCreatine] = useState(false)
  const [creatineTouched, setCreatineTouched] = useState(false)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!open) return
    let alive = true
    setSleepHours(''); setScales({ sleep_quality: null, soreness: null, energy: null, mood: null })
    setSteps(''); setCreatine(false); setCreatineTouched(false)
    get<DailyLog>(`/api/daily/${date}`).then((d) => {
      if (!alive) return
      setSleepHours(d.sleep_hours != null ? String(d.sleep_hours) : '')
      setScales({
        sleep_quality: d.sleep_quality ?? null,
        soreness: d.soreness ?? null,
        energy: d.energy ?? null,
        mood: d.mood ?? null,
      })
      setSteps(d.steps != null ? String(d.steps) : '')
      setCreatine(!!d.creatine)
      setCreatineTouched(!!d.creatine)
    }).catch(() => { /* stay empty — no fabricated defaults */ })
    return () => { alive = false }
  }, [open, date])

  async function save() {
    const body: Record<string, unknown> = {}
    const sh = parseFloat(sleepHours)
    if (sleepHours.trim() !== '' && Number.isFinite(sh)) body.sleep_hours = sh
    ;(Object.keys(scales) as ScaleKey[]).forEach((k) => { if (scales[k] != null) body[k] = scales[k] })
    if (steps.trim() !== '') { const s = parseInt(steps, 10); if (Number.isFinite(s)) body.steps = s }
    if (creatineTouched) body.creatine = creatine ? 1 : 0
    if (Object.keys(body).length === 0) {
      toast('Enter at least one value — nothing was saved', 'info')
      return
    }
    setBusy(true)
    try {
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

  function scaleButtons(key: ScaleKey) {
    const val = scales[key]
    return (
      <div className="grid grid-cols-5 gap-1.5">
        {[1, 2, 3, 4, 5].map((n) => (
          <button key={n} type="button" className={`btn ${val === n ? 'btn-primary' : 'btn-secondary'} btn-sm`} style={{ minHeight: 42 }}
            aria-pressed={val === n} onClick={() => setScales((s) => ({ ...s, [key]: s[key] === n ? null : n }))}>{n}</button>
        ))}
      </div>
    )
  }

  function scaleField(s: { key: ScaleKey; label: string; low: string; high: string }) {
    return (
      <div key={s.key} className="field">
        <div className="flex justify-between items-center">
          <span className="label">{s.label}</span>
          <span className="dim text-xs">{s.low} → {s.high}</span>
        </div>
        {scaleButtons(s.key)}
      </div>
    )
  }

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title="Daily check-in"
      footer={<Button variant="primary" block loading={busy} onClick={save}>Save check-in</Button>}
    >
      <div className="stack">
        <p className="helper" style={{ marginTop: -4 }}>
          For <strong>{dateLabel(date)}</strong>. Only fill what you know — blanks stay blank.
          Saved values update today’s readiness and workout targets; you can re-save later, latest wins.
        </p>

        <div>
          <div className="overline">Last night</div>
          <p className="helper">The sleep before you woke up today.</p>
        </div>
        <div className="form-grid">
          <Field label="Sleep (hours)">
            <Input type="number" inputMode="decimal" step="0.25" min="0" max="16" placeholder="e.g. 6.5" value={sleepHours} onChange={(e) => setSleepHours(e.target.value)} />
          </Field>
        </div>
        {NIGHT_SCALES.map(scaleField)}

        <div>
          <div className="overline">Right now</div>
          <p className="helper">How you feel at this moment — morning and evening will differ; update any time.</p>
        </div>
        {NOW_SCALES.map(scaleField)}

        <div>
          <div className="overline">Today so far</div>
          <p className="helper">Partial numbers are fine — update again later today.</p>
        </div>
        <div className="form-grid">
          <Field label="Steps so far">
            <Input type="number" inputMode="numeric" placeholder="e.g. 6500" value={steps} onChange={(e) => setSteps(e.target.value)} />
          </Field>
        </div>
        <div className="setting-row" style={{ paddingTop: 4 }}>
          <div>
            <div className="setting-row__label">Creatine 3–5 g taken</div>
            <div className="setting-row__sub">Daily consistency beats timing.</div>
          </div>
          <Toggle on={creatine} onChange={(v) => { setCreatine(v); setCreatineTouched(true) }} label="Creatine taken" />
        </div>
      </div>
    </Sheet>
  )
}
