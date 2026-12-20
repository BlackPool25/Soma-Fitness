import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft, Barbell, Check, Clock, Plus, Trash, WarningCircle, X,
} from '@phosphor-icons/react'
import { Badge, Button, Card, Empty, Field, Input, PageHeader, Select, Sheet, Skeleton, Textarea } from '../components/ui'
import StationCardSheet from '../components/StationCardSheet'
import { useDebounced } from '../lib/useFetch'
import { useQuickAdd } from '../components/QuickAdd'
import { useFetch } from '../lib/useFetch'
import { del, errorMessage, post, put } from '../lib/api'
import { fmt, fmt1, muscleLabel } from '../lib/format'
import { useToast } from '../state/AppContext'
import type { PlanExercise, Recommendation, SessionDetail, WorkoutSet } from '../lib/types'

export interface PendingSet { tempId: number; weight_kg: number; reps: number; rir: number | null; is_warmup: boolean }
interface SessionAdd { exercise_id: number; name: string; muscle_group: string; equipment: string }

function loadJSON<T>(key: string, fallback: T): T {
  try { const raw = window.localStorage.getItem(key); return raw ? JSON.parse(raw) as T : fallback } catch { return fallback }
}
function stubRecommendation(reason: string): Recommendation {
  return {
    exercise_id: 0, name: '', action: 'calibrate', confidence: 'low',
    suggested_weight_kg: null, rep_min: 8, rep_max: 12, target_rir: 2, rest_sec: 90,
    targets: [1, 2, 3].map((set) => ({ set, weight_kg: null, reps: 10, rir: 2 })),
    reason, plateau: false, plateau_advice: null,
    trend: { sessions: 0, slope_kg_wk: 0, e1rm_now: 0, change_pct: 0, plateau: false },
    last_session: null,
  }
}
function stubExercise(base: PlanExercise, exerciseId: number, name: string, reason: string): PlanExercise {
  return {
    ...base, exercise_id: exerciseId, name, sets: 3, rep_min: 8, rep_max: 12, target_rir: 2,
    recommendation: { ...stubRecommendation(reason), exercise_id: exerciseId, name },
  }
}

