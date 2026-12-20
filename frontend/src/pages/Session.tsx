import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft, Barbell, Check, Clock, Trash, WarningCircle, X,
} from '@phosphor-icons/react'
import { Badge, Button, Card, Empty, Field, Input, PageHeader, Sheet, Skeleton, Textarea } from '../components/ui'
import { useQuickAdd } from '../components/QuickAdd'
import { useFetch } from '../lib/useFetch'
import { del, errorMessage, post } from '../lib/api'
import { fmt, fmt1, muscleLabel } from '../lib/format'
import { useToast } from '../state/AppContext'
import type { PlanExercise, SessionDetail, WorkoutSet } from '../lib/types'

function fmtElapsed(sec: number): string {
  const s = Math.max(0, Math.round(sec))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = s % 60
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${String(ss).padStart(2, '0')}` : `${m}:${String(ss).padStart(2, '0')}`
}

function ExerciseLogger({
  ex, sets, sessionId, active, onChanged, onRest,
}: {
  ex: PlanExercise
  sets: WorkoutSet[]
  sessionId: number
  active: boolean
  onChanged: () => void
  onRest: (sec: number) => void
}) {
  const { toast } = useToast()
  const rec = ex.recommendation
  const workSets = sets.filter((s) => !s.is_warmup)
  const nextIdx = workSets.length
  const target = rec.targets[nextIdx] || rec.targets[rec.targets.length - 1] || {
    set: nextIdx + 1, weight_kg: rec.suggested_weight_kg, reps: ex.rep_min, rir: ex.target_rir,
  }
  const [weight, setWeight] = useState(target.weight_kg != null ? String(target.weight_kg) : '')
  const [reps, setReps] = useState(String(target.reps || ex.rep_min))
  const [rir, setRir] = useState<number>(target.rir ?? ex.target_rir)
  const [busy, setBusy] = useState(false)
  const [showInfo, setShowInfo] = useState(false)

  useEffect(() => {
    setWeight(target.weight_kg != null ? String(target.weight_kg) : '')
    setReps(String(target.reps || ex.rep_min))
    setRir(target.rir ?? ex.target_rir)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nextIdx, rec.suggested_weight_kg])

  async function logSet() {
    const w = parseFloat(weight)
    const r = parseInt(reps)
    if (Number.isNaN(w) || w < 0) { toast('Enter the weight you lifted', 'warn'); return }
    if (!r || r < 1) { toast('Enter reps', 'warn'); return }
    setBusy(true)
    try {
      await post(`/api/workouts/session/${sessionId}/sets`, {
        exercise_id: ex.exercise_id, weight_kg: w, reps: r, rir,
        target_weight: target.weight_kg ?? undefined, target_reps: target.reps ?? undefined,
      })
      toast(`Set ${nextIdx + 1} logged · ${w} kg × ${r}`, 'ok')
      onRest(ex.rest_sec)
      onChanged()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function removeSet(id: number) {
    try {
      await del(`/api/workouts/sets/${id}`)
      toast('Set removed', 'info')
      onChanged()
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  return (
    <Card className="exercise-card">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="font-cond font-bold text-[21px] uppercase tracking-wide leading-tight">{ex.name}</div>
          <div className="helper mt-0.5">{ex.equipment} · {muscleLabel(ex.muscle_group)} · rest {ex.rest_sec}s</div>
        </div>
        <div className="text-right">
          <div className="num font-bold text-[20px] leading-none">
            {rec.suggested_weight_kg != null ? `${rec.suggested_weight_kg} kg` : 'Calibrate'}
          </div>
          <div className="helper">× {ex.rep_min}–{ex.rep_max} · RIR {ex.target_rir}</div>
        </div>
      </div>

      <div className="exercise-card__reason">
        <WarningCircle size={14} className="tone-ember" style={{ flexShrink: 0, marginTop: 2, visibility: 'hidden' }} />
        <span>{rec.reason}</span>
      </div>

      <button type="button" className="btn btn-ghost btn-sm mt-1 px-0" onClick={() => setShowInfo((s) => !s)}>
        {showInfo ? 'Hide setup & cue' : 'Machine setup & technique cue'}
      </button>
      {showInfo && (
        <div className="stack" style={{ gap: 8 }}>
          {ex.machine_setup && <div className="machine-info"><strong>Setup:</strong> {ex.machine_setup}</div>}
          {ex.cue && <div className="machine-info"><strong>Cue:</strong> {ex.cue}</div>}
          {rec.last_session && (
            <div className="helper">Last session ({rec.last_session.date}): {rec.last_session.sets.map((s) => `${s.weight_kg}×${s.reps}@${s.rir}`).join(' · ')}</div>
          )}
        </div>
      )}

      {workSets.length > 0 && (
        <div className="mt-2">
          {workSets.map((s) => (
            <div key={s.id} className="set-row">
              <span className="set-row__num">S{s.set_number}</span>
              <div className="set-row__nums">
                <b>{fmt1(s.weight_kg)} kg</b>
                <span className="dim">×</span>
                <b>{s.reps}</b>
                <span className="text-text2 text-[12px]">@ RIR {s.rir ?? '—'}</span>
                {s.target_weight != null && Math.abs(s.weight_kg - s.target_weight) >= 0.01 && (
                  <Badge tone="info">target {s.target_weight} kg</Badge>
                )}
              </div>
              {active && (
                <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label={`Delete set ${s.set_number}`} onClick={() => removeSet(s.id)}>
                  <Trash size={15} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {active && (
        <div className="set-entry">
          <Field label={`Set ${nextIdx + 1} weight (kg)`} helper={ex.load_type === 'dumbbell' ? 'Per hand' : ex.load_type === 'barbell' ? 'Total bar + plates' : 'Weight stack'}>
            <Input type="number" inputMode="decimal" step={ex.increment_kg} value={weight} onChange={(e) => setWeight(e.target.value)} placeholder="kg" />
          </Field>
          <Field label="Reps" helper={`Target ${target.reps}`}>
            <Input type="number" inputMode="numeric" value={reps} onChange={(e) => setReps(e.target.value)} />
          </Field>
          <div className="rir-row">
            <span className="label" style={{ marginRight: 2 }}>Reps left (RIR)</span>
            {[0, 1, 2, 3, 4].map((n) => (
              <button key={n} type="button" className={`btn btn-sm ${rir === n ? 'btn-primary' : 'btn-secondary'}`}
                style={{ minWidth: 40, minHeight: 38 }} aria-pressed={rir === n} onClick={() => setRir(n)}>
                {n}
              </button>
            ))}
            <Button variant="primary" size="sm" loading={busy} onClick={logSet} className="ml-auto" icon={<Check size={15} weight="bold" />}>
              Log set {nextIdx + 1}
            </Button>
          </div>
        </div>
      )}
    </Card>
  )
}

export default function Session() {
  const { id } = useParams<{ id: string }>()
  const sessionId = Number(id)
  const navigate = useNavigate()
  const { toast } = useToast()
  const { bumpVersion } = useQuickAdd()
  const { data, loading, error, refetch } = useFetch<SessionDetail>(sessionId ? `/api/workouts/session/${sessionId}` : null, [id])
  const [finishOpen, setFinishOpen] = useState(false)
  const [rpe, setRpe] = useState(8)
  const [notes, setNotes] = useState('')
  const [finishing, setFinishing] = useState(false)
  const [now, setNow] = useState(Date.now())
  const [restEnd, setRestEnd] = useState<number | null>(null)

  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(t)
  }, [])

  const detail = data
  const session = detail?.session
  const isActive = session?.status === 'active'
  const elapsed = session ? Math.max(0, (now - Date.parse(session.started_at)) / 1000) : 0
  const restLeft = restEnd ? Math.max(0, Math.ceil((restEnd - now) / 1000)) : 0
  useEffect(() => {
    if (restEnd && restEnd <= now) setRestEnd(null)
  }, [restEnd, now])

  async function finish() {
    if (!detail) return
    setFinishing(true)
    try {
      const res = await post<{ summary: { prs: Array<{ name: string; e1rm: number }>; total_volume_kg: number } }>(`/api/workouts/session/${sessionId}/finish`, { session_rpe: rpe, notes })
      const prs = res.summary.prs || []
      toast(prs.length ? `Session done · ${prs.length} PR${prs.length > 1 ? 's' : ''}: ${prs.map((p) => p.name).join(', ')}` : 'Session logged. Targets updated for next time.', 'ok')
      bumpVersion()
      navigate('/training')
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setFinishing(false)
    }
  }

  async function discard() {
    setFinishing(true)
    try {
      await del(`/api/workouts/session/${sessionId}`)
      toast('Session discarded', 'info')
      bumpVersion()
      navigate('/training')
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setFinishing(false)
    }
  }

  if (loading && !data) {
    return <div className="page"><PageHeader title="Session" sub="Loading…" /><div className="stack"><Skeleton height={110} /><Skeleton height={260} /><Skeleton height={260} /></div></div>
  }
  if (error && !data) return <div className="page"><Empty title="Could not load session">{error}</Empty></div>
  if (!detail || !session) return null

  return (
    <div className="page">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
        <button type="button" className="btn btn-ghost btn-sm px-0" onClick={() => navigate('/training')}>
          <ArrowLeft size={16} /> Training
        </button>
        <div className="flex items-center gap-2">
          {isActive && (
            <>
              <span className="timer-pill" aria-label="Elapsed time"><Clock size={15} style={{ verticalAlign: -2, marginRight: 4 }} />{fmtElapsed(elapsed)}</span>
              <Button variant="primary" size="sm" icon={<Check size={16} weight="bold" />} onClick={() => setFinishOpen(true)}>Finish workout</Button>
            </>
          )}
        </div>
      </div>

      <PageHeader
        kicker="Live session"
        title={session.name}
        sub={`${session.date} · ${detail.exercises.length} exercises · ${detail.working_sets} sets logged · ${fmt(detail.total_volume_kg)} kg volume`}
        actions={isActive ? <Badge tone="ember"><span className="live-dot" /> Live</Badge> : <Badge tone="ok"><Check size={12} weight="bold" /> Completed</Badge>}
      />

      {restLeft > 0 && (
        <div className="session-banner mb-4" style={{ position: 'sticky', top: 60, zIndex: 20 }}>
          <div className="flex items-center gap-2.5">
            <Clock size={18} className="tone-ember" />
            <span className="font-cond font-bold uppercase tracking-wide text-[17px]">Rest {fmtElapsed(restLeft)}</span>
            <span className="helper hidden sm:inline">next set when the timer hits zero</span>
          </div>
          <Button variant="ghost" size="sm" icon={<X size={15} />} onClick={() => setRestEnd(null)}>Skip</Button>
        </div>
      )}

      {!isActive && (
        <div className="card card-tight mb-4 text-[13.5px] text-text2">
          This session is finished. Targets for your next session are recalculated from these sets in Training.
        </div>
      )}

      <div className="stack">
        {detail.exercises.map((ex) => (
          <ExerciseLogger
            key={ex.exercise_id}
            ex={ex}
            sets={detail.sets_by_exercise[String(ex.exercise_id)] || []}
            sessionId={session.id}
            active={isActive}
            onChanged={refetch}
            onRest={(sec) => setRestEnd(Date.now() + sec * 1000)}
          />
        ))}
        {detail.exercises.length === 0 && (
          <Empty title="No exercises in this session">This plan day has no exercises.</Empty>
        )}
      </div>

      <div className="flex flex-wrap gap-2 mt-5 justify-center">
        {isActive && <Button variant="secondary" icon={<Check size={16} />} onClick={() => setFinishOpen(true)}>Finish workout</Button>}
        <Link to="/training"><Button variant="ghost">Back to plan</Button></Link>
      </div>

      <Sheet
        open={finishOpen}
        onClose={() => setFinishOpen(false)}
        title="Finish session"
        footer={
          <div className="flex gap-2 w-full">
            <Button variant="danger" loading={finishing} onClick={discard}>Discard</Button>
            <Button variant="primary" className="flex-1" loading={finishing} onClick={finish} icon={<Check size={17} weight="bold" />}>Save session</Button>
          </div>
        }
      >
        <div className="stack">
          <div className="grid grid-cols-3 gap-2">
            <div className="mini-tile"><div className="overline">Sets</div><div className="mini-tile__value">{detail.working_sets}</div></div>
            <div className="mini-tile"><div className="overline">Volume</div><div className="mini-tile__value">{fmt(detail.total_volume_kg)}<span className="unit">kg</span></div></div>
            <div className="mini-tile"><div className="overline">Time</div><div className="mini-tile__value">{fmt(Math.max(1, elapsed / 60), 0)}<span className="unit">min</span></div></div>
          </div>
          <div className="field">
            <span className="label">Session RPE (how hard was the whole workout?)</span>
            <div className="grid grid-cols-5 gap-1.5 sm:grid-cols-10">
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                <button key={n} type="button" className={`btn btn-sm ${rpe === n ? 'btn-primary' : 'btn-secondary'}`} style={{ minHeight: 40 }}
                  aria-pressed={rpe === n} onClick={() => setRpe(n)}>{n}</button>
              ))}
            </div>
            <span className="helper">7 = solid effort · 8 = hard · 9–10 = near max. Used for ACWR load and readiness.</span>
          </div>
          <Field label="Notes (optional)">
            <Textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Machines, form notes, how it felt…" />
          </Field>
          <p className="helper">Discarding deletes all sets from this session. Saving locks it into history and recomputes next-session targets.</p>
        </div>
      </Sheet>
    </div>
  )
}
