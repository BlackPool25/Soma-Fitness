import { useMemo, useState } from 'react'
import {
  Bicycle, Clock, Flame, Footprints, PersonSimpleRun, PersonSimpleWalk, Plus, Stairs, Trash, TrendUp,
} from '@phosphor-icons/react'
import { BarChart, Sparkline } from '../components/charts'
import DailyCheckinSheet from '../components/DailyCheckin'
import {
  Badge, Button, Card, Empty, Field, Input, PageHeader, Segmented, Sheet, Skeleton, Textarea,
} from '../components/ui'
import { useQuickAdd } from '../components/QuickAdd'
import { useFetch } from '../lib/useFetch'
import { del, errorMessage, post, todayISO } from '../lib/api'
import { CARDIO_TYPES, cardioLabel, dateLabel, fmt, fmt1, minutesToHm, shortDay, signed, WEEKDAYS } from '../lib/format'
import { useToast } from '../state/AppContext'

interface CardioLog {
  id: number; date: string; type: string; duration_min: number; distance_km: number | null;
  incline_pct: number | null; speed_kmh?: number | null; calories: number | null; avg_hr: number | null; notes: string
}

interface Stats {
  totals: { sessions: number; duration_min: number; distance_km: number; calories: number }
  week: { sessions: number; duration_min: number; distance_km: number; calories: number }
  by_type: Record<string, { sessions: number; duration_min: number; distance_km: number; calories: number }>
  logs: CardioLog[]
  steps_avg: number
  steps_series: Array<{ date: string; steps: number | null }>
  weekly: Array<{ week: string; duration_min: number; calories: number; distance_km: number }>
  best_run: (CardioLog & { predictions: { display?: string; vdot: number; predictions: Record<string, { display: string; riegel_display: string }> } }) | null
  predictions: { vdot: number; pace_per_km: string; predictions: Record<string, { display: string; riegel_display: string }> } | null
  suggestion?: { text: string; target_min_week?: number; minutes_last_7d?: number; minutes_last_14d?: number; sessions_last_14d?: number } | string | null
  vdot_trend?: Array<{ date: string; vdot: number }>
}

function TypeIcon({ type, size = 18 }: { type: string; size?: number }) {
  if (type === 'run') return <PersonSimpleRun size={size} />
  if (type === 'cycle') return <Bicycle size={size} />
  if (type === 'stairs') return <Stairs size={size} />
  if (type === 'incline_walk' || type === 'walk') return <PersonSimpleWalk size={size} />
  return <Flame size={size} />
}

