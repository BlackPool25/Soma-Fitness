import { useEffect, useMemo, useRef, useState } from 'react'
import {
  Camera, Plus, Scales, Trash, TrendDown, TrendUp, WarningCircle,
} from '@phosphor-icons/react'
import { TrajectoryChart, Sparkline } from '../components/charts'
import {
  Badge, Button, Card, Empty, Field, Input, PageHeader, ProgressBar, Segmented, Sheet, Skeleton,
} from '../components/ui'
import { useQuickAdd } from '../components/QuickAdd'
import { useFetch, useDebounced } from '../lib/useFetch'
import { api, errorMessage, post, todayISO } from '../lib/api'
import { fmt, fmt1, minutesToHm, signed } from '../lib/format'
import { compressImageFile } from '../lib/image'
import { useAuth, useToast } from '../state/AppContext'
import type { Forecast } from '../lib/types'

interface Analysis {
  date: string
  latest: {
    weight_kg: number | null; trend_weight_kg: number; bodyfat_pct: number | null; bodyfat_range?: [number, number] | null; bodyfat_method?: string | null; lean_mass_kg: number | null;
    fat_mass_kg: number | null; bmi: number | null; ffmi: number | null; category: string | null; waist_cm: number | null; neck_cm: number | null
  }
  bodycomp: { method: string; method_label?: string; bodyfat_range?: [number, number] | null; fallback?: boolean }
  start_weight_kg: number
  goal_weight_kg: number
  goal_progress_pct: number | null
  estimate: { adaptive_tdee: number; tdee_ci: [number, number]; rate_kg_wk: number; confidence: string; paired_days: number }
  recommendation: { calories: number; low: number; high: number; expected_rate_kg_wk: number; tdee_used: number }
  forecast: Forecast
  series: Array<{ date: string; weight: number | null; trend: number; tdee: number; waist: number | null }>
  waist_series: Array<{ date: string; waist_cm: number }>
  measurements: { latest: Record<string, number | null>; first: Record<string, number | null> }
  training_days: number
}

interface Photo { id: number; date: string; angle: string; filename: string; notes: string; url: string }

const MEASURE_LABELS: Array<[string, string]> = [
  ['weight_kg', 'Weight'], ['waist_cm', 'Waist'], ['neck_cm', 'Neck'], ['hip_cm', 'Hip'],
  ['chest_cm', 'Chest'], ['arm_cm', 'Arm'], ['forearm_cm', 'Forearm'], ['thigh_cm', 'Thigh'], ['calf_cm', 'Calf'],
]

