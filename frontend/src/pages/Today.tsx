import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowRight, Barbell, Camera, Check, Clock, Drop, Flame, Footprints, ForkKnife,
  Heartbeat, Lightning, Moon, Plus, Scales, TrendDown, TrendUp,
} from '@phosphor-icons/react'
import { useQuickAdd } from '../components/QuickAdd'
import DailyCheckinSheet from '../components/DailyCheckin'
import { Sparkline } from '../components/charts'
import {
  Badge, Button, Card, Empty, PageHeader, ProgressBar, Ring, Skeleton, Stat,
} from '../components/ui'
import { useFetch } from '../lib/useFetch'
import { errorMessage, post, put, todayISO } from '../lib/api'
import { fmt, fmt1, longDate, mealLabel, minutesToHm, pct, signed } from '../lib/format'
import { useToast } from '../state/AppContext'
import type { Insight, PlanExercise, PlanDay, ReadinessResult } from '../lib/types'

interface TodayData {
  date: string
  weekday: number
  profile: { name: string; email: string; goal_weight_kg: number; start_weight_kg: number; onboarding_done: boolean; height_cm: number; training_days: number[] }
  targets: { calories: number; protein: number; carbs: number; fat: number; fiber: number; water_ml: number; steps: number; sleep_h: number }
  nutrition: { totals: { kcal: number; protein: number; carbs: number; fat: number; fiber: number }; meals_logged: string[]; protein_avg_7d: number | null; calories_avg_7d: number | null; days_logged_7d: number }
  daily: { water_ml: number; steps: number | null; sleep_hours: number | null; creatine: number; soreness: number | null; energy: number | null }
  readiness: ReadinessResult
  training: {
    today: PlanDay | null
    active_session: { id: number; name: string; plan_day_id: number | null; started_at: string } | null
    done_today: number
    duration_today: number
    next_day: { weekday: number; name: string; focus: string; days_away: number; exercise_count: number } | null
    sessions_7d: number
    target_sessions: number
  }
  body: {
    latest_weight_kg: number | null; trend_weight_kg: number; latest_date: string | null; bodyfat_pct: number | null
    lean_mass_kg: number | null; goal_progress_pct: number | null; rate_kg_wk: number
    forecast_end_kg: number; forecast_end_low: number; forecast_end_high: number; forecast_end_bf: number
    adaptive_tdee: number; tdee_ci: [number, number]; confidence: string
    recommendation: { calories: number; low: number; high: number; expected_rate_kg_wk: number }
    series: Array<{ date: string; weight: number | null; trend: number }>
  }
  habits: { streak_days: number; sleep_avg_7d: number | null; steps_avg_7d: number | null; water_avg_7d: number | null }
  momentum: {
    score: number
    label: string
    empty?: boolean
    components: Array<{ key: string; label: string; weight: number; score: number; detail: string }>
    missions: Array<{ key: string; label: string; done: boolean; xp: number }>
    xp_earned: number
    xp_total: number
    life_mode?: { id: number; mode: string; label: string; start_date: string; end_date: string | null; note: string } | null
  }
  scorecard: { score: number; max: number; zone: string; zone_label: string; advice: string; grace?: boolean }
  program?: { name: string; week: number; phase: string; is_deload: boolean } | null
  insights: Insight[]
}

function targetSummary(ex: PlanExercise): string {
  const rec = ex.recommendation
  const w = rec.suggested_weight_kg
  const reps = `${ex.rep_min}–${ex.rep_max}`
  if (w == null) return `${ex.sets} × ${reps} · calibrate`
  return `${w} kg × ${reps} · ${ex.sets} sets`
}