export default function Cardio() {
  const { toast } = useToast()
  const { version, bumpVersion } = useQuickAdd()
  const today = todayISO()
  const statsQ = useFetch<Stats>('/api/cardio/stats?days=90', [version])
  const [addOpen, setAddOpen] = useState(false)
  const [stepsOpen, setStepsOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [type, setType] = useState('incline_walk')
  const [duration, setDuration] = useState('25')
  const [distance, setDistance] = useState('')
  const [incline, setIncline] = useState('10')
  const [speed, setSpeed] = useState('6')
  const [avgHr, setAvgHr] = useState('')
  const [notes, setNotes] = useState('')
  const [date, setDate] = useState(today)

  const stats = statsQ.data
  const stepsChart = useMemo(() => (stats?.steps_series || []).slice(-14).map((s, i, arr) => ({
    label: shortDay(s.date), value: s.steps || 0, highlight: i === arr.length - 1,
  })), [stats])

  function openAdd(t: string = 'incline_walk') {
    setType(t); setDuration('25'); setDistance(''); setIncline(t === 'incline_walk' ? '9' : '')
    setSpeed(t === 'incline_walk' ? '6' : t === 'walk' ? '4.2' : t === 'run' ? '9' : '')
    setAvgHr(''); setNotes(''); setDate(today)
    setAddOpen(true)
  }

  function openWalk96() {
    setType('incline_walk'); setDuration('25'); setDistance(''); setIncline('9'); setSpeed('6')
    setAvgHr(''); setNotes('Life Fitness treadmill — 9 incline / 6 speed'); setDate(today)
    setAddOpen(true)
  }

  async function saveCardio() {
    const d = parseFloat(duration)
    if (!(d > 0)) { toast('Enter duration in minutes', 'warn'); return }
    setBusy(true)
    try {
      await post('/api/cardio/logs', {
        date, type, duration_min: d,
        distance_km: distance ? parseFloat(distance) : null,
        incline_pct: incline ? parseFloat(incline) : null,
        speed_kmh: speed ? parseFloat(speed) : null,
        avg_hr: avgHr ? parseFloat(avgHr) : null,
        notes,
      })
      toast(`${cardioLabel(type)} logged`, 'ok')
      setAddOpen(false)
      statsQ.refetch(); bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function removeLog(id: number) {
    try {
      await del(`/api/cardio/logs/${id}`)
      toast('Cardio entry deleted', 'info')
      statsQ.refetch(); bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  if (statsQ.loading && !stats) {
    return <div className="page"><PageHeader title="Cardio" sub="Loading activity…" /><div className="stack"><Skeleton height={100} /><Skeleton height={220} /></div></div>
  }
  if (statsQ.error && !stats) return <div className="page"><PageHeader title="Cardio" /><Empty title="Could not load cardio">{statsQ.error}</Empty></div>
  if (!stats) return null

  const p = stats.predictions
  const needDistance = type === 'run' || type === 'walk' || type === 'incline_walk' || type === 'cycle'

  return (
    <div className="page">
      <PageHeader
        kicker="Conditioning"
        title="Cardio"
        sub="Incline walks, runs, steps and race projections"
        actions={
          <>
            <Button variant="secondary" size="sm" icon={<PersonSimpleWalk size={16} />} onClick={openWalk96}>9/6 walk</Button>
            <Button variant="secondary" size="sm" icon={<Footprints size={16} />} onClick={() => setStepsOpen(true)}>Steps</Button>
            <Button variant="primary" size="sm" icon={<Plus size={16} weight="bold" />} onClick={() => openAdd('incline_walk')}>Log cardio</Button>
          </>
        }
      />

      <div className="stack">
        <div className="tile-row">
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">This week</span><Clock size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{minutesToHm(stats.week.duration_min)}</div>
            <div className="mini-tile__sub">{stats.week.sessions} session{stats.week.sessions === 1 ? '' : 's'}</div>
          </div>
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Distance</span><TrendUp size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{fmt1(stats.week.distance_km)}<span className="unit">km</span></div>
            <div className="mini-tile__sub">this week</div>
          </div>
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Cardio kcal</span><Flame size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{fmt(stats.week.calories)}</div>
            <div className="mini-tile__sub">estimated this week</div>
          </div>
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Avg steps</span><Footprints size={17} className="tone-info" /></div>
            <div className="mini-tile__value">{stats.steps_avg ? fmt(stats.steps_avg) : '—'}</div>
            <div className="mini-tile__sub">logged days · target 9k</div>
          </div>
        </div>

        <div className="split">
          <div className="stack">
            <Card>
              <div className="card-head">
                <div>
                  <div className="card-title">Steps · last 14 logged days</div>
                  <div className="helper">NEAT is the quiet fat-loss engine — 8–10k/day protects your deficit without eating recovery.</div>
                </div>
                <Button variant="secondary" size="sm" icon={<Footprints size={15} />} onClick={() => setStepsOpen(true)}>Update</Button>
              </div>
              {stepsChart.some((d) => d.value > 0) ? (
                <BarChart data={stepsChart} height={170} formatValue={(v) => fmt(v / 1000, 1)} unit="k" color="var(--info)" />
              ) : (
                <Empty title="No step logs yet">Add today's step count — it feeds the readiness and calorie picture.</Empty>
              )}
            </Card>

            <Card>
              <div className="card-head">
                <div>
                  <div className="card-title">Activity log</div>
                  <div className="helper">{stats.totals.sessions} entries in 90 days · {minutesToHm(stats.totals.duration_min)} total</div>
                </div>
                <Button variant="secondary" size="sm" icon={<Plus size={15} />} onClick={() => openAdd('incline_walk')}>Add</Button>
              </div>
              {stats.logs.length === 0 ? (
                <Empty title="No cardio logged">Log an incline walk or run — Life Fitness treadmill: 20–25 min, 8–12% incline, 3.5–4.5 km/h, conversational pace.</Empty>
              ) : (
                <div className="list">
                  {stats.logs.slice(0, 12).map((l) => {
                    const pace = l.distance_km && l.duration_min ? l.duration_min / l.distance_km : null
                    return (
                      <div key={l.id} className="list-row">
                        <div className="avatar" style={{ borderRadius: 10 }}><TypeIcon type={l.type} size={17} /></div>
                        <div className="flex-1 min-w-0">
                          <div className="text-[13.5px] font-medium">{cardioLabel(l.type)} <span className="dim font-normal">· {l.date.slice(5)}</span></div>
                          <div className="helper">
                            {minutesToHm(l.duration_min)}
                            {l.distance_km ? ` · ${fmt1(l.distance_km)} km` : ''}
                            {pace ? ` · ${fmt(pace, 1)} min/km` : ''}
                            {l.incline_pct ? ` · ${l.incline_pct}% incline` : ''}
                            {l.speed_kmh ? ` · ${fmt1(l.speed_kmh)} km/h` : ''}
                            {l.avg_hr ? ` · ${l.avg_hr} bpm` : ''}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="num font-bold text-[16px]">{l.calories ? fmt(l.calories) : '—'}<span className="unit">kcal</span></div>
                          <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label="Delete cardio entry" onClick={() => removeLog(l.id)}><Trash size={14} /></button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </Card>

            <Card>
              <div className="card-head">
                <div>
                  <div className="card-title">Weekly duration</div>
                  <div className="helper">Cardio minutes per week</div>
                </div>
              </div>
              {stats.weekly.length ? (
                <BarChart data={stats.weekly.slice(-10).map((w, i, arr) => ({ label: shortDay(w.week), value: w.duration_min, highlight: i === arr.length - 1 }))} height={150} formatValue={(v) => `${Math.round(v)}m`} />
              ) : <div className="helper">No cardio yet.</div>}
            </Card>
          </div>

          <div className="stack">
            <Card className={p ? 'card-feature' : ''}>
              <div className="card-head">
                <div>
                  <div className="card-title">Run projection</div>
                  <div className="helper">Daniels VDOT equivalent race times from your best logged run</div>
                </div>
                {p && <Badge tone="ice">VDOT {fmt1(p.vdot)}</Badge>}
              </div>
              {!p ? (
                <Empty title="No run data yet">Log a run with distance and time (at least 1 km) — the model converts it to equivalent 5K, 10K, half and marathon times.</Empty>
              ) : (
                <>
                  <div className="pred-grid">
                    {(['5k', '10k', 'half', 'marathon'] as const).map((k) => (
                      <div className="pred" key={k}>
                        <div className="pred__label">{k === 'half' ? 'Half' : k === 'marathon' ? 'Marathon' : k.toUpperCase()}</div>
                        <div className="pred__time">{p.predictions[k]?.display || '—'}</div>
                        <div className="pred__sub">Riegel {p.predictions[k]?.riegel_display || '—'}</div>
                      </div>
                    ))}
                  </div>
                  <p className="helper mt-3">
                    From {stats.best_run ? `${fmt1(stats.best_run.distance_km || 0)} km in ${minutesToHm(stats.best_run.duration_min)} on ${stats.best_run.date}` : 'best run'} · pace {p.pace_per_km}/km.
                    VDOT uses the Daniels–Gilbert oxygen-cost model; projections assume similar training. They are pacing guides, not guarantees.
                  </p>
                </>
              )}
            </Card>

            {stats.suggestion && (
              <Card className="card-warm">
                <div className="card-title mb-2">Suggested next step</div>
                <p className="text-[13.5px] text-text2 leading-relaxed">{typeof stats.suggestion === 'string' ? stats.suggestion : stats.suggestion.text}</p>
              </Card>
            )}
            {stats.vdot_trend && stats.vdot_trend.length > 0 && (
              <Card>
                <div className="card-head">
                  <div>
                    <div className="card-title">VDOT trend</div>
                    <div className="helper">Estimated fitness from logged runs over time</div>
                  </div>
                  <Badge tone="ice">VDOT {fmt1(stats.vdot_trend[stats.vdot_trend.length - 1].vdot)}</Badge>
                </div>
                {stats.vdot_trend.length > 1 && <Sparkline values={stats.vdot_trend.map((t) => t.vdot)} width={520} height={56} />}
                <div className="list mt-2">
                  {[...stats.vdot_trend].reverse().slice(0, 6).map((t, i) => (
                    <div key={`${t.date}-${i}`} className="list-row" style={{ padding: '6px 0' }}>
                      <span className="flex-1 text-[13px] text-text2">{t.date.slice(5)}</span>
                      <span className="num font-semibold text-[13px]">VDOT {fmt1(t.vdot)}</span>
                    </div>
                  ))}
                </div>
              </Card>
            )}

            <Card>
              <div className="card-title mb-2">Your cardio blueprint</div>
              <div className="list">
                <div className="list-row">
                  <div className="avatar" style={{ borderRadius: 10 }}><PersonSimpleWalk size={17} /></div>
                  <div className="flex-1"><div className="text-[13.5px] font-medium">9 / 6 incline treadmill walk</div><div className="helper">20–30 min · 9 incline / 6 speed · 3–4×/week · RPE 6–7. First 3 min: 4–5 incline / 5 speed, then up to 9/6. After lifting; never before leg day. Life Fitness treadmill: Incline ↑ / Speed ↑.</div></div>
                </div>
                <div className="list-row">
                  <div className="avatar" style={{ borderRadius: 10 }}><Footprints size={17} /></div>
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Daily steps</div><div className="helper">8,000–10,000/day. Two 10-minute walks after lunch and dinner cover most of it.</div></div>
                </div>
                <div className="list-row">
                  <div className="avatar" style={{ borderRadius: 10 }}><PersonSimpleRun size={17} /></div>
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Running</div><div className="helper">Optional. Keep hard runs away from leg day or after upper-body sessions; log distance + time to refine race predictions.</div></div>
                </div>
              </div>
            </Card>

            <Card className="card-quiet card-warm">
              <div className="card-title mb-2">Steps & gut check</div>
              <p className="helper">Walking burns roughly 4–6 kcal per minute at 80–90 kg plus ~1 km per 1,300 steps. Those calories show up in your weight trend and adaptive TDEE over time — steps are not an input to the readiness score. Log steps so daily activity coaching stays accurate, and use Steps to update today's count or check in.</p>
            </Card>
          </div>
        </div>
      </div>

      <Sheet
        open={addOpen}
        onClose={() => setAddOpen(false)}
        title="Log cardio"
        footer={<Button variant="primary" block loading={busy} onClick={saveCardio}>Save cardio</Button>}
      >
        <div className="stack">
          <div className="field">
            <span className="label">Activity</span>
            <div className="activity-type-grid">
              {CARDIO_TYPES.map((c) => (
                <button key={c.key} type="button" className={`type-tile ${type === c.key ? 'active' : ''}`} onClick={() => setType(c.key)}>
                  <TypeIcon type={c.key} size={20} />
                  <span>{c.label}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="form-grid">
            <Field label="Date"><Input type="date" value={date} max={today} onChange={(e) => setDate(e.target.value)} /></Field>
            <Field label="Duration (min)"><Input type="number" inputMode="decimal" value={duration} onChange={(e) => setDuration(e.target.value)} /></Field>
            {needDistance && (
              <Field label="Distance (km)" helper={type === 'run' ? 'Required for pace & race projections' : 'Optional'}>
                <Input type="number" inputMode="decimal" step="0.1" value={distance} onChange={(e) => setDistance(e.target.value)} placeholder="e.g. 5.0" />
              </Field>
            )}
            {type === 'incline_walk' && (
              <>
                <Field label="Incline (%)"><Input type="number" inputMode="decimal" value={incline} onChange={(e) => setIncline(e.target.value)} placeholder="e.g. 9" /></Field>
                <Field label="Speed (km/h)"><Input type="number" inputMode="decimal" step="0.1" value={speed} onChange={(e) => setSpeed(e.target.value)} placeholder="e.g. 6" /></Field>
              </>
            )}
            {(type === 'walk' || type === 'run') && (
              <Field label="Speed (km/h)"><Input type="number" inputMode="decimal" step="0.1" value={speed} onChange={(e) => setSpeed(e.target.value)} placeholder="e.g. 6" /></Field>
            )}
            <Field label="Average heart rate" helper="Optional">
              <Input type="number" inputMode="numeric" value={avgHr} onChange={(e) => setAvgHr(e.target.value)} placeholder="bpm" />
            </Field>
          </div>
          <Field label="Notes (optional)"><Textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Treadmill program, how it felt…" /></Field>
          <p className="helper">If you leave calories blank, Soma estimates them from your weight, speed, incline and duration with ACSM equations.</p>
        </div>
      </Sheet>

      <DailyCheckinSheet open={stepsOpen} onClose={() => setStepsOpen(false)} date={today} onSaved={() => { statsQ.refetch(); bumpVersion() }} />
    </div>
  )
}
