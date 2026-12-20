import { useEffect, useMemo, useState } from 'react'
import { PencilSimple, Plus, Trash } from '@phosphor-icons/react'
import { Button, Field, Input, Select, Sheet, Textarea } from './ui'
import { useFetch } from '../lib/useFetch'
import { del, errorMessage, post, put } from '../lib/api'
import { useToast } from '../state/AppContext'
import { muscleLabel } from '../lib/format'
import NewExerciseForm from './NewExerciseForm'
import type { PlanDay, PlanExercise } from '../lib/types'

interface LibExercise { id: number; name: string; muscle_group: string; equipment: string; load_type: string; is_compound: number }
interface EditState { sets: string; rep_min: string; rep_max: string; target_rir: string; rest_sec: string; notes: string; exercise_id: string }

function stateFrom(ex: PlanExercise): EditState {
  return {
    sets: String(ex.sets), rep_min: String(ex.rep_min), rep_max: String(ex.rep_max),
    target_rir: String(ex.target_rir), rest_sec: String(ex.rest_sec), notes: ex.notes || '',
    exercise_id: String(ex.exercise_id),
  }
}

export default function PlanEditorSheet({ open, onClose, day, onSaved }: {
  open: boolean; onClose: () => void; day: PlanDay | null; onSaved: () => void
}) {
  const { toast } = useToast()
  const libQ = useFetch<{ exercises: LibExercise[] }>(open ? '/api/workouts/exercises' : null, [open])
  const [editingId, setEditingId] = useState<number | null>(null)
  const [form, setForm] = useState<EditState | null>(null)
  const [addId, setAddId] = useState('')
  const [addQuery, setAddQuery] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!open) { setEditingId(null); setForm(null); setAddId(''); setAddQuery('') }
  }, [open])

  const library = libQ.data?.exercises || []
  const addOptions = useMemo(() => {
    const q = addQuery.trim().toLowerCase()
    return library.filter((e) => !q || `${e.name} ${e.muscle_group} ${e.equipment}`.toLowerCase().includes(q))
  }, [library, addQuery])

  function edit(ex: PlanExercise) {
    setEditingId(ex.plan_exercise_id)
    setForm(stateFrom(ex))
  }

  async function save() {
    if (!editingId || !form) return
    setBusy(true)
    try {
      await put(`/api/workouts/plan/exercises/${editingId}`, {
        exercise_id: Number(form.exercise_id), sets: parseInt(form.sets) || 3,
        rep_min: parseInt(form.rep_min) || 8, rep_max: parseInt(form.rep_max) || 12,
        target_rir: parseFloat(form.target_rir) || 2, rest_sec: parseInt(form.rest_sec) || 90,
        notes: form.notes,
      })
      toast('Plan exercise updated', 'ok')
      setEditingId(null); setForm(null)
      onSaved()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(false) }
  }

  async function remove(ex: PlanExercise) {
    if (!ex.plan_exercise_id) return
    setBusy(true)
    try {
      await del(`/api/workouts/plan/exercises/${ex.plan_exercise_id}`)
      toast(`${ex.name} removed from plan`, 'info')
      if (editingId === ex.plan_exercise_id) { setEditingId(null); setForm(null) }
      onSaved()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(false) }
  }

  async function add() {
    if (!day || !addId) { toast('Pick an exercise to add', 'warn'); return }
    setBusy(true)
    try {
      await post(`/api/workouts/plan/days/${day.id}/exercises`, {
        exercise_id: Number(addId), sets: 3, rep_min: 8, rep_max: 12, target_rir: 2, rest_sec: 90, notes: '',
      })
      toast('Exercise added to plan day', 'ok')
      setAddId(''); setAddQuery('')
      onSaved()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(false) }
  }

  if (!day) return null
  return (
    <Sheet open={open} onClose={onClose} title={`Edit plan · ${day.name}`} wide>
      <div className="stack">
        <p className="helper" style={{ marginTop: -4 }}>Edit sets, reps, RIR, rest, notes or swap the movement. Changes update today's session targets and your saved plan. Logged history stays intact.</p>
        <div className="list">
          {day.exercises.map((ex) => {
            const isEditing = editingId === ex.plan_exercise_id
            return (
              <div key={`${ex.plan_exercise_id ?? ex.exercise_id}`} className="card card-tight">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-[14px] font-semibold">{ex.name}</div>
                    <div className="helper">{muscleLabel(ex.muscle_group)} · {ex.sets} × {ex.rep_min}–{ex.rep_max} · RIR {ex.target_rir} · rest {ex.rest_sec}s</div>
                    {ex.notes && <div className="helper mt-1">{ex.notes}</div>}
                  </div>
                  <div className="flex gap-1">
                    <Button variant="ghost" size="sm" icon={<PencilSimple size={15} />} aria-label={`Edit ${ex.name}`} onClick={() => (isEditing ? setEditingId(null) : edit(ex))} />
                    <Button variant="ghost" size="sm" icon={<Trash size={15} />} aria-label={`Remove ${ex.name}`} disabled={busy || !ex.plan_exercise_id} onClick={() => remove(ex)} />
                  </div>
                </div>
                {isEditing && form && (
                  <div className="stack mt-3" style={{ gap: 10 }}>
                    <Field label="Exercise / swap">
                      <Select value={form.exercise_id} onChange={(e) => setForm((f) => f && ({ ...f, exercise_id: e.target.value }))}>
                        {library.map((e) => <option key={e.id} value={e.id}>{e.name} · {muscleLabel(e.muscle_group)}</option>)}
                      </Select>
                    </Field>
                    <div className="form-grid">
                      <Field label="Sets"><Input type="number" inputMode="numeric" min="1" max="10" value={form.sets} onChange={(e) => setForm((f) => f && ({ ...f, sets: e.target.value }))} /></Field>
                      <Field label="Rest (sec)"><Input type="number" inputMode="numeric" min="15" max="600" value={form.rest_sec} onChange={(e) => setForm((f) => f && ({ ...f, rest_sec: e.target.value }))} /></Field>
                      <Field label="Rep min"><Input type="number" inputMode="numeric" value={form.rep_min} onChange={(e) => setForm((f) => f && ({ ...f, rep_min: e.target.value }))} /></Field>
                      <Field label="Rep max"><Input type="number" inputMode="numeric" value={form.rep_max} onChange={(e) => setForm((f) => f && ({ ...f, rep_max: e.target.value }))} /></Field>
                      <Field label="Target RIR"><Input type="number" inputMode="decimal" step="0.5" min="0" max="5" value={form.target_rir} onChange={(e) => setForm((f) => f && ({ ...f, target_rir: e.target.value }))} /></Field>
                    </div>
                    <Field label="Notes / cue"><Textarea value={form.notes} onChange={(e) => setForm((f) => f && ({ ...f, notes: e.target.value }))} placeholder="Cue, seat setting, swap note…" /></Field>
                    <div className="flex gap-2">
                      <Button variant="secondary" size="sm" onClick={() => { setEditingId(null); setForm(null) }}>Cancel</Button>
                      <Button variant="primary" size="sm" loading={busy} onClick={save}>Save exercise</Button>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
          {day.exercises.length === 0 && <div className="helper">No exercises on this day yet.</div>}
        </div>

        <div className="divider" />
        <div className="card card-warm">
          <div className="card-title mb-2">Add an exercise</div>
          <div className="form-grid">
            <Field label="Search library" className="span-2"><Input placeholder="Search name, muscle or machine…" value={addQuery} onChange={(e) => setAddQuery(e.target.value)} /></Field>
            <Field label="Exercise" className="span-2">
              <Select value={addId} onChange={(e) => setAddId(e.target.value)}>
                <option value="">Choose an exercise…</option>
                {addOptions.map((e) => {
                  const onDay = day.exercises.some((x) => x.exercise_id === e.id)
                  return <option key={e.id} value={e.id} disabled={onDay}>{e.name} · {muscleLabel(e.muscle_group)}{onDay ? ' (already on this day)' : ''}</option>
                })}
              </Select>
            </Field>
          </div>
          <div className="flex items-center justify-between gap-2 mt-3">
            <span className="helper">Defaults to 3 × 8–12 @ RIR 2, rest 90s. Edit after adding.</span>
            <Button variant="primary" size="sm" icon={<Plus size={15} />} loading={busy} disabled={!addId || day.exercises.some((x) => x.exercise_id === Number(addId))} onClick={add}>Add exercise</Button>
          </div>
        </div>
        <NewExerciseForm onCreated={() => libQ.refetch()} />
      </div>
    </Sheet>
  )
}
