import { useEffect, useState } from 'react'
import {
  ArrowClockwise, ChartLineUp, Check, CheckCircle, CopySimple, Info, Lightning, Notebook, Sparkle, TrendUp, WarningCircle,
} from '@phosphor-icons/react'
import { Sparkline } from '../components/charts'
import {
  Badge, Button, Card, Empty, Field, PageHeader, ProgressBar, Sheet, Skeleton, Textarea,
} from '../components/ui'
import { useQuickAdd } from '../components/QuickAdd'
import { useFetch } from '../lib/useFetch'
import { errorMessage, post, todayISO } from '../lib/api'
import { fmt, fmt1, signed } from '../lib/format'
import { useToast } from '../state/AppContext'
import type { Insight, Forecast, WeeklyScorecard } from '../lib/types'

interface CoachResp {
  date: string
  insights: Insight[]
  metrics: {
    trend_weight_kg: number; adaptive_tdee: number; tdee_ci: [number, number]; rate_kg_wk: number; confidence: string;
    formula_tdee: number; recommendation: { calories: number; low: number; high: number; expected_rate_kg_wk: number };
    goal_weight_kg: number; bodyfat_pct: number | null; protein_avg: number | null; protein_target: number;
    calories_avg: number | null; calorie_target: number; sessions_last_7d: number; sleep_avg: number | null;
    steps_avg: number | null; readiness: { score: number | null; label: string; advice: string; components: Record<string, number>; estimated: boolean }
  }
}

interface ModelLab {
  date: string
  estimate: { adaptive_tdee: number; tdee_ci: [number, number]; confidence: string; paired_days: number; weight_days: number; intake_days: number; trend_weight_kg: number; rate_kg_wk: number; prior_tdee: number }
  formula_tdee: number
  recommendation: { calories: number; low: number; high: number; expected_rate_kg_wk: number; tdee_used: number }
  forecast: Forecast | null
  tdee_series: Array<{ date: string; trend_weight: number; tdee: number }>
  models: Array<{ key: string; name: string; method: string; status: string; detail: string; inputs: string[] }>
  readiness: { date: string; readiness: { score: number | null; label: string; advice: string; components: Record<string, number>; estimated: boolean }; acwr: { acute_load_7d: number; chronic_weekly_load: number; ratio: number; zone: string }; has_checkin: boolean }
}

interface BriefData {
  week_start: string; week_end: string
  scorecard: { score: number; max: number; zone: string; zone_label: string; advice: string; grace?: boolean; life_mode?: { label: string } | null }
  weight: { trend_kg: number | null; change_kg: number | null }
  waist: { value: number | null; date: string | null; delta: number | null }
  arm: { value: number | null; date: string | null; delta: number | null }
  nutrition: { logged_days: number; protein_hit_days: number; avg_kcal: number | null; protein_target_g: number; calorie_target: number | null }
  training: { sessions: number; target_sessions: number }
  lab: { adaptive_tdee: number | null; tdee_ci: [number, number] | null; confidence: string; logged_intake_bias_note: string }
  wins: string[]
  warnings: string[]
  priorities: Array<{ key: string; label: string; detail: string; suggestion: string }>
  saved: { week_start: string; wins: string; change_text: string; applied_action: string; note: string } | null
}

interface CoachLLM {
  headline: string; summary: string; actions: string[]; source: string; model: string; generated_at: string; cached: boolean
}

const COMP_LABELS: Record<string, string> = {
  sleep_duration: 'Sleep duration', sleep_quality: 'Sleep quality', soreness_inv: 'Freshness', energy: 'Energy', mood: 'Mood', load: 'Training load balance',
}