export default function Body() {
  const { toast } = useToast()
  const { profile } = useAuth()
  const { version, bumpVersion } = useQuickAdd()
  const today = todayISO()
  const analysisQ = useFetch<Analysis>(`/api/body/analysis?date=${today}`, [version])
  const photosQ = useFetch<{ photos: Photo[] }>('/api/body/photos', [version])
  const [measureOpen, setMeasureOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [form, setForm] = useState<Record<string, string>>({ date: today })
  const [calories, setCalories] = useState<number>(profile?.target_calories || 2200)
  const [weeks, setWeeks] = useState(12)
  const debCal = useDebounced(calories, 350)
  const debWeeks = useDebounced(weeks, 350)
  const scenQ = useFetch<{ forecast: Forecast }>(`/api/body/forecast?weeks=${debWeeks}&calories=${debCal}`, [debCal, debWeeks, version])
  const [angle, setAngle] = useState('front')
  const [photoDate, setPhotoDate] = useState(today)
  const [photoFile, setPhotoFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (profile?.target_calories) setCalories(profile.target_calories)
  }, [profile?.target_calories])

  const analysis = analysisQ.data
  const hist = useMemo(() => (analysis?.series || []).slice(-70).map((s) => ({ date: s.date, weight: s.weight, trend: s.trend })), [analysis])
  const forecastWeekly = analysis?.forecast.weekly || []
  const scen = scenQ.data?.forecast

  function openMeasure() {
    // Start blank so opening the sheet to log waist/neck never re-submits a phantom weigh-in.
    setForm({ date: today })
    setMeasureOpen(true)
  }

  async function saveMeasure() {
    const payload: Record<string, unknown> = { date: form.date || today }
    let any = false
    for (const [k] of MEASURE_LABELS) {
      const v = parseFloat(form[k] || '')
      if (!Number.isNaN(v) && v > 0) { payload[k] = v; any = true }
    }
    if (!any) { toast('Enter at least one measurement', 'warn'); return }
    setBusy(true)
    try {
      await post('/api/body/logs', payload)
      toast('Measurements saved — trend & forecast updated', 'ok')
      setMeasureOpen(false)
      analysisQ.refetch(); bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function uploadPhoto() {
    if (!photoFile) { toast('Choose a photo first', 'warn'); return }
    setUploading(true)
    try {
      const fd = new FormData()
      // Resize/re-encode to JPEG before upload: Android camera photos are often >8 MB and HEIC may not render in browsers.
      const compressed = await compressImageFile(photoFile, 1600, 0.85)
      fd.append('file', compressed, compressed.name)
      fd.append('date', photoDate || today)
      fd.append('angle', angle)
      await api('/api/body/photos', { method: 'POST', body: fd })
      toast('Progress photo saved', 'ok')
      setPhotoFile(null)
      if (fileRef.current) fileRef.current.value = ''
      photosQ.refetch()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setUploading(false)
    }
  }

  async function deletePhoto(id: number) {
    try {
      await api(`/api/body/photos/${id}`, { method: 'DELETE' })
      toast('Photo deleted', 'info')
      photosQ.refetch()
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  if (analysisQ.loading && !analysis) {
    return <div className="page"><PageHeader title="Body" sub="Loading composition…" /><div className="stack"><Skeleton height={300} /><Skeleton height={180} /></div></div>
  }
  if (analysisQ.error && !analysis) return <div className="page"><PageHeader title="Body" /><Empty title="Could not load body lab">{analysisQ.error}</Empty></div>
  if (!analysis) return null

  const l = analysis.latest
  const weightDelta = l.weight_kg != null && analysis.start_weight_kg ? l.weight_kg - analysis.start_weight_kg : null
  const waistLatest = analysis.measurements.latest.waist_cm
  const waistFirst = analysis.measurements.first.waist_cm
  const waistDelta = waistLatest != null && waistFirst != null ? waistLatest - waistFirst : null

  return (
    <div className="page">
      <PageHeader
        kicker="Composition lab"
        title="Body"
        sub="Composition, trajectory forecast and progress photos"
        actions={
          <Button variant="primary" icon={<Plus size={17} weight="bold" />} onClick={openMeasure}>Log measurements</Button>
        }
      />

      <div className="stack">
        <div className="body-hero">
          <Card className="card-feature">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="overline">Trajectory · trend weight</div>
                <div className="weight-big mt-2">
                  <span className="metric-xl">{fmt1(l.trend_weight_kg)}</span><span className="unit" style={{ fontSize: 16 }}>kg</span>
                </div>
                <div className="flex flex-wrap gap-2 mt-2 items-center">
                  {l.weight_kg != null && <Badge>Scale {fmt1(l.weight_kg)} kg</Badge>}
                  <Badge tone={analysis.estimate.rate_kg_wk < -0.15 ? 'ok' : 'neutral'}>{signed(analysis.estimate.rate_kg_wk, 2)} kg/wk</Badge>
                  <span className="helper">Goal {fmt1(analysis.goal_weight_kg)} kg · {analysis.goal_progress_pct != null ? `${fmt(analysis.goal_progress_pct)}% there` : ''}</span>
                </div>
              </div>
              <div className="text-right">
                <div className="overline">12-week projection</div>
                <div className="metric-m mt-1">{fmt1(analysis.forecast.end.weight)}<span className="unit">kg</span></div>
                <div className="helper">{fmt1(analysis.forecast.end.low)}–{fmt1(analysis.forecast.end.high)} kg · {fmt1(analysis.forecast.end.bf_pct)}% BF</div>
              </div>
            </div>
            <div className="mt-4">
              <TrajectoryChart history={hist} forecast={forecastWeekly} goal={analysis.goal_weight_kg} height={260} />
            </div>
            <div className="helper mt-2 flex flex-wrap items-center gap-x-4 gap-y-1">
              <span><b className="text-text">Dots</b> = scale readings</span>
              <span><b className="text-ice">Solid</b> = Kalman trend</span>
              <span><b className="text-ice">Dashed cone</b> = forecast p10–p90</span>
              <span><b className="tone-warn">Goal line</b> = destination</span>
            </div>
          </Card>

          <div className="stack">
            <Card>
              <div className="card-head">
                <div className="card-title">Composition</div>
                <Badge tone="ice">{analysis.bodycomp.method_label || (analysis.bodycomp.method === 'navy' ? 'US Navy tape' : 'BMI estimate')}</Badge>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <div className="stat-label">Body fat</div>
                  <div className="metric-l">{l.bodyfat_pct != null ? fmt1(l.bodyfat_pct) : '—'}<span className="unit">%</span></div>
                  {l.bodyfat_range && <div className="helper">± range {fmt1(l.bodyfat_range[0])}–{fmt1(l.bodyfat_range[1])}%</div>}
                </div>
                <div>
                  <div className="stat-label">Lean mass</div>
                  <div className="metric-l">{l.lean_mass_kg != null ? fmt1(l.lean_mass_kg) : '—'}<span className="unit">kg</span></div>
                </div>
                <div>
                  <div className="stat-label">Fat mass</div>
                  <div className="metric-m">{l.fat_mass_kg != null ? fmt1(l.fat_mass_kg) : '—'}<span className="unit">kg</span></div>
                </div>
                <div>
                  <div className="stat-label">FFMI</div>
                  <div className="metric-m">{l.ffmi != null ? fmt1(l.ffmi) : '—'}</div>
                </div>
              </div>
              <div className="divider" />
              <div className="helper">
                BMI {l.bmi ?? '—'} ({l.category || '—'}). {analysis.bodycomp.method === 'navy'
                  ? 'US Navy circumference estimate (typically ±3–4% body fat) from weight, waist, neck and height. Tape error is larger than the formula precision.'
                  : 'BMI/Deurenberg fallback (roughly ±5–6% body fat). Add waist + neck measurements to use the US Navy tape estimate instead.'}
                {analysis.bodycomp.fallback && l.bodyfat_method ? ` Current fallback: ${l.bodyfat_method}.` : ''}
              </div>
              <Button variant="secondary" size="sm" className="mt-3" icon={<Scales size={15} />} onClick={openMeasure}>Add tape measurements</Button>
            </Card>

            <Card>
              <div className="card-head">
                <div className="card-title">Engine</div>
                <Badge tone={analysis.estimate.confidence === 'calibrated' ? 'ice' : analysis.estimate.confidence === 'building' ? 'info' : 'neutral'}>{analysis.estimate.confidence}</Badge>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <div className="stat-label">Adaptive TDEE</div>
                  <div className="metric-l">{fmt(analysis.estimate.adaptive_tdee)}<span className="unit">kcal</span></div>
                  <div className="helper">90% CI {fmt(analysis.estimate.tdee_ci[0])}–{fmt(analysis.estimate.tdee_ci[1])}</div>
                </div>
                <div>
                  <div className="stat-label">Model target</div>
                  <div className="metric-l">{fmt(analysis.recommendation.calories)}<span className="unit">kcal</span></div>
                  <div className="helper">~{fmt(analysis.recommendation.expected_rate_kg_wk, 2)} kg/wk</div>
                </div>
              </div>
              <div className="divider" />
              <div className="helper">
                {analysis.estimate.paired_days} paired days of intake + weight. The Kalman filter is {analysis.estimate.confidence === 'calibrated' ? 'locked onto your real maintenance.' : `still learning — ${Math.max(0, 21 - analysis.estimate.paired_days)} more paired days to fully calibrate.`}
              </div>
            </Card>
          </div>
        </div>

        {/* Tiles */}
        <div className="tile-row">
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Weight change</span><TrendDown size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{weightDelta != null ? signed(weightDelta, 1) : '—'}<span className="unit">kg</span></div>
            <div className="mini-tile__sub">since start {fmt1(analysis.start_weight_kg)} kg</div>
          </div>
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Waist change</span><TrendDown size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{waistDelta != null ? signed(waistDelta, 1) : '—'}<span className="unit">cm</span></div>
            <div className="mini-tile__sub">{waistLatest != null ? `now ${fmt1(waistLatest)} cm` : 'add waist tape'}</div>
          </div>
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Goal progress</span><TrendUp size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{analysis.goal_progress_pct != null ? fmt(analysis.goal_progress_pct) : '—'}<span className="unit">%</span></div>
            <div className="mini-tile__sub">{fmt1(Math.max(0, l.trend_weight_kg - analysis.goal_weight_kg))} kg to {fmt1(analysis.goal_weight_kg)}</div>
          </div>
          <div className="mini-tile">
            <div className="mini-tile__top"><span className="overline">Waist trend</span><Scales size={17} className="tone-ice" /></div>
            <div className="mini-tile__value">{fmt1(waistLatest)}<span className="unit">cm</span></div>
            <div className="mini-tile__sub">measured at navel</div>
          </div>
        </div>

        <div className="split">
          <div className="stack">
            <Card>
              <div className="card-head">
                <div>
                  <div className="card-title">Scenario planner</div>
                  <div className="helper">The model re-simulates 400 futures with your current TDEE, body fat and training days.</div>
                </div>
              </div>
              <div className="scenario-row">
                <span className="label">Calories</span>
                <input type="range" min={1500} max={3200} step={25} value={calories} onChange={(e) => setCalories(parseInt(e.target.value))} aria-label="Daily calories scenario" />
                <span className="num font-bold text-right">{fmt(calories)}</span>
              </div>
              <div className="scenario-row">
                <span className="label">Weeks</span>
                <input type="range" min={4} max={24} step={2} value={weeks} onChange={(e) => setWeeks(parseInt(e.target.value))} aria-label="Weeks scenario" />
                <span className="num font-bold text-right">{weeks} wk</span>
              </div>
              {scen ? (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4">
                    <div><div className="stat-label">{weeks} wk weight</div><div className="metric-m">{fmt1(scen.end.weight)}<span className="unit">kg</span></div></div>
                    <div><div className="stat-label">Range p10–p90</div><div className="metric-m" style={{ fontSize: 20 }}>{fmt1(scen.end.low)}–{fmt1(scen.end.high)}</div></div>
                    <div><div className="stat-label">Body fat</div><div className="metric-m">{fmt1(scen.end.bf_pct)}<span className="unit">%</span></div></div>
                    <div><div className="stat-label">Lean mass</div><div className="metric-m">{fmt1(scen.end.lean)}<span className="unit">kg</span></div></div>
                  </div>
                  <div className="mt-3">
                    <Sparkline values={scen.weekly.map((w) => w.weight)} width={560} height={58} />
                  </div>
                  <div className="helper mt-2">
                    {scen.intake_kcal < scen.tdee ? `Deficit ${fmt(scen.tdee - scen.intake_kcal)} kcal/day` : `Surplus ${fmt(scen.intake_kcal - scen.tdee)} kcal/day`} vs model TDEE {fmt(scen.tdee)}. Protein protection {scen.assumptions.protein_protected ? 'on' : 'off'} (assumes ≥1.6 g/kg and 3+ training days). Changes in body fat are estimates, not medical measurements.
                  </div>
                </>
              ) : (
                <div className="helper mt-4">Simulating…</div>
              )}
            </Card>

            <Card className="card-quiet">
              <div className="card-head">
                <div>
                  <div className="card-title">Tape measurements</div>
                  <div className="helper">Latest vs first log · measure every 2 weeks, same time of day</div>
                </div>
              </div>
              <div className="measure-grid">
                {MEASURE_LABELS.map(([key, label]) => {
                  const val = analysis.measurements.latest[key]
                  const first = analysis.measurements.first[key]
                  const delta = val != null && first != null ? val - first : null
                  return (
                    <div key={key} className="measure">
                      <div className="measure__label">{label}</div>
                      <div className="measure__val">{val != null ? `${fmt1(val)}` : '—'}<span className="unit">{key === 'weight_kg' ? 'kg' : 'cm'}</span></div>
                      <div className="measure__delta">{delta != null ? `${signed(delta, 1)} since first` : 'no delta yet'}</div>
                    </div>
                  )
                })}
              </div>
            </Card>
          </div>

          <div className="stack">
            <Card>
              <div className="card-head">
                <div>
                  <div className="card-title">Progress photos</div>
                  <div className="helper">Same light, same pose, every 2 weeks. Compare honestly.</div>
                </div>
                <Badge>{photosQ.data?.photos.length || 0}</Badge>
              </div>
              <div className="form-grid">
                <Field label="Photo">
                  <input ref={fileRef} type="file" accept="image/*" capture="environment" className="input"
                    style={{ paddingTop: 9 }} onChange={(e) => setPhotoFile(e.target.files?.[0] || null)} />
                </Field>
                <Field label="Date"><Input type="date" value={photoDate} max={today} onChange={(e) => setPhotoDate(e.target.value)} /></Field>
                <div className="field span-2">
                  <span className="label">Angle</span>
                  <Segmented value={angle} onChange={setAngle} ariaLabel="Photo angle"
                    options={[{ value: 'front', label: 'Front' }, { value: 'side', label: 'Side' }, { value: 'back', label: 'Back' }]} />
                </div>
              </div>
              <Button variant="primary" size="sm" className="mt-3" loading={uploading} icon={<Camera size={16} />} onClick={uploadPhoto}>Upload photo</Button>

              {(photosQ.data?.photos.length || 0) > 0 ? (
                <div className="gallery-grid mt-4">
                  {photosQ.data!.photos.map((p) => (
                    <div key={p.id} className="photo-tile">
                      <img src={p.url} alt={`${p.angle} progress photo ${p.date}`} loading="lazy" />
                      <span className="photo-tile__tag">{p.angle} · {p.date.slice(5)}</span>
                      <button type="button" className="photo-tile__del" aria-label="Delete photo" onClick={() => deletePhoto(p.id)}><Trash size={14} /></button>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="helper mt-4">No photos yet. Your first set becomes the baseline to compare against in 14 days.</p>
              )}
            </Card>

            <Card className="card-quiet card-warm">
              <div className="card-title mb-2">How the models read you</div>
              <div className="list">
                <div className="list-row">
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Kalman energy balance</div><div className="helper">Combines daily intake with smoothed scale weight to estimate your true TDEE.</div></div>
                </div>
                <div className="list-row">
                  <div className="flex-1"><div className="text-[13.5px] font-medium">Monte-Carlo trajectory</div><div className="helper">400 futures, adaptive thermogenesis (−18 kcal per kg lost), Forbes-style lean/fat partition.</div></div>
                </div>
                <div className="list-row">
                  <div className="flex-1"><div className="text-[13.5px] font-medium">US Navy + Deurenberg</div><div className="helper">Tape circumference formula for body fat; BMI estimate fallback until waist + neck are logged.</div></div>
                </div>
              </div>
              <p className="helper mt-2 flex items-start gap-1.5"><WarningCircle size={15} style={{ flexShrink: 0, marginTop: 1 }} /> Statistical estimates for self-tracking, not a diagnosis. Waist and trend direction matter more than any single number.</p>
            </Card>
          </div>
        </div>
      </div>

      <Sheet
        open={measureOpen}
        onClose={() => setMeasureOpen(false)}
        title="Log measurements"
        footer={<Button variant="primary" block loading={busy} onClick={saveMeasure}>Save measurements</Button>}
      >
        <div className="stack">
          <Field label="Date"><Input type="date" value={form.date || today} max={today} onChange={(e) => setForm((f) => ({ ...f, date: e.target.value }))} /></Field>
          <div className="form-grid">
            {MEASURE_LABELS.map(([key, label]) => (
              <Field key={key} label={`${label} (${key === 'weight_kg' ? 'kg' : 'cm'})`} helper={key === 'waist_cm' ? 'At navel, relaxed exhale' : key === 'neck_cm' ? 'Below larynx' : undefined}>
                <Input type="number" inputMode="decimal" step="0.1" value={form[key] || ''} placeholder={analysis.measurements.latest[key] != null ? `last ${fmt1(analysis.measurements.latest[key])}` : '—'}
                  onChange={(e) => setForm((f) => ({ ...f, [key]: e.target.value }))} />
              </Field>
            ))}
          </div>
          <p className="helper">Only the fields you fill are logged; blanks are ignored (no phantom weigh-in). Weight updates the trend; waist and neck unlock the tape body-fat estimate.</p>
        </div>
      </Sheet>
    </div>
  )
}
