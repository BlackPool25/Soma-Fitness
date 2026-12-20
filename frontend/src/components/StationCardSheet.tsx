import { useEffect, useState } from 'react'
import { Button, Field, Input, Select, Sheet, Textarea, Toggle } from './ui'
import { useFetch } from '../lib/useFetch'
import { del, errorMessage, put } from '../lib/api'
import { useToast } from '../state/AppContext'

interface Station {
  exercise_id: number
  gym: string
  machine_series: string
  base_kg: number
  increment_kg: number | null
  seat_setting: string
  pad_setting: string
  notes: string
  pain_flag: boolean
  pain_note: string
  swap_exercise_id: number | null
}

export default function StationCardSheet({ open, onClose, exercise, onSaved }: {
  open: boolean
  onClose: () => void
  exercise: { exercise_id: number; name: string; equipment?: string; load_type?: string } | null
  onSaved?: () => void
}) {
  const { toast } = useToast()
  const stationsQ = useFetch<{ stations: Station[] }>(open ? '/api/stations' : null, [open])
  const libQ = useFetch<{ exercises: Array<{ id: number; name: string; muscle_group: string }> }>(open ? '/api/workouts/exercises' : null, [open])
  const [form, setForm] = useState({
    gym: 'Main gym', machine_series: '', base_kg: '0', increment_kg: '', seat_setting: '', pad_setting: '',
    notes: '', pain_flag: false, pain_note: '', swap_exercise_id: '',
  })
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!open || !exercise) return
    const st = stationsQ.data?.stations.find((s) => s.exercise_id === exercise.exercise_id)
    setForm({
      gym: st?.gym || 'Main gym',
      machine_series: st?.machine_series || exercise.equipment || '',
      base_kg: String(st?.base_kg ?? 0),
      increment_kg: st?.increment_kg != null ? String(st.increment_kg) : '',
      seat_setting: st?.seat_setting || '',
      pad_setting: st?.pad_setting || '',
      notes: st?.notes || '',
      pain_flag: !!st?.pain_flag,
      pain_note: st?.pain_note || '',
      swap_exercise_id: st?.swap_exercise_id ? String(st.swap_exercise_id) : '',
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, exercise?.exercise_id, stationsQ.data])

  if (!exercise) return null
  const swapOptions = (libQ.data?.exercises || []).filter((e) => e.id !== exercise.exercise_id)

  async function save() {
    if (!exercise) return
    setBusy(true)
    try {
      await put(`/api/stations/${exercise.exercise_id}`, {
        gym: form.gym.trim() || 'Main gym',
        machine_series: form.machine_series.trim(),
        base_kg: parseFloat(form.base_kg) || 0,
        increment_kg: form.increment_kg ? parseFloat(form.increment_kg) : null,
        seat_setting: form.seat_setting.trim(),
        pad_setting: form.pad_setting.trim(),
        notes: form.notes.trim(),
        pain_flag: form.pain_flag,
        pain_note: form.pain_note.trim(),
        swap_exercise_id: form.swap_exercise_id ? Number(form.swap_exercise_id) : null,
      })
      toast('Station card saved', 'ok')
      stationsQ.refetch()
      onSaved?.()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!exercise) return
    setBusy(true)
    try {
      await del(`/api/stations/${exercise.exercise_id}`)
      toast('Station card removed', 'info')
      stationsQ.refetch()
      onSaved?.()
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
      title={`Station card · ${exercise.name}`}
      footer={
        <div className="flex gap-2 w-full">
          <Button variant="ghost" loading={busy} onClick={remove}>Remove</Button>
          <Button variant="primary" className="flex-1" loading={busy} onClick={save}>Save station card</Button>
        </div>
      }
    >
      <div className="stack">
        <p className="helper">Per-machine settings feed next-session rounding and base load. They stay on this device.</p>
        <div className="station-meta">
          <Field label="Gym"><Input value={form.gym} onChange={(e) => setForm((f) => ({ ...f, gym: e.target.value }))} placeholder="Main gym" /></Field>
          <Field label="Machine series / model"><Input value={form.machine_series} onChange={(e) => setForm((f) => ({ ...f, machine_series: e.target.value }))} placeholder="Life Fitness Insignia Series" /></Field>
          <Field label="Lowest achievable load (kg)" helper={exercise.load_type === 'assisted' ? 'Assistance model — lower is harder.' : exercise.load_type === 'bodyweight' ? 'Bodyweight exercise — leave 0.' : 'Starting pin / empty sled / bar weight.'}>
            <Input type="number" inputMode="decimal" step="0.5" min="0" value={form.base_kg} onChange={(e) => setForm((f) => ({ ...f, base_kg: e.target.value }))} />
          </Field>
          <Field label="Load increment (kg)" helper="Smallest stack jump. Blank = exercise default.">
            <Input type="number" inputMode="decimal" step="0.25" min="0.25" value={form.increment_kg} onChange={(e) => setForm((f) => ({ ...f, increment_kg: e.target.value }))} placeholder="auto" />
          </Field>
          <Field label="Seat setting"><Input value={form.seat_setting} onChange={(e) => setForm((f) => ({ ...f, seat_setting: e.target.value }))} placeholder="e.g. seat 4, back pad 2" /></Field>
          <Field label="Pad / roller setting"><Input value={form.pad_setting} onChange={(e) => setForm((f) => ({ ...f, pad_setting: e.target.value }))} placeholder="e.g. thigh pad 3" /></Field>
        </div>
        <Field label="Notes"><Textarea value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} placeholder="Grip width, cable position, quirks…" /></Field>
        <div className="station-card">
          <div className="flex items-center justify-between gap-3">
            <div>
              <div className="text-[13.5px] font-semibold">Pain flag</div>
              <div className="helper">The engine keeps 3 RIR on every set for this machine and never pushes a load increase.</div>
            </div>
            <Toggle on={form.pain_flag} label="Pain flag for this exercise" onChange={(v) => setForm((f) => ({ ...f, pain_flag: v }))} />
          </div>
          {form.pain_flag && (
            <div className="stack mt-3" style={{ gap: 8 }}>
              <Field label="Pain note"><Input value={form.pain_note} onChange={(e) => setForm((f) => ({ ...f, pain_note: e.target.value }))} placeholder="Where and when it hurts; pain-free range…" /></Field>
              <Field label="Preferred swap" helper="Optional. Soma shows a one-tap swap on this exercise.">
                <Select value={form.swap_exercise_id} onChange={(e) => setForm((f) => ({ ...f, swap_exercise_id: e.target.value }))}>
                  <option value="">No swap selected</option>
                  {swapOptions.map((e) => <option key={e.id} value={e.id}>{e.name} · {e.muscle_group}</option>)}
                </Select>
              </Field>
            </div>
          )}
        </div>
      </div>
    </Sheet>
  )
}