export default function Today() {
  const { version, bumpVersion, openQuickAdd } = useQuickAdd()
  const { toast } = useToast()
  const navigate = useNavigate()
  const today = todayISO()
  const { data, loading, error, refetch } = useFetch<TodayData>(`/api/dashboard/today?date=${today}`, [version])
  const [checkinOpen, setCheckinOpen] = useState(false)
  const [starting, setStarting] = useState(false)

  async function startWorkout() {
    if (!data?.training.today || data.training.today.rest) return
    setStarting(true)
    try {
      const res = await post<{ session: { id: number } }>('/api/workouts/start', { plan_day_id: data.training.today.id, date: data.date })
      bumpVersion()
      navigate(`/session/${res.session.id}`)
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setStarting(false)
    }
  }

  async function addWater() {
    try {
      await post(`/api/daily/${today}/water`, { delta_ml: 250 })
      refetch()
      bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  async function toggleCreatine() {
    if (!data) return
    try {
      await put(`/api/daily/${today}`, { creatine: data.daily.creatine ? 0 : 1 })
      refetch()
      toast(data.daily.creatine ? 'Creatine unmarked' : 'Creatine logged', 'ok')
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  if (loading && !data) {
    return (
      <div className="page">
        <PageHeader title="Today" sub="Loading your dashboard…" />
        <div className="stack"><Skeleton height={230} /><div className="tile-row"><Skeleton height={100} /><Skeleton height={100} /></div><Skeleton height={220} /></div>
      </div>
    )
  }
  if (error && !data) {
    return <div className="page"><PageHeader title="Today" /><Empty title="Dashboard unavailable">{error}</Empty></div>
  }
  if (!data) return null

  const { body, targets, nutrition, daily, readiness, training, habits, momentum } = data
  const firstName = (data.profile.name || '').trim().split(' ')[0]
  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
  const kicker = firstName ? `${greeting}, ${firstName}` : greeting
  const kcalPct = pct(nutrition.totals.kcal, targets.calories)
  const remaining = Math.max(0, Math.round(targets.calories - nutrition.totals.kcal))
  const over = Math.max(0, Math.round(nutrition.totals.kcal - targets.calories))
  const rd = readiness.readiness
  const spark = body.series.map((s) => s.trend)
  const weightRate = body.rate_kg_wk
  const goalLeft = Math.max(0, body.trend_weight_kg - data.profile.goal_weight_kg)
  const forecast = body.forecast_end_kg

  return (
    <div className="page">
      <PageHeader
        kicker={kicker}
        title="Today"
        sub={`${longDate(data.date)}${data.program ? `  ·  Week ${data.program.week} · ${data.program.phase}${data.program.is_deload ? ' deload' : ''}` : ''}`}
        actions={
          <>
            <Button variant="secondary" size="sm" icon={<Heartbeat size={16} />} onClick={() => setCheckinOpen(true)}>Check-in</Button>
            <Button variant="primary" size="sm" icon={<ForkKnife size={16} />} onClick={() => openQuickAdd({ tab: 'search', meal: guessMeal() })}>Log food</Button>
          </>
        }
      />

      <div className="stack">
        {momentum.life_mode && (
          <Card className="card-warm card-tight">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="overline" style={{ color: 'var(--sun)' }}>Life mode · {momentum.life_mode.label}</div>
                <div className="text-[13.5px] text-text2 mt-0.5">
                  Scores are informational right now. Protect the minimum — protein, steps, sleep — and resume the full plan when you can. No guilt.
                  {momentum.life_mode.note ? ` (${momentum.life_mode.note})` : ''}
                </div>
              </div>
              <Button variant="secondary" size="sm" onClick={() => navigate('/settings')}>Manage</Button>
            </div>
          </Card>
        )}
        {/* Hero row */}
        <div className="hero-grid stagger">
          <Card className="hero-weight card-feature">
            <div className="hero-weight__top">
              <div>
                <div className="overline">Trajectory · Trend weight</div>
                <div className="weight-big mt-2">
                  <span className="metric-xl">{fmt1(body.trend_weight_kg)}</span>
                  <span className="unit" style={{ fontSize: 16 }}>kg</span>
                </div>
                <div className="flex flex-wrap items-center gap-2 mt-2">
                  <Badge tone={weightRate < -0.15 ? 'ok' : weightRate > 0.2 ? 'warn' : 'neutral'}>
                    {weightRate < -0.15 ? <TrendDown size={12} weight="bold" /> : weightRate > 0.2 ? <TrendUp size={12} weight="bold" /> : null}
                    {signed(weightRate, 2)} kg/wk
                  </Badge>
                  <span className="helper">{body.latest_date ? `Scale ${fmt1(body.latest_weight_kg)} kg on ${body.latest_date.slice(5)}` : 'Log a weigh-in to start the trend'}</span>
                </div>
              </div>
              <div className="text-right">
                <div className="overline">12-week forecast</div>
                <div className="metric-m mt-2">{fmt1(forecast)}<span className="unit">kg</span></div>
                <div className="helper">{fmt1(body.forecast_end_low)}–{fmt1(body.forecast_end_high)} kg range</div>
              </div>
            </div>
            {spark.length >= 2 ? (
              <div className="hero-spark mt-2" style={{ marginInline: -6 }}>
                <Sparkline values={spark} width={560} height={72} />
              </div>
            ) : (
              <div className="hero-weight__empty">
                <div className="overline">One more weigh-in</div>
                <p>Log one more morning weight and we’ll draw your trend and 12-week forecast.</p>
              </div>
            )}
            <div className="hero-weight__bottom">
              <div className="flex-1" style={{ minWidth: 180 }}>
                <div className="flex justify-between text-[12px] text-text2">
                  <span>Goal {fmt1(data.profile.goal_weight_kg)} kg</span>
                  <span className="num font-semibold text-text">{body.goal_progress_pct != null ? `${fmt(body.goal_progress_pct, 0)}%` : '—'}</span>
                </div>
                <ProgressBar value={body.goal_progress_pct || 0} height={8} />
                <div className="helper mt-1">{goalLeft > 0 ? `${fmt1(goalLeft)} kg above goal · ` : ''}Est. body fat {body.bodyfat_pct ? `${fmt1(body.bodyfat_pct)}%` : '—'} · Lean {body.lean_mass_kg ? `${fmt1(body.lean_mass_kg)} kg` : '—'}</div>
              </div>
              <div className="flex gap-2">
                <Button variant="secondary" size="sm" icon={<TrendUp size={15} />} onClick={() => navigate('/body')}>Body lab</Button>
                <Button variant="ghost" size="sm" icon={<Flame size={15} />} onClick={() => navigate('/insights')}>Forecast</Button>
              </div>
            </div>
          </Card>

          <Card className="card-hot">
            <div className="flex items-center justify-between gap-2">
              <div className="overline" style={{ color: 'var(--ice)' }}>Fuel · {fmt(targets.calories)} kcal target</div>
              <Badge tone={over > 0 ? 'warn' : 'ice'}>{nutrition.days_logged_7d}/7 days logged</Badge>
            </div>
            <div className="calorie-card mt-3">
              <Ring value={Math.min(100, kcalPct)} size={124} stroke={10} color={over > 0 ? 'var(--bad)' : 'var(--ice)'}
                ariaLabel={`${fmt(nutrition.totals.kcal)} of ${fmt(targets.calories)} calories`}>
                <div className="metric-l" style={{ fontSize: 30 }}>{over > 0 ? over : remaining}</div>
                <div className="overline" style={{ fontSize: 9.5 }}>{over > 0 ? 'over' : 'kcal left'}</div>
              </Ring>
              <div className="macro-stack">
                <div className="macro-row">
                  <span className="text-text2">Protein</span>
                  <ProgressBar value={pct(nutrition.totals.protein, targets.protein)} color="var(--ice)" />
                  <span className="num font-semibold">{fmt(nutrition.totals.protein)}<span className="dim">/{fmt(targets.protein)}g</span></span>
                </div>
                <div className="macro-row">
                  <span className="text-text2">Carbs</span>
                  <ProgressBar value={pct(nutrition.totals.carbs, targets.carbs)} color="var(--warn)" />
                  <span className="num font-semibold">{fmt(nutrition.totals.carbs)}<span className="dim">/{fmt(targets.carbs)}g</span></span>
                </div>
                <div className="macro-row">
                  <span className="text-text2">Fat</span>
                  <ProgressBar value={pct(nutrition.totals.fat, targets.fat)} color="var(--bad)" />
                  <span className="num font-semibold">{fmt(nutrition.totals.fat)}<span className="dim">/{fmt(targets.fat)}g</span></span>
                </div>
                <Button variant="secondary" size="sm" icon={<Camera size={15} />} className="mt-1" onClick={() => openQuickAdd({ tab: 'photo', meal: guessMeal() })}>Snap a meal</Button>
              </div>
            </div>
            <div className="helper mt-3">
              {nutrition.meals_logged.length ? `Logged today: ${nutrition.meals_logged.map(mealLabel).join(', ')}` : 'Nothing logged yet today — start with the protein anchor.'}
            </div>
          </Card>
        </div>

        {/* Readiness + daily metrics */}
        <div className="tile-row">
          <button type="button" className="mini-tile text-left" onClick={() => setCheckinOpen(true)}>
            <div className="mini-tile__top"><span className="overline">Readiness</span><Heartbeat size={17} className={rd.score != null ? (rd.score >= 65 ? 'tone-ok' : rd.score >= 50 ? 'tone-warn' : 'tone-bad') : 'dim'} /></div>
            <div className="mini-tile__value">{rd.score != null ? rd.score : '—'}{rd.score != null && <span className="unit">/100</span>}</div>
            <div className="mini-tile__sub">{rd.score != null ? `${rd.label}${rd.estimated ? ' (partial check-in)' : ''} · ACWR ${readiness.acwr.ratio} · tap to update` : 'Tap to log last night’s sleep + how you feel now'}</div>
          </button>
          <button type="button" className="mini-tile text-left" onClick={() => navigate('/cardio')}>
            <div className="mini-tile__top"><span className="overline">Steps</span><Footprints size={17} className="tone-info" /></div>
            <div className="mini-tile__value">{daily.steps != null ? fmt(daily.steps) : '—'}<span className="unit">/ {fmt(targets.steps)}</span></div>
            <div className="mini-tile__sub">{daily.steps != null ? `${Math.round(pct(daily.steps, targets.steps))}% of target · so far today` : 'Not logged yet today'}</div>
          </button>
          <button type="button" className="mini-tile text-left" onClick={addWater}>
            <div className="mini-tile__top"><span className="overline">Water</span><Drop size={17} className="tone-info" /></div>
            <div className="mini-tile__value">{fmt(daily.water_ml / 1000, 1)}<span className="unit">/ {fmt((targets.water_ml || 3000) / 1000, 1)} L</span></div>
            <div className="mini-tile__sub flex items-center gap-1">Tap to add <Plus size={12} weight="bold" /> 250 ml</div>
          </button>
          <button type="button" className="mini-tile text-left" onClick={() => setCheckinOpen(true)}>
            <div className="mini-tile__top"><span className="overline">Sleep</span><Moon size={17} className="tone-violet" /></div>
            <div className="mini-tile__value">{daily.sleep_hours != null ? fmt1(daily.sleep_hours) : (habits.sleep_avg_7d != null ? fmt1(habits.sleep_avg_7d) : '—')}<span className="unit">h</span></div>
            <div className="mini-tile__sub">{daily.sleep_hours != null ? 'Last night' : habits.sleep_avg_7d != null ? '7-day avg · log last night' : 'No sleep logged'}</div>
          </button>
        </div>

        {/* Main grid */}
        <div className="today-grid">
          <div className="stack">
            {/* Training card */}
            <Card className={training.active_session ? 'card-hot' : training.today?.rest ? 'card-warm' : ''}>
              <div className="card-head">
                <div className="overline">Today's training</div>
                <Link to="/training" className="text-[12.5px] text-text2 flex items-center gap-1 hover:text-text">Full plan <ArrowRight size={13} /></Link>
              </div>
              {training.active_session ? (
                <div className="stack" style={{ gap: 12 }}>
                  <div className="session-banner">
                    <div className="flex items-center gap-2.5">
                      <span className="live-dot" />
                      <div>
                        <div className="font-cond font-bold text-[20px] uppercase tracking-wide leading-none">{training.active_session.name}</div>
                        <div className="helper">Session in progress — sets are waiting.</div>
                      </div>
                    </div>
                    <Button variant="primary" size="sm" onClick={() => navigate(`/session/${training.active_session!.id}`)}>Resume</Button>
                  </div>
                  <div className="helper">Starting a new workout after this one is finished unlocks the next fresh targets.</div>
                </div>
              ) : training.today && !training.today.rest ? (
                <>
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="font-cond font-bold uppercase text-[28px] leading-none tracking-wide">{training.today.name}</div>
                      <div className="helper mt-1">{training.today.focus} · {training.today.exercises.length} exercises · ~60–70 min</div>
                    </div>
                    {training.done_today > 0 ? (
                      <Badge tone="ok"><Check size={12} weight="bold" /> Done · {minutesToHm(training.duration_today)}</Badge>
                    ) : (
                      <Badge tone="ice">5:00pm slot</Badge>
                    )}
                  </div>
                  <div className="list mt-2">
                    {training.today.exercises.slice(0, 4).map((ex) => (
                      <div key={ex.exercise_id} className="list-row" style={{ padding: '8px 0' }}>
                        <div className="flex-1 min-w-0">
                          <div className="truncate text-[13.5px] font-medium">{ex.name}</div>
                          <div className="helper">{ex.sets} sets · target RIR {ex.target_rir} · {ex.muscle_group}</div>
                        </div>
                        <div className="num font-semibold text-[13px] whitespace-nowrap">{targetSummary(ex)}</div>
                      </div>
                    ))}
                  </div>
                  <div className="flex flex-wrap gap-2 mt-3">
                    <Button variant="primary" loading={starting} icon={<Barbell size={17} />} onClick={startWorkout}>
                      {training.done_today > 0 ? 'Start another session' : 'Start workout'}
                    </Button>
                    <Button variant="secondary" onClick={() => navigate("/training")}>See targets</Button>
                  </div>
                </>
              ) : (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="font-cond font-bold uppercase text-[26px] leading-none tracking-wide">Rest day</div>
                      <div className="helper mt-1">Recovery is when the adaptation lands. Walk, stretch, sleep 7+.</div>
                    </div>
                    <Badge>WD {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][data.weekday]}</Badge>
                  </div>
                  {training.next_day && (
                    <div className="card card-tight mt-3">
                      <div className="overline">Next session · in {training.next_day.days_away} day{training.next_day.days_away > 1 ? 's' : ''}</div>
                      <div className="font-cond font-bold text-[22px] uppercase mt-1">{training.next_day.name}</div>
                      <div className="helper">{training.next_day.focus} · {training.next_day.exercise_count} exercises</div>
                    </div>
                  )}
                  <div className="flex gap-2 mt-3">
                    <Button variant="secondary" icon={<Footprints size={16} />} onClick={() => navigate("/cardio")}>Log a walk</Button>
                    <Button variant="ghost" onClick={() => navigate("/training")}>Browse plan <ArrowRight size={14} /></Button>
                  </div>
                </>
              )}
            </Card>

            {/* Coach insights */}
            <Card className="card-quiet card-warm">
              <div className="card-head">
                <div className="card-title">Coach signal</div>
                <Link to="/insights" className="text-[12.5px] text-text2 flex items-center gap-1 hover:text-text">Open insights <ArrowRight size={13} /></Link>
              </div>
              {data.insights.length === 0 ? (
                <Empty title="No insights yet">Log food, weight and a session to wake the coach.</Empty>
              ) : (
                <div>
                  {data.insights.map((ins, i) => (
                    <div className="insight" key={i}>
                      <span className="insight__dot" style={{ background: ins.tone === 'good' ? 'var(--ok)' : ins.tone === 'warn' ? 'var(--warn)' : 'var(--info)' }} />
                      <div>
                        <div className="insight__title">{ins.title}</div>
                        <div className="insight__body">{ins.body}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          <div className="stack">
            {/* Momentum score + daily missions */}
            <Card className="card-feature">
              <div className="card-head">
                <div>
                  <div className="card-title">Momentum</div>
                  <div className="helper">7-day adherence score — chase the behaviours, not the scale</div>
                </div>
                <Badge tone="sun"><Flame size={12} weight="fill" /> {habits.streak_days} day streak</Badge>
              </div>
              <div className="flex items-center gap-4">
                <Ring value={momentum.score} size={98} stroke={9} color={momentum.empty ? 'var(--line-strong)' : momentum.score >= 80 ? 'var(--ice)' : momentum.score >= 60 ? 'var(--ok)' : momentum.score >= 40 ? 'var(--warn)' : 'var(--bad)'} ariaLabel={`Momentum score ${momentum.score} of 100`}>
                  <div className="metric-m" style={{ fontSize: 28 }}>{momentum.empty ? '—' : momentum.score}</div>
                  <div className="overline" style={{ fontSize: 9 }}>/ 100</div>
                </Ring>
                <div className="flex-1 min-w-0">
                  <div className="font-cond font-bold uppercase text-[24px] leading-none tracking-wide">{momentum.label}</div>
                  <div className="helper mt-1">
                    {momentum.empty ? 'Log a session, meals and a check-in to set your baseline.' : `${momentum.xp_earned}/${momentum.xp_total} XP today · readiness ${rd.score ?? '—'} · scorecard ${data.scorecard.score}/${data.scorecard.max} ${data.scorecard.zone_label}`}
                  </div>
                  <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 mt-2.5">
                    {momentum.components.map((c) => (
                      <div key={c.key} className="flex items-center justify-between gap-2" title={c.detail}>
                        <span className="text-[11.5px] text-text2 truncate">{c.label}</span>
                        <span className="num font-semibold text-[12px]">{c.score}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
              <div className="divider" />
              <div className="overline mb-1">Today's missions · {momentum.xp_earned}/{momentum.xp_total} XP</div>
              <div>
                {momentum.missions.map((m) => {
                  const inner = (
                    <>
                      <span style={{ width: 18, flex: '0 0 18px', display: 'inline-flex' }}>
                        {m.done ? <Check size={16} weight="bold" className="tone-ice" /> : <span style={{ width: 14, height: 14, borderRadius: 99, border: '1.5px solid var(--line-strong)', display: 'inline-block' }} />}
                      </span>
                      <span className="flex-1 text-[13px]" style={{ color: m.done ? 'var(--text-2)' : 'var(--text)' }}>{m.label}</span>
                      <span className="badge">{m.done ? `+${m.xp} XP` : `${m.xp} XP`}</span>
                    </>
                  )
                  return m.key === 'creatine' ? (
                    <button key={m.key} type="button" className="list-row w-full text-left bg-transparent border-0 px-0" style={{ padding: '7px 0', cursor: 'pointer' }} onClick={toggleCreatine} aria-pressed={m.done}>
                      {inner}
                    </button>
                  ) : (
                    <div key={m.key} className="list-row" style={{ padding: '7px 0' }}>{inner}</div>
                  )
                })}
              </div>
            </Card>

            {/* Week numbers */}
            <Card className="card-quiet">
              <div className="card-title mb-2">This week</div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <div className="stat-label">Sessions</div>
                  <div className="metric-m">{training.sessions_7d}<span className="unit">/ {training.target_sessions}</span></div>
                </div>
                <div>
                  <div className="stat-label">Protein avg</div>
                  <div className="metric-m">{nutrition.protein_avg_7d != null ? fmt(nutrition.protein_avg_7d) : '—'}<span className="unit">g</span></div>
                </div>
                <div>
                  <div className="stat-label">Steps avg</div>
                  <div className="metric-m">{habits.steps_avg_7d != null ? fmt(habits.steps_avg_7d) : '—'}</div>
                </div>
              </div>
              <div className="divider" />
              <div className="flex flex-wrap items-center justify-between gap-2 text-[12.5px] text-text2">
                <span className="num">TDEE estimate <b className="text-text text-[14px]">{fmt(body.adaptive_tdee)} kcal</b></span>
                <Badge tone={body.confidence === 'calibrated' ? 'ice' : body.confidence === 'building' ? 'info' : 'neutral'}>{body.confidence}</Badge>
              </div>
              <div className="helper mt-1">
                Model recommends {fmt(body.recommendation.calories)} kcal/day ({fmt(body.recommendation.low)}–{fmt(body.recommendation.high)}) for ~{fmt(body.recommendation.expected_rate_kg_wk, 2)} kg/week.
              </div>
            </Card>

            <Card className="card-quiet">
              <div className="card-title mb-2">Quick log</div>
              <div className="grid grid-cols-2 gap-2">
                <Button variant="secondary" size="sm" icon={<Plus size={15} />} onClick={() => openQuickAdd({ tab: 'search', meal: 'snack' })}>Food</Button>
                <Button variant="secondary" size="sm" icon={<Camera size={15} />} onClick={() => openQuickAdd({ tab: 'photo', meal: guessMeal() })}>Photo</Button>
                <Button variant="secondary" size="sm" icon={<Drop size={15} className="tone-info" />} onClick={addWater}>+250 ml</Button>
                <Button variant="secondary" size="sm" icon={<Heartbeat size={15} className="tone-ice" />} onClick={() => setCheckinOpen(true)}>Check-in</Button>
              </div>
              <div className="helper mt-3 flex items-center gap-1.5"><Clock size={13} /> Consistent logging beats perfect logging — 10 seconds each.</div>
            </Card>
          </div>
        </div>
      </div>

      <DailyCheckinSheet open={checkinOpen} onClose={() => setCheckinOpen(false)} date={today} onSaved={() => { refetch(); bumpVersion() }} />
    </div>
  )
}


function guessMeal(): string {
  const h = new Date().getHours()
  if (h < 10) return 'breakfast'
  if (h < 15) return 'lunch'
  if (h < 18) return 'snack'
  if (h < 21) return 'dinner'
  return 'snack'
}
