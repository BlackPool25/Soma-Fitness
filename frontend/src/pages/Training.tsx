import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowRight, Barbell, CaretDown, Check, Clock, Lightning, PencilSimple, Plus, Trophy, WarningCircle,
} from '@phosphor-icons/react'
import ExerciseDetailSheet, { actionLabel, actionTone, targetText } from '../components/ExerciseDetail'
import PlanEditorSheet from '../components/PlanEditorSheet'
import NewExerciseForm from '../components/NewExerciseForm'
import StationCardSheet from '../components/StationCardSheet'
import { BarChart } from '../components/charts'
import {
  Badge, Button, Card, Chip, Empty, Field, Input, PageHeader, ProgressBar, Sheet, Skeleton,
} from '../components/ui'
import { useQuickAdd } from '../components/QuickAdd'
import { useFetch } from '../lib/useFetch'
import { errorMessage, post, put, todayISO } from '../lib/api'
import { WEEKDAYS, dateLabel, fmt, fmt1, minutesToHm, muscleLabel, shortDay } from '../lib/format'
import { useToast } from '../state/AppContext'
import type { PlanDay, PlanExercise, ProgramStatus } from '../lib/types'

interface PlanResp {
  date: string
  weekday: number
  days: PlanDay[]
  active_session: { id: number; name: string; date: string; plan_day_id: number | null } | null
}

interface StatsResp {
  sessions_total: number
  sessions_in_range: number
  week_sessions: number
  target_sessions: number
  total_volume_kg: number
  avg_duration_min: number | null
  streak_weeks: number
  weekly_volume: Array<{ week: string; volume: number }>
  volume_by_muscle_week: Record<string, number>
  exercises: Array<{
    exercise_id: number; name: string; muscle_group: string; e1rm_now: number; e1rm_best: number
    slope_kg_wk: number; change_pct: number; sessions: number; plateau: boolean; last_date: string
  }>
  session_dates: string[]
}

interface HistoryResp {
  sessions: Array<{ id: number; date: string; name: string; duration_min: number | null; session_rpe: number | null; working_sets: number; total_volume_kg: number; exercise_names: string[] }>
}