function fmtElapsed(sec: number): string {
  const s = Math.max(0, Math.round(sec))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = s % 60
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${String(ss).padStart(2, '0')}` : `${m}:${String(ss).padStart(2, '0')}`
}

function ExerciseLogger({
  ex, sets, sessionId, active, onChanged, onRest, pendingSets = [], onQueuedSet, onSessionSwap, isSwapped,
}: {
  ex: PlanExercise
  sets: WorkoutSet[]
  sessionId: number
  active: boolean
  onChanged: () => void
  onRest: (sec: number) => void
  pendingSets?: PendingSet[]
  onQueuedSet?: (p: PendingSet) => void
  onSessionSwap?: () => void
  isSwapped?: boolean
}) {
  const { toast } = useToast()
  const rec = ex.recommendation
  const workSets = sets.filter((s) => !s.is_warmup)
  const pendingWork = pendingSets.filter((s) => !s.is_warmup)
  const pendingWarm = pendingSets.filter((s) => s.is_warmup)
  const nextIdx = workSets.length + pendingWork.length
  const target = rec.targets[nextIdx] || rec.targets[rec.targets.length - 1] || {
    set: nextIdx + 1, weight_kg: rec.suggested_weight_kg, reps: ex.rep_min, rir: ex.target_rir,
  }
  const [weight, setWeight] = useState(target.weight_kg != null ? String(target.weight_kg) : '')
  const [reps, setReps] = useState(String(target.reps || ex.rep_min))
  const [rir, setRir] = useState<number>(target.rir ?? ex.target_rir)
  const [busy, setBusy] = useState(false)
  const [showInfo, setShowInfo] = useState(false)
  const [isWarmup, setIsWarmup] = useState(false)
  const [stationOpen, setStationOpen] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [eWeight, setEWeight] = useState('')
  const [eReps, setEReps] = useState('')
  const [eRir, setERir] = useState('')
  const warmupSets = sets.filter((s) => s.is_warmup)

  useEffect(() => {
    setWeight(target.weight_kg != null ? String(target.weight_kg) : '')
    setReps(String(target.reps || ex.rep_min))
    setRir(target.rir ?? ex.target_rir)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nextIdx, rec.suggested_weight_kg])

  async function logSet() {
    const w = parseFloat(weight)
    const r = parseInt(reps)
    if (Number.isNaN(w) || w < 0) { toast(ex.load_type === 'bodyweight' ? 'Enter 0 kg for bodyweight (or added load)' : 'Enter the weight you lifted', 'warn'); return }
    if (!r || r < 1) { toast('Enter reps', 'warn'); return }
    setBusy(true)
    try {
      const res = await post<{ queued?: boolean }>(`/api/workouts/session/${sessionId}/sets`, {
        exercise_id: ex.exercise_id, weight_kg: w, reps: r, rir, is_warmup: isWarmup,
        target_weight: target.weight_kg ?? undefined, target_reps: target.reps ?? undefined,
      })
      if (res?.queued) {
        onQueuedSet?.({ tempId: -Date.now() - Math.floor(Math.random() * 1e6), weight_kg: w, reps: r, rir, is_warmup: isWarmup })
        toast(isWarmup ? `Warm-up queued · ${w} kg × ${r}` : `Set queued · ${w} kg × ${r} — will sync when online`, 'info')
        if (!isWarmup) onRest(ex.rest_sec)
        setIsWarmup(false)
        return
      }
      toast(isWarmup ? `Warm-up logged · ${w} kg × ${r}` : `Set ${nextIdx + 1} logged · ${w} kg × ${r}`, 'ok')
      if (!isWarmup) onRest(ex.rest_sec)
      setIsWarmup(false)
      onChanged()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function swapInPlan() {
    if (!ex.plan_exercise_id || !rec.swap_exercise_id) return
    if (!window.confirm(`Swap ${ex.name} to ${rec.swap_exercise_name} in your saved plan? This changes future sessions.`)) return
    setBusy(true)
    try {
      await put(`/api/workouts/plan/exercises/${ex.plan_exercise_id}`, { exercise_id: rec.swap_exercise_id })
      toast(`Swapped to ${rec.swap_exercise_name || 'the station swap'} in plan`, 'ok')
      onChanged()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  function openEdit(s: WorkoutSet) {
    setEditId(s.id); setEWeight(String(s.weight_kg)); setEReps(String(s.reps)); setERir(s.rir != null ? String(s.rir) : '')
  }

  async function saveEdit() {
    if (editId == null) return
    setBusy(true)
    try {
      await put(`/api/workouts/sets/${editId}`, {
        weight_kg: parseFloat(eWeight), reps: parseInt(eReps), rir: eRir === '' ? null : parseFloat(eRir),
      })
      toast('Set updated', 'ok')
      setEditId(null); onChanged()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBusy(false) }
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
    <Card className={`exercise-card ${rec.pain_flag ? 'pain-flag' : ''}`}>
      <div className="session-ex-head flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="font-cond text-[22px] leading-tight">{ex.name}</div>
          <div className="helper mt-0.5">{ex.equipment} · {muscleLabel(ex.muscle_group)} · rest {ex.rest_sec}s</div>
          <div className="flex flex-wrap gap-1.5 mt-1.5">
            {rec.pain_flag && <Badge tone="bad">Pain flag{rec.pain_note ? ` · ${rec.pain_note}` : ''}</Badge>}
            {rec.swap_exercise_name && <Badge tone="ice">Swap: {rec.swap_exercise_name}</Badge>}
          </div>
        </div>
        <div className="text-right">
          <div className="num font-bold text-[20px] leading-none">
            {rec.suggested_weight_kg != null ? `${rec.suggested_weight_kg} kg` : 'Calibrate'}
          </div>
          <div className="helper">× {ex.rep_min}–{ex.rep_max} · RIR {rec.target_rir}</div>
        </div>
      </div>

      <div className="exercise-card__reason">
        <WarningCircle size={14} className="tone-ice" style={{ flexShrink: 0, marginTop: 2, visibility: 'hidden' }} />
        <span>{rec.reason}</span>
      </div>

      <div className="flex flex-wrap items-center gap-2 mt-1">
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => setShowInfo((s) => !s)}>
          {showInfo ? 'Hide setup & cue' : 'Machine setup & technique cue'}
        </button>
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => setStationOpen(true)}>
          Station card{rec.station?.seat_setting ? ` · ${rec.station.seat_setting}` : ''}
        </button>
        {isSwapped && <Badge tone="ice">Session-only swap</Badge>}
        {active && rec.swap_exercise_id && rec.swap_exercise_name && (
          <>
            <Button variant="secondary" size="sm" loading={busy} onClick={() => onSessionSwap?.()}>Swap to {rec.swap_exercise_name} · this session only</Button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={swapInPlan}>Swap in plan instead</button>
          </>
        )}
      </div>
      {showInfo && (
        <div className="stack" style={{ gap: 8 }}>
          {ex.machine_setup && <div className="machine-info"><strong>Setup:</strong> {ex.machine_setup}</div>}
          {ex.cue && <div className="machine-info"><strong>Cue:</strong> {ex.cue}</div>}
          {rec.station && (rec.station.seat_setting || rec.station.pad_setting || rec.station.notes) && (
            <div className="machine-info">
              <strong>Your station:</strong> {[rec.station.seat_setting && `seat ${rec.station.seat_setting}`, rec.station.pad_setting && `pad ${rec.station.pad_setting}`, rec.station.notes].filter(Boolean).join(' · ')}
            </div>
          )}
          {rec.last_session && (
            <div className="helper">Last session ({rec.last_session.date}): {rec.last_session.sets.map((s) => `${s.weight_kg}×${s.reps}@${s.rir}`).join(' · ')}</div>
          )}
        </div>
      )}

      {warmupSets.length > 0 && (
        <div className="mt-2">
          {warmupSets.map((s) => (
            <div key={s.id} className="set-row">
              <span className="set-row__num">W{s.set_number}</span>
              <div className="set-row__nums">
                <Badge>Warm-up</Badge>
                <b>{fmt1(s.weight_kg)} kg</b>
                <span className="dim">×</span>
                <b>{s.reps}</b>
              </div>
              {active && (
                <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label={`Delete warm-up set ${s.set_number}`} onClick={() => removeSet(s.id)}>
                  <Trash size={15} />
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {(workSets.length > 0 || pendingWork.length > 0) && (
        <div className="mt-2">
          {workSets.map((s) => editId === s.id ? (
            <div key={s.id} className="set-row" style={{ flexWrap: 'wrap', gap: 8 }}>
              <span className="set-row__num">S{s.set_number}</span>
              <Input aria-label="Edit weight kg" type="number" inputMode="decimal" step={ex.increment_kg} value={eWeight} onChange={(e) => setEWeight(e.target.value)} style={{ width: 84 }} />
              <span className="dim">kg ×</span>
              <Input aria-label="Edit reps" type="number" inputMode="numeric" value={eReps} onChange={(e) => setEReps(e.target.value)} style={{ width: 64 }} />
              <span className="dim">@ RIR</span>
              <Input aria-label="Edit RIR" type="number" inputMode="decimal" value={eRir} onChange={(e) => setERir(e.target.value)} style={{ width: 56 }} />
              <Button variant="primary" size="sm" loading={busy} onClick={saveEdit}>Save</Button>
              <Button variant="ghost" size="sm" onClick={() => setEditId(null)}>Cancel</Button>
              <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label={`Delete set ${s.set_number}`} onClick={() => { setEditId(null); void removeSet(s.id) }}>
                <Trash size={15} />
              </button>
            </div>
          ) : (
            <div key={s.id} className="set-row" role={active ? 'button' : undefined} tabIndex={active ? 0 : undefined}
              style={active ? { cursor: 'pointer' } : undefined}
              onClick={() => { if (active) openEdit(s) }}
              onKeyDown={(e) => { if (active && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openEdit(s) } }}>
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
                <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label={`Delete set ${s.set_number}`} onClick={(e) => { e.stopPropagation(); void removeSet(s.id) }}>
                  <Trash size={15} />
                </button>
              )}
            </div>
          ))}
          {pendingWork.map((s, i) => (
            <div key={s.tempId} className="set-row">
              <span className="set-row__num">S{workSets.length + i + 1}</span>
              <div className="set-row__nums">
                <b>{fmt1(s.weight_kg)} kg</b><span className="dim">×</span><b>{s.reps}</b>
                <span className="text-text2 text-[12px]">@ RIR {s.rir ?? '—'}</span>
                <Badge tone="warn">Queued</Badge>
              </div>
            </div>
          ))}
        </div>
      )}
      {pendingWarm.length > 0 && (
        <div className="mt-2">
          {pendingWarm.map((s) => (
            <div key={s.tempId} className="set-row">
              <span className="set-row__num">W</span>
              <div className="set-row__nums"><Badge>Warm-up</Badge><Badge tone="warn">Queued</Badge><b>{fmt1(s.weight_kg)} kg</b><span className="dim">×</span><b>{s.reps}</b></div>
            </div>
          ))}
        </div>
      )}

      {active && (
        <div className="set-entry">
          <Field label={`${isWarmup ? 'Warm-up' : `Set ${nextIdx + 1}`} weight (kg)`} helper={ex.load_type === 'dumbbell' ? 'Per hand' : ex.load_type === 'barbell' ? 'Total bar + plates' : ex.load_type === 'assisted' ? 'Assistance kg (more = easier)' : ex.load_type === 'bodyweight' ? 'Bodyweight = 0 kg' : 'Weight stack'}>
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
            <label className="flex items-center gap-2 text-[12.5px] text-text2 cursor-pointer" style={{ marginRight: 4 }}>
              <input type="checkbox" checked={isWarmup} onChange={(e) => setIsWarmup(e.target.checked)} style={{ accentColor: 'var(--ice)', width: 16, height: 16 }} />
              Warm-up
            </label>
            <Button variant="primary" size="sm" loading={busy} onClick={logSet} className="ml-auto" icon={<Check size={15} weight="bold" />}>
              {isWarmup ? 'Log warm-up' : `Log set ${nextIdx + 1}`}
            </Button>
          </div>
        </div>
      )}

      <StationCardSheet
        open={stationOpen}
        onClose={() => setStationOpen(false)}
        exercise={ex}
        onSaved={onChanged}
      />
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
  const [durationMin, setDurationMin] = useState('')
  const [notes, setNotes] = useState('')
  const [finishing, setFinishing] = useState(false)
  const [now, setNow] = useState(Date.now())
  const restKey = `soma-rest-${sessionId}`
  const [restEnd, setRestEnd] = useState<number | null>(() => {
    try {
      const saved = Number(window.localStorage.getItem(`soma-rest-${sessionId}`))
      return saved && saved > Date.now() ? saved : null
    } catch { return null }
  })
  const [discardConfirm, setDiscardConfirm] = useState(false)
  const [addOpen, setAddOpen] = useState(false)
  const swapsKey = `soma-session-swaps-${sessionId}`
  const addsKey = `soma-session-adds-${sessionId}`
  const [sessionSwaps, setSessionSwaps] = useState<Record<string, number>>(() => (sessionId ? loadJSON(swapsKey, {}) : {}))
  const [sessionAdds, setSessionAdds] = useState<SessionAdd[]>(() => (sessionId ? loadJSON(addsKey, []) : []))
  const [pendingSets, setPendingSets] = useState<Record<number, PendingSet[]>>({})

  useEffect(() => { try { window.localStorage.setItem(swapsKey, JSON.stringify(sessionSwaps)) } catch { /* ignore */ } }, [sessionSwaps, swapsKey])
  useEffect(() => { try { window.localStorage.setItem(addsKey, JSON.stringify(sessionAdds)) } catch { /* ignore */ } }, [sessionAdds, addsKey])
  useEffect(() => {
    const onSynced = () => { setPendingSets({}); refetch() }
    window.addEventListener('soma:synced', onSynced)
    return () => window.removeEventListener('soma:synced', onSynced)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refetch])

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
    if (restEnd && restEnd <= now) {
      setRestEnd(null)
      try { window.localStorage.removeItem(restKey) } catch { /* ignore */ }
      try { navigator.vibrate?.([300, 100, 300]) } catch { /* ignore */ }
      try {
        const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
        if (Ctx) {
          const ctx = new Ctx()
          const osc = ctx.createOscillator(); const gain = ctx.createGain()
          osc.frequency.value = 880; gain.gain.value = 0.12
          osc.connect(gain); gain.connect(ctx.destination)
          osc.start(); osc.stop(ctx.currentTime + 0.35)
          osc.onended = () => { void ctx.close() }
        }
      } catch { /* ignore */ }
    }
  }, [restEnd, now, restKey])

  function startRest(sec: number) {
    const end = Date.now() + sec * 1000
    setRestEnd(end)
    try { window.localStorage.setItem(restKey, String(end)) } catch { /* ignore */ }
  }

  function skipRest() {
    setRestEnd(null)
    try { window.localStorage.removeItem(restKey) } catch { /* ignore */ }
  }

  async function finish() {
    if (!detail) return
    setFinishing(true)
    try {
      const dmin = parseFloat(durationMin)
      const res = await post<{ summary: { prs: Array<{ name: string; e1rm: number }>; total_volume_kg: number } }>(`/api/workouts/session/${sessionId}/finish`, { session_rpe: rpe, notes, ...(Number.isFinite(dmin) && dmin >= 1 ? { duration_min: Math.min(600, dmin) } : {}) })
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

  const baseExercise = detail.exercises[0]
  const displayExercises: PlanExercise[] = []
  for (const ex of detail.exercises) {
    const swapId = ex.plan_exercise_id != null ? sessionSwaps[String(ex.plan_exercise_id)] : undefined
    if (swapId && swapId !== ex.exercise_id) {
      const swapName = ex.recommendation.swap_exercise_id === swapId ? (ex.recommendation.swap_exercise_name || `Exercise ${swapId}`) : (sessionAdds.find((a) => a.exercise_id === swapId)?.name || `Exercise ${swapId}`)
      displayExercises.push(stubExercise(ex, swapId, swapName, `Session-only swap for ${ex.name} — defaults 3 × 8–12 @ RIR 2. Sets log against ${swapName}.`))
    } else {
      displayExercises.push(ex)
    }
  }
  if (baseExercise) {
    for (const add of sessionAdds) {
      if (!displayExercises.some((e) => e.exercise_id === add.exercise_id)) {
        displayExercises.push(stubExercise({ ...baseExercise, name: add.name, muscle_group: add.muscle_group, equipment: add.equipment }, add.exercise_id, add.name, 'Added for this session only — defaults 3 × 8–12 @ RIR 2.'))
      }
    }
    for (const [exIdStr, sets] of Object.entries(detail.sets_by_exercise)) {
      const exId = Number(exIdStr)
      if (!displayExercises.some((e) => e.exercise_id === exId)) {
        const nm = sets[0]?.exercise_name || `Exercise ${exId}`
        displayExercises.push(stubExercise(baseExercise, exId, nm, 'Logged in this session.'))
      }
    }
  }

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
              <Button variant="primary" size="sm" icon={<Check size={16} weight="bold" />} onClick={() => { setDiscardConfirm(false); setFinishOpen(true) }}>Finish workout</Button>
            </>
          )}
        </div>
      </div>

      <PageHeader
        kicker="Live session"
        title={session.name}
        sub={`${session.date} · ${detail.exercises.length} exercises · ${detail.working_sets} sets logged · ${fmt(detail.total_volume_kg)} kg volume`}
        actions={isActive ? <Badge tone="ice"><span className="live-dot" /> Live</Badge> : <Badge tone="ok"><Check size={12} weight="bold" /> Completed</Badge>}
      />

      {restLeft > 0 && (
        <div className="session-banner mb-4" style={{ position: 'sticky', top: 60, zIndex: 20 }}>
          <div className="flex items-center gap-2.5">
            <Clock size={18} className="tone-ice" />
            <span className="font-cond font-bold uppercase tracking-wide text-[17px]">Rest {fmtElapsed(restLeft)}</span>
            <span className="helper hidden sm:inline">next set when the timer hits zero</span>
          </div>
          <Button variant="ghost" size="sm" icon={<X size={15} />} onClick={skipRest}>Skip</Button>
        </div>
      )}

      {!isActive && (
        <div className="card card-tight mb-4 text-[13.5px] text-text2">
          This session is finished. Targets for your next session are recalculated from these sets in Training.
        </div>
      )}

      <div className="stack">
        {displayExercises.map((ex) => {
          const orig = detail.exercises.find((e) => e.plan_exercise_id != null && sessionSwaps[String(e.plan_exercise_id)] === ex.exercise_id)
          return (
            <ExerciseLogger
              key={ex.exercise_id}
              ex={ex}
              sets={detail.sets_by_exercise[String(ex.exercise_id)] || []}
              sessionId={session.id}
              active={isActive}
              onChanged={refetch}
              onRest={startRest}
              pendingSets={pendingSets[ex.exercise_id] || []}
              onQueuedSet={(p) => setPendingSets((m) => ({ ...m, [ex.exercise_id]: [...(m[ex.exercise_id] || []), p] }))}
              isSwapped={!!orig}
              onSessionSwap={() => {
                if (orig?.plan_exercise_id != null && orig.recommendation.swap_exercise_id) {
                  setSessionSwaps((m) => ({ ...m, [String(orig.plan_exercise_id)]: orig.recommendation.swap_exercise_id! }))
                  toast(`Swapped to ${orig.recommendation.swap_exercise_name} for this session only`, 'ok')
                }
              }}
            />
          )
        })}
        {displayExercises.length === 0 && (
          <Empty title="No exercises in this session">This plan day has no exercises.</Empty>
        )}
      </div>

      <div className="flex flex-wrap gap-2 mt-5 justify-center">
        {isActive && <Button variant="secondary" icon={<Plus size={16} />} onClick={() => setAddOpen(true)}>Add exercise</Button>}
        {isActive && <Button variant="secondary" icon={<Check size={16} />} onClick={() => { setDiscardConfirm(false); setFinishOpen(true) }}>Finish workout</Button>}
        <Button variant="ghost" onClick={() => navigate('/training')}>Back to plan</Button>
      </div>

      <AddExerciseSheet
        open={addOpen}
        onClose={() => setAddOpen(false)}
        existingIds={displayExercises.map((e) => e.exercise_id)}
        onAddLocal={(add) => {
          setSessionAdds((a) => a.some((x) => x.exercise_id === add.exercise_id) ? a : [...a, add])
          toast(`${add.name} added — this session only`, 'ok')
        }}
      />

      <Sheet
        open={finishOpen}
        onClose={() => setFinishOpen(false)}
        title="Finish session"
        footer={
          <div className="flex gap-2 w-full">
            <Button variant="danger" loading={finishing} onClick={() => { if (discardConfirm) void discard(); else setDiscardConfirm(true) }}>
              {discardConfirm ? 'Tap again to discard' : 'Discard'}
            </Button>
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
          <Field label="Duration (minutes)">
            <Input type="number" inputMode="numeric" min={1} max={600} placeholder={String(Math.max(1, Math.round(elapsed / 60)))} value={durationMin} onChange={(e) => setDurationMin(e.target.value)} />
            <span className="helper">Blank = auto from start time ({fmt(Math.max(1, elapsed / 60), 0)} min elapsed). Adjust if you paused or forgot to finish.</span>
          </Field>
          <Field label="Notes (optional)">
            <Textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Machines, form notes, how it felt…" />
          </Field>
          <p className="helper">Discarding deletes all sets from this session. Saving locks it into history and recomputes next-session targets.</p>
        </div>
      </Sheet>
    </div>
  )
}


function AddExerciseSheet({ open, onClose, existingIds, onAddLocal }: {
  open: boolean; onClose: () => void; existingIds: number[]; onAddLocal: (add: SessionAdd) => void
}) {
  const { toast } = useToast()
  const { data } = useFetch<{ exercises: Array<{ id: number; name: string; muscle_group: string; equipment: string }> }>(open ? '/api/workouts/exercises' : null, [open])
  const [query, setQuery] = useState('')
  const debounced = useDebounced(query, 150)
  const [pick, setPick] = useState('')
  const [busy, setBusy] = useState(false)
  const filtered = (data?.exercises || []).filter((e) => {
    const q = debounced.trim().toLowerCase()
    if (!q) return true
    return `${e.name} ${e.muscle_group} ${e.equipment}`.toLowerCase().includes(q)
  })

  function add() {
    if (!pick) { toast('Pick an exercise first', 'warn'); return }
    const found = (data?.exercises || []).find((e) => e.id === Number(pick))
    if (!found) { toast('Pick an exercise first', 'warn'); return }
    setBusy(true)
    try {
      onAddLocal({ exercise_id: found.id, name: found.name, muscle_group: found.muscle_group, equipment: found.equipment })
      setPick(''); setQuery('')
      onClose()
    } finally { setBusy(false) }
  }

  return (
    <Sheet
      open={open}
      onClose={onClose}
      title="Add exercise to session"
      footer={<Button variant="primary" block loading={busy} onClick={add} icon={<Plus size={16} />}>Add to this session</Button>}
    >
      <div className="stack">
        <p className="helper">This session only — your saved plan is not changed.</p>
        <Field label="Search library"><Input placeholder="Search name, muscle or machine…" value={query} onChange={(e) => setQuery(e.target.value)} /></Field>
        <Field label="Exercise">
          <Select value={pick} onChange={(e) => setPick(e.target.value)}>
            <option value="">Choose an exercise…</option>
            {filtered.map((e) => (
              <option key={e.id} value={e.id} disabled={existingIds.includes(e.id)}>
                {e.name} · {muscleLabel(e.muscle_group)}{existingIds.includes(e.id) ? ' (already in plan)' : ''}
              </option>
            ))}
          </Select>
        </Field>
        <p className="helper">Adds the movement to this session only (not your saved plan) with 3 × 8–12 @ RIR 2, rest 90 s.</p>
      </div>
    </Sheet>
  )
}