export default function Insights() {
  const { toast } = useToast()
  const { version } = useQuickAdd()
  const today = todayISO()
  const coachQ = useFetch<CoachResp>(`/api/insights/coach?date=${today}`, [version])
  const modelQ = useFetch<ModelLab>(`/api/insights/model?date=${today}`, [version])
  const weeklyQ = useFetch<WeeklyScorecard>(`/api/insights/weekly?date=${today}`, [version])
  const briefQ = useFetch<{ brief: BriefData }>(`/api/weekly-brief?date=${today}`, [version])
  const [llm, setLlm] = useState<CoachLLM | null>(null)
  const [llmBusy, setLlmBusy] = useState(false)
  const [llmError, setLlmError] = useState<string | null>(null)
  const [briefOpen, setBriefOpen] = useState(false)
  const [briefChange, setBriefChange] = useState('')
  const [briefPriority, setBriefPriority] = useState('')
  const [briefNote, setBriefNote] = useState('')
  const [briefSaving, setBriefSaving] = useState(false)

  async function runCoach(force: boolean) {
    setLlmBusy(true)
    setLlmError(null)
    try {
      const res = await post<CoachLLM>('/api/ai/coach', { force, date: today })
      setLlm(res)
    } catch (e) {
      setLlmError(errorMessage(e))
    } finally {
      setLlmBusy(false)
    }
  }

  function openBrief() {
    const b = briefQ.data?.brief
    if (!b) return
    let savedWins: string[] = []
    try { savedWins = b.saved ? JSON.parse(b.saved.wins || '[]') : [] } catch { savedWins = [] }
    const top = b.priorities[0]
    setBriefPriority(b.saved?.applied_action || top?.key || '')
    setBriefChange(b.saved?.change_text || top?.suggestion || '')
    setBriefNote(b.saved?.note || (savedWins.length ? '' : ''))
    setBriefOpen(true)
  }

  function choosePriority(key: string) {
    setBriefPriority(key)
    const pr = briefQ.data?.brief.priorities.find((p) => p.key === key)
    if (pr) setBriefChange(pr.suggestion)
  }

  async function saveBrief() {
    const b = briefQ.data?.brief
    if (!b) return
    setBriefSaving(true)
    try {
      await post('/api/weekly-brief/review', {
        week_start: b.week_start, wins: b.wins, change_text: briefChange, applied_action: briefPriority, note: briefNote,
      })
      toast('Weekly review saved', 'ok')
      setBriefOpen(false)
      briefQ.refetch()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setBriefSaving(false) }
  }

  async function copyRecap() {
    const b = briefQ.data?.brief
    if (!b) return
    const lines = [
      `Soma weekly brief · ${b.week_start} → ${b.week_end}`,
      `Scorecard ${b.scorecard.score}/${b.scorecard.max} · ${b.scorecard.zone_label}`,
      b.weight.change_kg != null ? `Trend weight ${fmt1(b.weight.trend_kg)} kg (${signed(b.weight.change_kg, 2)} kg this week)` : null,
      `Protein ${b.nutrition.protein_hit_days}/7 days · ${b.training.sessions}/${b.training.target_sessions} sessions`,
      '',
      'Wins:',
      ...b.wins.map((w) => `• ${w}`),
      '',
      briefChange ? `Next week's one change: ${briefChange}` : null,
      b.saved?.note ? `Note: ${b.saved.note}` : null,
    ].filter(Boolean)
    try {
      await navigator.clipboard.writeText(lines.join('\n'))
      toast('Brief recap copied', 'ok')
    } catch { toast('Clipboard is not available in this browser', 'warn') }
  }

  useEffect(() => {
    let alive = true
    setLlmBusy(true)
    post<CoachLLM>('/api/ai/coach', { force: false, date: today })
      .then((res) => { if (alive) setLlm(res) })
      .catch((e) => { if (alive) setLlmError(errorMessage(e)) })
      .finally(() => { if (alive) setLlmBusy(false) })
    return () => { alive = false }
  }, [today, version])

  if (coachQ.loading && !coachQ.data) {
    return <div className="page"><PageHeader title="Insights" sub="Loading models…" /><div className="stack"><Skeleton height={180} /><Skeleton height={240} /></div></div>
  }
  if (coachQ.error && !coachQ.data) return <div className="page"><PageHeader title="Insights" /><Empty title="Could not load insights">{coachQ.error}</Empty></div>
  if (!coachQ.data) return null

  const { insights, metrics } = coachQ.data
  const lab = modelQ.data
  const rd = lab?.readiness

  return (
    <div className="page">
      <PageHeader
        kicker="Models + coach"
        title="Insights"
        sub="Adaptive models, coach readout and plateau detection"
        actions={
          <Button variant="secondary" loading={llmBusy} icon={<ArrowClockwise size={16} />} onClick={() => runCoach(true)}>
            Refresh AI coach
          </Button>
        }
      />

      <div className="stack">
        <Card className="coach-summary card-feature">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="overline" style={{ color: 'var(--sun)' }}>Soma coach · local model</div>
              <h2 className="font-cond font-bold uppercase text-[30px] leading-none tracking-wide mt-1.5">
                {llm?.headline || (llmBusy ? 'Reading your data…' : 'Weekly readout')}
              </h2>
            </div>
            <div className="flex items-center gap-2">
              {llm && <Badge tone={llm.source === 'llm' ? 'ice' : 'neutral'}>{llm.source === 'llm' ? 'Local LLM' : 'Rules engine'}</Badge>}
              {llm && <Badge>{llm.cached ? 'cached' : 'fresh'}</Badge>}
            </div>
          </div>
          {llmBusy && !llm && (
            <div className="mt-3">
              <Skeleton height={16} /><div className="h-2" /><Skeleton height={16} width="80%" />
              <p className="helper mt-2">Your local model is summarising the week. First generation can take 5–30 seconds.</p>
            </div>
          )}
          {llmError && !llm && (
            <div className="helper mt-3 flex items-start gap-2"><WarningCircle size={16} className="tone-warn" style={{ flexShrink: 0, marginTop: 1 }} /> {llmError} — showing the deterministic rule readout below.</div>
          )}
          {llm && (
            <>
              <p className="text-[15px] text-text2 mt-3 leading-relaxed" style={{ maxWidth: '72ch' }}>{llm.summary}</p>
              {llm.actions.length > 0 && (
                <div className="coach-actions">
                  {llm.actions.map((a, i) => (
                    <div className="coach-action" key={i}><Sparkle size={14} className="tone-ice" style={{ flexShrink: 0, marginTop: 2 }} /><span>{a}</span></div>
                  ))}
                </div>
              )}
              <div className="helper mt-3">
                {llm.source === 'llm' ? `Generated locally by ${llm.model}` : 'Local model offline — deterministic coach output'} · {new Date(llm.generated_at).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}
              </div>
            </>
          )}
        </Card>

        {briefQ.data && (() => {
          const b = briefQ.data.brief
          const delta = b.weight.change_kg
          return (
            <Card className="card-warm card-feature">
              <div className="card-head" style={{ flexWrap: 'wrap', alignItems: 'flex-start' }}>
                <div>
                  <div className="overline" style={{ color: 'var(--sun)' }}>Weekly Body Lab Brief · {b.week_start.slice(5)} → {b.week_end.slice(5)}</div>
                  <div className="card-title" style={{ fontSize: 26, marginTop: 4 }}>The week, read plainly</div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button variant="secondary" size="sm" icon={<Notebook size={15} />} onClick={openBrief}>{b.saved ? 'Edit weekly review' : 'Start weekly review'}</Button>
                  <Button variant="ghost" size="sm" icon={<CopySimple size={15} />} onClick={copyRecap}>Copy recap</Button>
                </div>
              </div>
              <p className="brief-letter" style={{ margin: '0 0 12px' }}>
                {delta != null
                  ? <>Your trend weight moved <em>{signed(delta, 2)} kg</em> this week to {fmt1(b.weight.trend_kg)} kg. </>
                  : <>Log a couple more weigh-ins to see your weekly weight move. </>}
                {b.training.sessions}/{b.training.target_sessions} sessions, protein hit {b.nutrition.protein_hit_days}/7 days, {b.nutrition.logged_days}/7 days logged.
                {b.warnings.length ? <> One thing to watch: <em>{b.warnings[0]}</em></> : <> The engine sees no red flags.</>}
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                <div className="measure"><div className="measure__label">Weight trend</div><div className="measure__val">{fmt1(b.weight.trend_kg)}<span className="unit">kg</span></div><div className="measure__delta">{delta != null ? `${signed(delta, 2)} kg this week` : 'need weigh-ins'}</div></div>
                <div className="measure"><div className="measure__label">Waist</div><div className="measure__val">{b.waist.value != null ? fmt1(b.waist.value) : '—'}<span className="unit">cm</span></div><div className="measure__delta">{b.waist.delta != null ? `${signed(b.waist.delta, 1)} cm vs prior` : 'no new tape'}</div></div>
                <div className="measure"><div className="measure__label">Protein</div><div className="measure__val">{b.nutrition.protein_hit_days}<span className="unit">/ 7d</span></div><div className="measure__delta">target {fmt(b.nutrition.protein_target_g)} g</div></div>
                <div className="measure"><div className="measure__label">Adaptive TDEE</div><div className="measure__val">{fmt(b.lab.adaptive_tdee)}<span className="unit">kcal</span></div><div className="measure__delta">{b.lab.confidence}{b.lab.tdee_ci ? ` · CI ${fmt(b.lab.tdee_ci[0])}–${fmt(b.lab.tdee_ci[1])}` : ''}</div></div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-3">
                <div>
                  <div className="overline mb-1">Wins</div>
                  <div className="flex flex-col gap-1.5">
                    {b.wins.slice(0, 4).map((w, i) => (
                      <div key={i} className="flex items-start gap-2 text-[13px] text-text2"><Check size={15} className="tone-ok" style={{ flexShrink: 0, marginTop: 2 }} /><span>{w}</span></div>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="overline mb-1">One change for next week</div>
                  {b.priorities[0] && <div className="text-[13px] text-text2"><b className="text-text">{b.priorities[0].label}.</b> {b.priorities[0].suggestion}</div>}
                  {b.saved?.change_text && <div className="helper mt-2">Saved review: {b.saved.change_text}{b.saved.note ? ` · “${b.saved.note}”` : ''}</div>}
                </div>
              </div>
            </Card>
          )
        })()}

        {weeklyQ.data && (
          <Card className="card-feature">
            <div className="card-head" style={{ flexWrap: 'wrap', alignItems: 'flex-start' }}>
              <div>
                <div className="overline">Weekly scorecard · 7 days · {weeklyQ.data.start.slice(5)} → {weeklyQ.data.end.slice(5)}</div>
                <div className="card-title">{weeklyQ.data.zone_label}</div>
                <div className="helper">{weeklyQ.data.advice}</div>
              </div>
              <div className="flex items-center gap-3" style={{ flexShrink: 0, whiteSpace: 'nowrap' }}>
                <div className="metric-l" style={{ fontSize: 42, whiteSpace: 'nowrap' }}>{weeklyQ.data.score}<span className="unit">/ {weeklyQ.data.max}</span></div>
                <Badge tone={weeklyQ.data.zone === 'green' ? 'ok' : weeklyQ.data.zone === 'amber' ? 'warn' : weeklyQ.data.zone === 'red' ? 'bad' : 'neutral'}>
                  {weeklyQ.data.zone === 'green' ? '24–30' : weeklyQ.data.zone === 'amber' ? '18–23' : weeklyQ.data.zone === 'red' ? 'under 18' : 'start logging'}
                </Badge>
              </div>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {weeklyQ.data.breakdown.map((b) => (
                <div key={b.key} className="measure">
                  <div className="measure__label">{b.label}</div>
                  <div className="measure__val">{b.points}<span className="unit">/ {b.max}</span></div>
                  <div className="measure__delta">{b.detail}</div>
                </div>
              ))}
            </div>
            <div className="divider" />
            <div className="card-title mb-2">Seven progress metrics — one weekly score</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {weeklyQ.data.seven_metrics.map((m) => (
                <div key={m.key} className="card card-tight" style={{ padding: 12 }}>
                  <div className="flex items-start justify-between gap-2">
                    <span className="overline">{m.label}</span>
                    <span className="insight__dot" style={{ marginTop: 2, background: m.status === 'good' ? 'var(--ok)' : m.status === 'warn' ? 'var(--warn)' : m.status === 'bad' ? 'var(--bad)' : 'var(--info)' }} />
                  </div>
                  <div className="num font-semibold text-[16px] mt-1">{m.value}</div>
                  <div className="helper mt-1">{m.detail}</div>
                </div>
              ))}
            </div>
            <div className="helper mt-3">The scale is only one of seven metrics. Flat weight with a smaller waist and stronger lifts = recomposition working; do not cut calories.</div>
          </Card>
        )}

        <div className="split">
          <div className="stack">
            <Card className="card-quiet">
              <div className="card-head">
                <div>
                  <div className="card-title">Signal feed</div>
                  <div className="helper">Rule-based checks that run on every log</div>
                </div>
                <Badge>{insights.length}</Badge>
              </div>
              {insights.length === 0 ? <Empty title="No signals yet">Log a few days of data.</Empty> : (
                <div>
                  {insights.map((ins, i) => (
                    <div className="insight" key={i}>
                      <span className="insight__dot" style={{ background: ins.tone === 'good' ? 'var(--ok)' : ins.tone === 'warn' ? 'var(--warn)' : 'var(--info)' }} />
                      <div className="flex-1">
                        <div className="flex items-start justify-between gap-2">
                          <div className="insight__title">{ins.title}</div>
                          {ins.metric && <Badge tone={ins.tone === 'good' ? 'ok' : ins.tone === 'warn' ? 'warn' : 'info'}>{ins.metric}</Badge>}
                        </div>
                        <div className="insight__body">{ins.body}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {lab && (
              <>
                <Card className="card-quiet">
                  <div className="card-head">
                    <div>
                      <div className="card-title">Adaptive TDEE</div>
                      <div className="helper">Two-state Kalman filter · weight + true expenditure</div>
                    </div>
                    <Badge tone={lab.estimate.confidence === 'calibrated' ? 'ice' : lab.estimate.confidence === 'building' ? 'info' : 'neutral'}>{lab.estimate.confidence}</Badge>
                  </div>
                  <div className="flex flex-wrap items-end gap-x-8 gap-y-3">
                    <div>
                      <div className="stat-label">Learned maintenance</div>
                      <div className="metric-l">{fmt(lab.estimate.adaptive_tdee)}<span className="unit">kcal</span></div>
                      <div className="helper">90% CI {fmt(lab.estimate.tdee_ci[0])}–{fmt(lab.estimate.tdee_ci[1])} kcal</div>
                    </div>
                    <div>
                      <div className="stat-label">Formula prior</div>
                      <div className="metric-m">{fmt(lab.formula_tdee)}<span className="unit">kcal</span></div>
                      <div className="helper">Mifflin-St Jeor × activity</div>
                    </div>
                    <div>
                      <div className="stat-label">Trend rate</div>
                      <div className="metric-m">{signed(lab.estimate.rate_kg_wk, 2)}<span className="unit">kg/wk</span></div>
                      <div className="helper">{fmt(lab.estimate.trend_weight_kg, 1)} kg trend weight</div>
                    </div>
                  </div>
                  {lab.tdee_series.length > 1 && (
                    <div className="mt-4">
                      <div className="overline mb-1">Expenditure estimate · last {lab.tdee_series.length} days</div>
                      <Sparkline values={lab.tdee_series.map((s) => s.tdee)} width={560} height={60} />
                    </div>
                  )}
                  <div className="grid grid-cols-3 gap-2 mt-3">
                    <div className="measure"><div className="measure__label">Paired days</div><div className="measure__val">{lab.estimate.paired_days}</div></div>
                    <div className="measure"><div className="measure__label">Weight logs</div><div className="measure__val">{lab.estimate.weight_days}</div></div>
                    <div className="measure"><div className="measure__label">Intake days</div><div className="measure__val">{lab.estimate.intake_days}</div></div>
                  </div>
                  <div className="helper mt-2">21+ paired days and a narrow CI unlock “calibrated”. Until then the prior and data are blended to set targets.</div>
                </Card>

                <Card className="card-hot">
                  <div className="card-head">
                    <div>
                      <div className="card-title">Calorie recommendation</div>
                      <div className="helper">Solve energy balance for your goal rate</div>
                    </div>
                    <TrendUp size={18} className="tone-ice" />
                  </div>
                  <div className="flex flex-wrap items-end justify-between gap-4">
                    <div>
                      <div className="stat-label">Daily intake target</div>
                      <div className="metric-xl">{fmt(lab.recommendation.calories)}<span className="unit">kcal</span></div>
                    </div>
                    <div className="text-right">
                      <div className="stat-label">Expected trend</div>
                      <div className="metric-m">−{fmt(lab.recommendation.expected_rate_kg_wk, 2)}<span className="unit">kg/wk</span></div>
                      <div className="helper">range {fmt(lab.recommendation.low)}–{fmt(lab.recommendation.high)} kcal</div>
                    </div>
                  </div>
                  <div className="helper mt-2">Deficit {fmt(lab.estimate.adaptive_tdee - lab.recommendation.calories)} kcal/day vs model TDEE. Recalibrates every 2 weeks from your 7-day trend.</div>
                </Card>
              </>
            )}
          </div>

          <div className="stack">
            {lab?.forecast && (
              <Card>
                <div className="card-head">
                  <div>
                    <div className="card-title">Trajectory forecast</div>
                    <div className="helper">Monte-Carlo · 400 futures · target intake {fmt(lab.forecast.intake_kcal)} kcal</div>
                  </div>
                  <Badge tone="ice">12 wk</Badge>
                </div>
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <div className="stat-label">End weight (median)</div>
                    <div className="metric-l">{fmt1(lab.forecast.end.weight)}<span className="unit">kg</span></div>
                  </div>
                  <div className="text-right">
                    <div className="stat-label">p10–p90</div>
                    <div className="metric-m" style={{ fontSize: 22 }}>{fmt1(lab.forecast.end.low)}–{fmt1(lab.forecast.end.high)} kg</div>
                    <div className="helper">{fmt1(lab.forecast.end.bf_pct)}% BF · {fmt1(lab.forecast.end.lean)} kg lean</div>
                  </div>
                </div>
                <div className="mt-3">
                  <Sparkline values={lab.forecast.weekly.map((w) => w.weight)} width={520} height={62} />
                </div>
                <div className="helper mt-2">Partition: {Math.round(lab.forecast.assumptions.lean_fraction_deficit * 100)}% of deficit weight from lean mass when protein ≥ 1.6 g/kg and 3+ training days; adaptive thermogenesis −18 kcal per kg lost.</div>
              </Card>
            )}

            {rd && (
              <Card>
                <div className="card-head">
                  <div>
                    <div className="card-title">Readiness breakdown</div>
                    <div className="helper">{rd.date} · ACWR {rd.acwr.ratio} ({rd.acwr.zone})</div>
                  </div>
                  <Badge tone={rd.readiness.score != null && rd.readiness.score >= 65 ? 'ok' : rd.readiness.score != null && rd.readiness.score >= 50 ? 'warn' : 'neutral'}>
                    {rd.readiness.score != null ? `${rd.readiness.score}/100 · ${rd.readiness.label}` : rd.readiness.label}
                  </Badge>
                </div>
                {rd.readiness.estimated ? (
                  <>
                    {rd.readiness.score != null && (
                      <div className="mb-2"><span className="stat-label">Estimated score</span><div className="metric-m">{rd.readiness.score}<span className="unit">/100</span></div>{rd.readiness.label && <div className="helper">{rd.readiness.label}</div>}</div>
                    )}
                    {Object.entries(rd.readiness.components || {}).length > 0 && (
                      <div className="flex flex-col gap-2 mb-2">
                        {Object.entries(rd.readiness.components).map(([k, v]) => (
                          <div className="macro-row" key={k}>
                            <span className="text-text2" style={{ whiteSpace: 'nowrap' }}>{COMP_LABELS[k] || k}</span>
                            <ProgressBar value={v} color={v >= 70 ? 'var(--ice)' : v >= 50 ? 'var(--warn)' : 'var(--bad)'} />
                            <span className="num font-semibold text-[13px]">{fmt(v)}</span>
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="helper">{rd.readiness.score != null ? 'Estimated from your recent logs — ' : ''}No full check-in logged yet. Use the check-in button on Today to calibrate sleep, soreness, energy and mood — this score feeds exercise autoregulation.</div>
                    {rd.readiness.advice && <div className="helper mt-2">{rd.readiness.advice}</div>}
                  </>
                ) : (
                  <>
                    <div className="flex flex-col gap-2">
                      {Object.entries(rd.readiness.components).map(([k, v]) => (
                        <div className="macro-row" key={k}>
                          <span className="text-text2" style={{ whiteSpace: 'nowrap' }}>{COMP_LABELS[k] || k}</span>
                          <ProgressBar value={v} color={v >= 70 ? 'var(--ice)' : v >= 50 ? 'var(--warn)' : 'var(--bad)'} />
                          <span className="num font-semibold text-[13px]">{fmt(v)}</span>
                        </div>
                      ))}
                    </div>
                    <div className="helper mt-3">{rd.readiness.advice}</div>
                  </>
                )}
                <div className="helper mt-2">ACWR = 7-day session load ÷ average weekly load over 28 days. 0.8–1.3 is the sweet spot; above 1.5 is a spike.</div>
              </Card>
            )}

            {lab && (
              <Card>
                <div className="card-head">
                  <div className="card-title">Model registry</div>
                  <ChartLineUp size={18} className="tone-ice" />
                </div>
                <div className="grid gap-2">
                  {lab.models.map((m) => (
                    <div key={m.key} className="model-card card card-tight">
                      <div className="model-card__head">
                        <div>
                          <div className="text-[14px] font-semibold">{m.name}</div>
                          <div className="model-card__method">{m.method}</div>
                        </div>
                        <Badge tone={m.status === 'calibrated' ? 'ice' : m.status === 'calibrating' ? 'neutral' : 'info'}>{m.status}</Badge>
                      </div>
                      <div className="model-card__detail">{m.detail}</div>
                      <div className="model-card__inputs">{m.inputs.map((i) => <span key={i}>{i}</span>)}</div>
                    </div>
                  ))}
                </div>
              </Card>
            )}

            <Card>
              <div className="card-title mb-2">Anti-plateau protocol</div>
              <div className="flex flex-col gap-2 text-[12.5px] text-text2 leading-relaxed">
                <div><b className="text-text">3-week rule.</b> Call a plateau only after 3 straight weeks of: flat 7-day weight average AND unchanged waist AND unchanged photos AND lifts not moving.</div>
                <div><b className="text-text">Fix order — one thing at a time.</b> 1. Sleep &amp; recovery → 2. Log accuracy → 3. Move more (+1,500 steps or 20-min incline walk) → 4. Trim 100–150 kcal (keep protein fixed) → 5. Swap exercise variation/rep range for 4 weeks or deload.</div>
                <div><b className="text-text">Recovery flags.</b> Sharp joint pain, no morning energy for 3+ days, resting HR up or lifts dropping for 2 weeks → deload or add ~150 kcal.</div>
              </div>
            </Card>

            <Card>
              <div className="card-title mb-2">How to keep the models honest</div>
              <div className="flex flex-col gap-2 text-[12.5px] text-text2 leading-relaxed">
                <div className="flex gap-2"><CheckCircle size={15} className="tone-ok" style={{ flexShrink: 0, marginTop: 2 }} />Weigh in most mornings; one clean 7-day average beats any single number.</div>
                <div className="flex gap-2"><CheckCircle size={15} className="tone-ok" style={{ flexShrink: 0, marginTop: 2 }} />Log food on 6–7 days per week; partial days bias TDEE upward.</div>
                <div className="flex gap-2"><CheckCircle size={15} className="tone-ok" style={{ flexShrink: 0, marginTop: 2 }} />Log RIR on every working set — next-session targets depend on it.</div>
                <div className="flex gap-2"><Info size={15} className="tone-info" style={{ flexShrink: 0, marginTop: 2 }} />All estimates are statistical guides, not medical advice. Numbers are local to your PC.</div>
              </div>
            </Card>
          </div>
        </div>
      </div>

      <Sheet
        open={briefOpen}
        onClose={() => setBriefOpen(false)}
        title="Weekly Body Lab review"
        wide
        footer={<Button variant="primary" block loading={briefSaving} onClick={saveBrief} icon={<Check size={17} weight="bold" />}>Save weekly review</Button>}
      >
        {briefQ.data && (() => {
          const b = briefQ.data.brief
          return (
            <div className="stack">
              <p className="helper" style={{ marginTop: -4 }}>Week of {b.week_start} → {b.week_end}. Read the wins, pick one change, and decide how you'll test it. Saved to this week's review.</p>
              <div className="card card-warm">
                <div className="overline mb-2" style={{ color: 'var(--sun)' }}>What went well</div>
                <div className="flex flex-col gap-1.5">
                  {b.wins.map((w, i) => <div key={i} className="flex items-start gap-2 text-[13.5px]"><Check size={15} className="tone-ok" style={{ flexShrink: 0, marginTop: 2 }} /><span>{w}</span></div>)}
                </div>
              </div>
              {b.warnings.length > 0 && (
                <div className="card card-tight">
                  <div className="overline mb-1">Watch list</div>
                  {b.warnings.map((w, i) => <div key={i} className="helper" style={{ color: 'var(--warn)' }}>{w}</div>)}
                </div>
              )}
              <div>
                <div className="overline mb-2">Pick one priority for next week</div>
                <div className="flex flex-wrap gap-2">
                  {b.priorities.map((pr) => (
                    <button key={pr.key} type="button" className={`chip ${briefPriority === pr.key ? 'active' : ''}`} onClick={() => choosePriority(pr.key)}>
                      {pr.label}
                    </button>
                  ))}
                </div>
              </div>
              <Field label="One change I will make" helper="Keep it small enough to do on a bad day.">
                <Textarea value={briefChange} onChange={(e) => setBriefChange(e.target.value)} placeholder="e.g. Add a 35 g protein breakfast on weekdays." />
              </Field>
              <Field label="How I'll know it worked / note to self">
                <Textarea value={briefNote} onChange={(e) => setBriefNote(e.target.value)} placeholder="e.g. Protein hits 5/7 days; no late-night grazing." />
              </Field>
              <div className="helper">This is a self-review, not a score. Life happens — the review is where you adjust the plan instead of quitting it.</div>
            </div>
          )
        })()}
      </Sheet>
    </div>
  )
}