export default function Training() {
  const { toast } = useToast()
  const { version, bumpVersion } = useQuickAdd()
  const navigate = useNavigate()
  const today = todayISO()
  const planQ = useFetch<PlanResp>(`/api/workouts/plan?date=${today}`, [version])
  const statsQ = useFetch<StatsResp>('/api/workouts/stats?days=90', [version])
  const histQ = useFetch<HistoryResp>('/api/workouts/history?limit=5', [version])
  const progQ = useFetch<ProgramStatus>(`/api/program?date=${today}`, [version])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [detailId, setDetailId] = useState<number | null>(null)
  const [starting, setStarting] = useState(false)
  const [libraryOpen, setLibraryOpen] = useState(false)
  const [libQuery, setLibQuery] = useState('')
  const [libMuscle, setLibMuscle] = useState('all')
  const [planEditorOpen, setPlanEditorOpen] = useState(false)
  const [progOpen, setProgOpen] = useState(false)
  const [progForm, setProgForm] = useState({ start_date: today, block_weeks: '12' })
  const [stationExercise, setStationExercise] = useState<{ exercise_id: number; name: string; equipment?: string; load_type?: string } | null>(null)
  const libQ = useFetch<{ exercises: Array<{ id: number; name: string; muscle_group: string; equipment: string; load_type: string; machine_setup: string; is_compound: number }> }>(
    libraryOpen ? '/api/workouts/exercises' : null,
  )

  const filteredLibrary = useMemo(() => {
    const q = libQuery.trim().toLowerCase()
    return (libQ.data?.exercises || []).filter((ex) => {
      if (libMuscle !== 'all' && ex.muscle_group !== libMuscle) return false
      if (q && !(`${ex.name} ${ex.equipment} ${ex.muscle_group}`.toLowerCase().includes(q))) return false
      return true
    })
  }, [libQ.data, libQuery, libMuscle])

  const plan = planQ.data
  const stats = statsQ.data
  const program = progQ.data && progQ.data.name ? progQ.data : null

  useEffect(() => {
    if (plan && selectedId == null) {
      const wd = new Date().getDay()
      const todayIdx = (wd + 6) % 7
      const todayDay = plan.days.find((d) => d.weekday === todayIdx)
      setSelectedId(todayDay?.id ?? plan.days[0]?.id ?? null)
    }
  }, [plan, selectedId])

  const selected = useMemo(() => plan?.days.find((d) => d.id === selectedId) || null, [plan, selectedId])
  const todayIdx = (new Date().getDay() + 6) % 7

  async function startDay(day: PlanDay) {
    setStarting(true)
    try {
      const res = await post<{ session: { id: number } }>('/api/workouts/start', { plan_day_id: day.id, date: today })
      bumpVersion()
      navigate(`/session/${res.session.id}`)
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setStarting(false)
    }
  }

  async function saveProgram() {
    setStarting(true)
    try {
      await put('/api/program', { start_date: progForm.start_date, block_weeks: parseInt(progForm.block_weeks) || 12 })
      toast('Block settings updated', 'ok')
      setProgOpen(false)
      progQ.refetch(); bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setStarting(false)
    }
  }

  const volumeData = useMemo(() => (stats?.weekly_volume || []).slice(-10).map((w, i, arr) => ({
    label: dateLabel(w.week, { day: 'numeric', month: 'short' }),
    value: w.volume,
    highlight: i === arr.length - 1,
  })), [stats])
  const muscleEntries = useMemo(() => Object.entries(stats?.volume_by_muscle_week || {}).sort((a, b) => b[1] - a[1]), [stats])
  const muscleMax = Math.max(1, ...muscleEntries.map(([, v]) => v))

  const machineGuides = useMemo(() => {
    const seen = new Set<string>()
    const out: Array<{ exercise_id: number; name: string; setup: string; equipment: string; load_type: string }> = []
    for (const d of plan?.days || []) {
      for (const ex of d.exercises) {
        if ((ex.equipment || '').toLowerCase().includes('life fitness') && ex.machine_setup && !seen.has(ex.name)) {
          seen.add(ex.name)
          out.push({ exercise_id: ex.exercise_id, name: ex.name, setup: ex.machine_setup, equipment: ex.equipment, load_type: ex.load_type })
        }
      }
    }
    return out
  }, [plan])

  if (!plan && planQ.loading) {
    return <div className="page"><PageHeader title="Training" sub="Loading plan…" /><div className="stack"><Skeleton height={110} /><Skeleton height={300} /></div></div>
  }
  if (planQ.error && !plan) {
    return <div className="page"><PageHeader title="Training" /><Empty title="Could not load plan">{planQ.error}</Empty></div>
  }
  if (!plan) return null

  return (
    <div className="page">
      <PageHeader
        kicker="Program + session"
        title="Training"
        sub="5-day muscle-first split · Life Fitness equipment · RIR autoregulation"
        actions={
          <>
            <Button variant="secondary" icon={<Barbell size={16} />} onClick={() => setLibraryOpen(true)}>Library</Button>
            {plan.active_session ? (
              <Button variant="primary" icon={<ArrowRight size={16} weight="bold" />} onClick={() => navigate(`/session/${plan.active_session!.id}`)}>
                Resume {plan.active_session.name}
              </Button>
            ) : stats ? (
              <Badge tone="ice">{stats.week_sessions}/{stats.target_sessions} sessions this week</Badge>
            ) : null}
          </>
        }
      />

      <div className="stack">
        {plan.active_session && (
          <div className="session-banner">
            <div className="flex items-center gap-2.5">
              <span className="live-dot" />
              <div>
                <div className="text-[13.5px] font-semibold">{plan.active_session.name} is in progress</div>
                <div className="helper">Started {plan.active_session.date}. Finish or discard it before starting another.</div>
              </div>
            </div>
            <Button variant="primary" size="sm" onClick={() => navigate(`/session/${plan.active_session!.id}`)}>Resume</Button>
          </div>
        )}

        {program && (
          <Card className={program.is_deload || program.is_diet_break_week ? 'card-hot' : ''}>
            <div className="card-head">
              <div>
                <div className="overline">Block started {program.start_date}</div>
                <div className="card-title">{program.name} · Week {program.week}{program.week <= program.block_weeks ? ` of ${program.block_weeks}` : ' (grow phase)'}</div>
              </div>
              <div className="flex flex-wrap items-center justify-end gap-2">
                <Badge tone="ice">{program.phase.label}</Badge>
                {program.is_deload && <Badge tone="warn">Deload week · 2 sets, −20% load</Badge>}
                {program.is_diet_break_week && <Badge tone="info">Diet break week</Badge>}
                <Button variant="secondary" size="sm" icon={<PencilSimple size={14} />} onClick={() => { setProgForm({ start_date: program.start_date, block_weeks: String(program.block_weeks) }); setProgOpen(true) }}>Block settings</Button>
              </div>
            </div>
            <ProgressBar value={program.progress_pct} color="var(--ice)" height={7} />
            <div className="helper mt-1.5">
              {program.week <= program.block_weeks
                ? `Week ${program.week} of ${program.block_weeks} · day ${program.day_in_week} · ${program.block_weeks - program.week} week${program.block_weeks - program.week === 1 ? '' : 's'} left in this block`
                : `Grow phase · week ${program.week - program.block_weeks} after the 12-week block`}
            </div>
            <div className="mt-2">
              {program.guidance.map((g, i) => (
                <div className="list-row" style={{ padding: '7px 0', alignItems: 'flex-start' }} key={i}>
                  <span className="insight__dot" style={{ background: 'var(--ice)', marginTop: 6 }} />
                  <div className="flex-1 text-[13px] text-text2">{g}</div>
                </div>
              ))}
            </div>
            <details className="machine-info" style={{ marginTop: 4, padding: 0 }}>
              <summary className="cursor-pointer px-3 py-2.5 font-semibold text-text text-[13.5px] flex items-center justify-between list-none">
                Block map (weeks 1–28) &amp; playbook — plateau rule, exam week, travel, glow-up
                <CaretDown size={15} className="text-text3" />
              </summary>
              <div className="px-3 pb-3 text-text2 text-[12.5px] leading-relaxed">
                <div className="flex flex-col gap-2 mb-3">
                  {program.phases.map((ph) => (
                    <div key={ph.key} style={{ opacity: ph.key === program.phase.key ? 1 : 0.82 }}>
                      <div className="font-cond font-bold uppercase tracking-wide text-text text-[13px]">
                        {ph.week_start === ph.week_end ? `Week ${ph.week_start}` : `Weeks ${ph.week_start}–${ph.week_end}`} · {ph.label}
                        {ph.key === program.phase.key ? ' · you are here' : ''}
                      </div>
                      <div>{ph.training}</div>
                      <div>{ph.food_cardio}</div>
                      <div className="dim">Checkpoint: {ph.checkpoint}</div>
                    </div>
                  ))}
                </div>
                <div className="border-t border-line pt-2 flex flex-col gap-2">
                  {program.protocols.map((pr) => (
                    <div key={pr.title}>
                      <div className="font-semibold text-text">{pr.title}</div>
                      <div>{pr.body}</div>
                    </div>
                  ))}
                </div>
              </div>
            </details>
          </Card>
        )}

        <div className="day-tabs" role="tablist" aria-label="Training days">
          {plan.days.map((d) => (
            <button
              key={d.id} type="button" role="tab" aria-selected={selectedId === d.id}
              className={`day-tab ${selectedId === d.id ? 'active' : ''} ${d.rest ? 'rest' : ''}`}
              onClick={() => setSelectedId(d.id)}
            >
              <div className="day-tab__wd flex items-center gap-1.5">
                {WEEKDAYS[d.weekday]}
                {d.weekday === todayIdx && <span style={{ width: 5, height: 5, borderRadius: 99, background: 'var(--ice)', display: 'inline-block' }} />}
              </div>
              <div className="day-tab__name">{d.rest ? 'Rest' : d.name}</div>
            </button>
          ))}
        </div>

        {selected && (
          <Card className={selected.rest ? '' : 'card-feature'}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="overline">{WEEKDAYS[selected.weekday]} · {selected.rest ? 'Recovery' : `${selected.exercises.length} exercises`}</div>
                <div className="font-cond font-bold uppercase text-[32px] leading-none tracking-wide mt-1">{selected.name}</div>
                <div className="helper mt-1.5">{selected.focus}</div>
              </div>
              {!selected.rest && (
                <div className="flex flex-wrap gap-2">
                  <Button variant="secondary" icon={<PencilSimple size={16} />} onClick={() => setPlanEditorOpen(true)}>Edit plan</Button>
                  {plan.active_session ? (
                    <Button variant="secondary" icon={<ArrowRight size={16} />} onClick={() => navigate(`/session/${plan.active_session!.id}`)}>Resume active</Button>
                  ) : (
                    <Button variant="primary" loading={starting} icon={<Barbell size={17} />} onClick={() => startDay(selected)}>
                      Start {selected.name}
                    </Button>
                  )}
                </div>
              )}
            </div>

            {selected.rest ? (
              <div className="mt-4 p-4 rounded-xl border border-line bg-field text-[13.5px] text-text2 leading-relaxed">
                No lifting today. Hit 8–10k steps, do 5–10 minutes of mobility or posture work, keep protein at target, and sleep 7+ hours. Recovery is where muscle is built.
              </div>
            ) : (
              <div className="mt-4" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {selected.exercises.map((ex: PlanExercise, i: number) => {
                  const rec = ex.recommendation
                  return (
                    <button key={`${ex.plan_exercise_id ?? ex.exercise_id}`} type="button" className={`card card-hover exercise-card text-left w-full ${rec.pain_flag ? 'pain-flag' : ''}`} onClick={() => setDetailId(ex.exercise_id)}>
                      <div className="exercise-card__top">
                        <div className="exercise-card__index">{String(i + 1).padStart(2, '0')}</div>
                        <div className="flex-1 min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="exercise-card__name">{ex.name}</span>
                            <Badge tone={actionTone(rec.action)}>{actionLabel(rec.action)}</Badge>
                            {rec.plateau && <Badge tone="warn">Plateau</Badge>}
                            {rec.pain_flag && <Badge tone="bad">Pain flag</Badge>}
                            {rec.swap_exercise_name && <Badge tone="ice">Swap: {rec.swap_exercise_name}</Badge>}
                          </div>
                          <div className="exercise-card__meta">{ex.equipment} · {muscleLabel(ex.muscle_group)} · {ex.sets} × {ex.rep_min}–{ex.rep_max}{ex.notes ? ` · ${ex.notes}` : ''}</div>
                        </div>
                        <div className="exercise-card__target">{targetText(ex)}</div>
                      </div>
                      <div className="exercise-card__reason">
                        <Lightning size={14} className="tone-ice" style={{ flexShrink: 0, marginTop: 2 }} />
                        <span>{rec.reason}</span>
                      </div>
                    </button>
                  )
                })}
                <p className="helper mt-1">Tap any exercise for technique cue, machine setup, history and plateau diagnostics. Weights are per-hand for dumbbells and total for bars/machines; rounding uses each station's smallest increment.</p>
              </div>
            )}
          </Card>
        )}

        {/* Machine settings */}
        {machineGuides.length > 0 && (
          <Card className="card-quiet">
            <div className="card-head">
              <div>
                <div className="card-title">Life Fitness station setup</div>
                <div className="helper">Seat heights, pads and pivot points — edit a Station Card to save your own settings, increments and pain flags.</div>
              </div>
            </div>
            <div className="grid gap-2">
              {machineGuides.map((m) => (
                <details key={m.name} className="machine-info" style={{ marginTop: 0, padding: 0 }}>
                  <summary className="cursor-pointer px-3 py-2.5 font-semibold text-text text-[13.5px] flex items-center justify-between list-none">
                    {m.name}
                    <CaretDown size={15} className="text-text3" />
                  </summary>
                  <div className="px-3 pb-3 text-text2 text-[12.5px] leading-relaxed">
                    <div>{m.setup}</div>
                    <Button variant="secondary" size="sm" className="mt-2" onClick={() => setStationExercise({ exercise_id: m.exercise_id, name: m.name, equipment: m.equipment, load_type: m.load_type })}>
                      Edit station card
                    </Button>
                  </div>
                </details>
              ))}
            </div>
          </Card>
        )}

        {/* Stats */}
        {stats && (
          <>
            <div className="tile-row">
              <div className="mini-tile">
                <div className="mini-tile__top"><span className="overline">This week</span><Barbell size={17} className="tone-ice" /></div>
                <div className="mini-tile__value">{stats.week_sessions}<span className="unit">/ {stats.target_sessions}</span></div>
                <div className="mini-tile__sub">sessions</div>
              </div>
              <div className="mini-tile">
                <div className="mini-tile__top"><span className="overline">Total sessions</span><Check size={17} className="tone-ice" /></div>
                <div className="mini-tile__value">{stats.sessions_total}</div>
                <div className="mini-tile__sub">{stats.avg_duration_min ? `avg ${minutesToHm(stats.avg_duration_min)}` : 'No duration yet'}</div>
              </div>
              <div className="mini-tile">
                <div className="mini-tile__top"><span className="overline">Week streak</span><Trophy size={17} className="tone-ice" /></div>
                <div className="mini-tile__value">{stats.streak_weeks}</div>
                <div className="mini-tile__sub">4+ sessions/wk</div>
              </div>
              <div className="mini-tile">
                <div className="mini-tile__top"><span className="overline">Volume 90d</span><Lightning size={17} className="tone-ice" /></div>
                <div className="mini-tile__value">{fmt(stats.total_volume_kg / 1000, 0)}<span className="unit">tonnes</span></div>
                <div className="mini-tile__sub">{fmt(stats.total_volume_kg)} kg lifted</div>
              </div>
            </div>

            <div className="split">
              <div className="stack">
                <Card className="card-quiet">
                  <div className="card-head">
                    <div>
                      <div className="card-title">Weekly volume</div>
                      <div className="helper">Total kg × reps across working sets, last 10 weeks</div>
                    </div>
                  </div>
                  {volumeData.length ? (
                    <BarChart data={volumeData} height={170} formatValue={(v) => `${fmt(v / 1000, 0)}t`} />
                  ) : (
                    <Empty title="No volume yet">Finish your first session to start the volume curve.</Empty>
                  )}
                </Card>

                <Card className="card-quiet">
                  <div className="card-head">
                    <div>
                      <div className="card-title">Exercise progression</div>
                      <div className="helper">e1RM slope from RIR-adjusted sets · tap for detail</div>
                    </div>
                  </div>
                  {stats.exercises.length === 0 ? (
                    <Empty title="No lifts logged">Log sets in a session — each exercise gets its own progression model.</Empty>
                  ) : (
                    <div className="list">
                      {stats.exercises.slice(0, 10).map((ex) => (
                        <button key={ex.exercise_id} type="button" className="list-row w-full text-left bg-transparent border-0 px-0" onClick={() => setDetailId(ex.exercise_id)}>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2">
                              <span className="truncate text-[13.5px] font-medium">{ex.name}</span>
                              {ex.plateau && <Badge tone="warn">Plateau</Badge>}
                            </div>
                            <div className="helper">{muscleLabel(ex.muscle_group)} · {ex.sessions} sessions · last {ex.last_date}</div>
                          </div>
                          <div className="text-right">
                            <div className="num font-bold text-[16px]">{fmt1(ex.e1rm_now)}<span className="unit">kg</span></div>
                            <div className="helper" style={{ color: ex.change_pct > 0 ? 'var(--ok)' : ex.change_pct < 0 ? 'var(--warn)' : undefined }}>
                              {ex.change_pct > 0 ? '+' : ''}{fmt1(ex.change_pct)}% · {ex.slope_kg_wk > 0 ? '+' : ''}{fmt1(ex.slope_kg_wk)} kg/wk
                            </div>
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </Card>
              </div>

              <div className="stack">
                <Card className="card-quiet">
                  <div className="card-title mb-2">This week's muscle split</div>
                  {muscleEntries.length === 0 ? (
                    <div className="helper">Complete a session to see sets per muscle group.</div>
                  ) : (
                    <div className="flex flex-col gap-2">
                      {muscleEntries.map(([muscle, sets]) => (
                        <div key={muscle} className="volume-bar-row" style={{ marginTop: 0 }}>
                          <span className="text-text2">{muscleLabel(muscle)}</span>
                          <ProgressBar value={(sets / muscleMax) * 100} color="var(--ice)" height={8} />
                          <span className="num text-right font-semibold">{fmt(sets)}<span className="dim font-normal"> sets</span></span>
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="divider" />
                  <div className="helper">Evidence target: 10–20 hard sets per muscle per week, each muscle 2×/week.</div>
                </Card>

                <Card className="card-quiet">
                  <div className="card-head">
                    <div className="card-title">Recent sessions</div>
                    <Badge>{stats.sessions_total} total</Badge>
                  </div>
                  {!histQ.data?.sessions.length ? (
                    <div className="helper">No finished sessions yet.</div>
                  ) : (
                    <div className="list">
                      {histQ.data.sessions.map((s) => (
                        <div key={s.id} className="list-row">
                          <div className="flex-1 min-w-0">
                            <div className="text-[13.5px] font-medium">{s.name}</div>
                            <div className="helper">{s.date} · {minutesToHm(s.duration_min)} · RPE {s.session_rpe ?? '—'}</div>
                          </div>
                          <div className="text-right">
                            <div className="num font-semibold text-[14px]">{fmt(s.total_volume_kg)}<span className="unit">kg</span></div>
                            <div className="helper">{s.working_sets} sets</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>

                {stats.exercises.some((e) => e.plateau) && (
                  <Card className="card-quiet">
                    <div className="card-head"><div className="card-title">Plateau watch</div><WarningCircle size={17} className="tone-warn" /></div>
                    <div className="list">
                      {stats.exercises.filter((e) => e.plateau).map((e) => (
                        <div key={e.exercise_id} className="list-row">
                          <div className="flex-1">
                            <div className="text-[13.5px] font-medium">{e.name}</div>
                            <div className="helper">e1RM flat 3+ weeks · {e.slope_kg_wk} kg/wk. Switch rep range/variation for 4 weeks or deload; check sleep and calories.</div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}
              </div>
            </div>
          </>
        )}
      </div>

      <Sheet open={libraryOpen} onClose={() => setLibraryOpen(false)} title="Exercise library" wide>
        <div className="stack">
          <p className="helper" style={{ marginTop: -4 }}>Every movement in your Soma library — Life Fitness machines, free weights, cables, core, neck and forearm work. Tap any exercise for setup, cue and history.</p>
          <NewExerciseForm onCreated={() => libQ.refetch()} />
          <Input placeholder="Search exercise, machine or muscle…" value={libQuery} onChange={(e) => setLibQuery(e.target.value)} />
          <div className="flex flex-wrap gap-2">
            {['all', 'chest', 'back', 'shoulders', 'rear_delts', 'biceps', 'triceps', 'quads', 'hamstrings', 'glutes', 'adductors', 'calves', 'core', 'forearms', 'traps', 'neck'].map((m) => (
              <Chip key={m} active={libMuscle === m} onClick={() => setLibMuscle(m)}>{m === 'all' ? 'All' : muscleLabel(m)}</Chip>
            ))}
          </div>
          {libQ.loading && !libQ.data ? <Skeleton height={220} /> : (
            <div className="list">
              {filteredLibrary.map((ex) => (
                <button key={ex.id} type="button" className="list-row w-full text-left bg-transparent border-0 px-0"
                  onClick={() => { setLibraryOpen(false); setDetailId(ex.id) }}>
                  <div className="flex-1 min-w-0">
                    <div className="text-[13.5px] font-medium flex flex-wrap items-center gap-2">
                      {ex.name}
                      {ex.machine_setup && <Badge tone="info">setup guide</Badge>}
                    </div>
                    <div className="helper">{ex.equipment} · {muscleLabel(ex.muscle_group)} · {ex.load_type}</div>
                  </div>
                  <ArrowRight size={15} className="dim" />
                </button>
              ))}
              {!libQ.loading && filteredLibrary.length === 0 && <Empty title="No exercises match">Try another search or filter.</Empty>}
            </div>
          )}
        </div>
      </Sheet>

      <ExerciseDetailSheet exerciseId={detailId} onClose={() => setDetailId(null)} />

      <PlanEditorSheet
        open={planEditorOpen}
        onClose={() => setPlanEditorOpen(false)}
        day={selected?.rest ? null : selected}
        onSaved={() => { planQ.refetch(); statsQ.refetch(); bumpVersion() }}
      />

      <StationCardSheet
        open={!!stationExercise}
        onClose={() => setStationExercise(null)}
        exercise={stationExercise}
        onSaved={() => { planQ.refetch(); statsQ.refetch() }}
      />

      <Sheet
        open={progOpen}
        onClose={() => setProgOpen(false)}
        title="Training block settings"
        footer={<Button variant="primary" block loading={starting} onClick={saveProgram}>Save block</Button>}
      >
        <div className="stack">
          <p className="helper">Deload weeks (5 and 10), the week-7 diet break and phase guidance are all calculated from this start date.</p>
          <div className="form-grid">
            <Field label="Block start date"><Input type="date" value={progForm.start_date} onChange={(e) => setProgForm((f) => ({ ...f, start_date: e.target.value }))} /></Field>
            <Field label="Block length (weeks)"><Input type="number" inputMode="numeric" min="4" max="52" value={progForm.block_weeks} onChange={(e) => setProgForm((f) => ({ ...f, block_weeks: e.target.value }))} /></Field>
          </div>
          <p className="helper">During deload weeks the next-session engine automatically prescribes 2 sets, ~20% lighter, RIR 3.</p>
        </div>
      </Sheet>
    </div>
  )
}
