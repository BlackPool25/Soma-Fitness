import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, Check, Lightning } from '@phosphor-icons/react'
import { useAuth, useToast } from '../state/AppContext'
import { useFetch } from '../lib/useFetch'
import { post, errorMessage } from '../lib/api'
import { Button, Card, Field, Input, Select } from '../components/ui'
import { BrandMark } from '../components/Shell'
import { clamp, fmt } from '../lib/format'
import type { Profile } from '../lib/types'

const KEY_LIFTS = [
  'Flat Barbell Bench Press', 'Incline Dumbbell Press', 'Seated Dumbbell Shoulder Press', 'Lat Pulldown',
  'Seated Cable Row', 'Leg Press', 'Leg Extension', 'Seated Leg Curl', 'Dumbbell Lateral Raise',
  'Hip Thrust', 'Dumbbell Romanian Deadlift', 'Rope Triceps Pushdown', 'EZ-Bar Curl',
]

interface BaseEntry { weight: string; reps: string; rir: string }

export default function Onboarding() {
  const { profile, setProfile } = useAuth()
  const { toast } = useToast()
  const navigate = useNavigate()
  const { data: exData } = useFetch<{ exercises: Array<{ id: number; name: string }> }>('/api/workouts/exercises')
  const exByName = useMemo(() => {
    const m = new Map<string, number>()
    for (const e of exData?.exercises || []) m.set(e.name, e.id)
    return m
  }, [exData])

  const [step, setStep] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [name, setName] = useState(profile?.name || '')
  const [sex, setSex] = useState(profile?.sex || 'male')
  const [age, setAge] = useState(String(profile?.age || 25))
  const [height, setHeight] = useState(String(profile?.height_cm || 175))
  const [activity, setActivity] = useState(profile?.activity_level || 'moderate')
  const [weight, setWeight] = useState(profile?.start_weight_kg ? String(profile.start_weight_kg) : '')
  const [waist, setWaist] = useState('')
  const [neck, setNeck] = useState('')
  const [hip, setHip] = useState('')
  const [goalWeight, setGoalWeight] = useState(String(profile?.goal_weight_kg || 75))
  const [rate, setRate] = useState(String(profile?.goal_rate_kg_wk || 0.5))
  const [targetCal, setTargetCal] = useState('')
  const [targetProtein, setTargetProtein] = useState('')
  const [baselines, setBaselines] = useState<Record<string, BaseEntry>>({})
  const [bedtime, setBedtime] = useState(profile?.bedtime || '22:45')
  const [wakeTime, setWakeTime] = useState(profile?.wake_time || '06:00')
  const [stepsTarget, setStepsTarget] = useState(String(profile?.steps_target || 9000))
  const [creatine, setCreatine] = useState(true)

  const preview = useMemo(() => {
    const w = parseFloat(weight) || 0
    const h = parseFloat(height) || 175
    const a = parseInt(age) || 25
    if (!w) return null
    const bmr = 10 * w + 6.25 * h - 5 * a + (sex === 'male' ? 5 : -161)
    const mult = activity === 'sedentary' ? 1.2 : activity === 'light' ? 1.375 : activity === 'very' ? 1.6 : activity === 'athlete' ? 1.725 : 1.5
    const tdee = bmr * mult
    const rRaw = parseFloat(rate)
    const r = Number.isNaN(rRaw) ? 0.5 : rRaw
    const delta = r > 0 ? clamp((r * 7700) / 7, 150, 700) : r < 0 ? -clamp(Math.abs(r * 7700) / 7, 100, 500) : 0
    const cals = clamp(Math.round((tdee - delta) / 10) * 10, 1400, 6000)
    const protein = Math.round(clamp(1.8 * w, 140, 175))
    const fat = Math.round(clamp(0.75 * w, 50, 80))
    const carbs = Math.round(Math.max(120, (cals - protein * 4 - fat * 9) / 4))
    return { bmr: Math.round(bmr), tdee: Math.round(tdee), cals, protein, fat, carbs }
  }, [weight, height, age, sex, activity, rate])

  function validateStep(): string | null {
    if (step === 0) {
      if (!(parseInt(age) >= 14 && parseInt(age) <= 90)) return 'Enter a valid age.'
      if (!(parseFloat(height) >= 120 && parseFloat(height) <= 230)) return 'Enter a valid height in cm.'
    }
    if (step === 1) {
      const w = parseFloat(weight)
      if (!(w >= 35 && w <= 250)) return 'Enter your current morning weight in kg (e.g. 80.0).'
    }
    if (step === 2) {
      const g = parseFloat(goalWeight)
      if (!(g >= 35 && g <= 250)) return 'Enter a goal weight in kg.'
    }
    return null
  }

  function next() {
    const err = validateStep()
    if (err) { setError(err); return }
    setError(null)
    setStep((s) => Math.min(4, s + 1))
  }

  async function submit() {
    setError(null)
    setBusy(true)
    try {
      const baseItems = KEY_LIFTS.flatMap((n) => {
        const b = baselines[n]
        const exId = exByName.get(n)
        const w = parseFloat(b?.weight || '')
        if (!b || !exId || !(w > 0)) return []
        return [{
          exercise_id: exId, weight_kg: w,
          reps: parseInt(b.reps) || 8, rir: parseFloat(b.rir) >= 0 ? parseFloat(b.rir) : 2,
        }]
      })
      const body = {
        name: name.trim(), sex, age: parseInt(age), height_cm: parseFloat(height),
        weight_kg: parseFloat(weight), waist_cm: waist ? parseFloat(waist) : null,
        neck_cm: neck ? parseFloat(neck) : null, hip_cm: hip ? parseFloat(hip) : null,
        goal_weight_kg: parseFloat(goalWeight), goal_rate_kg_wk: parseFloat(rate),
        activity_level: activity, target_calories: targetCal ? parseFloat(targetCal) : null,
        protein_target_g: targetProtein ? parseFloat(targetProtein) : null,
        bedtime, wake_time: wakeTime, steps_target: parseInt(stepsTarget) || 9000,
        baselines: baseItems,
      }
      const res = await post<{ profile: Profile }>('/api/profile/onboarding', body)
      setProfile(res.profile)
      if (creatine) {
        try { await import('../lib/api').then(({ put }) => put('/api/daily/' + new Date().toISOString().slice(0, 10), { creatine: 1 })) } catch { /* non-fatal */ }
      }
      toast('Baseline locked. The models will calibrate as you log.', 'ok')
      navigate('/', { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const setBase = (lift: string, field: keyof BaseEntry, val: string) => {
    setBaselines((b) => {
      const prev = b[lift] || { weight: '', reps: '8', rir: '2' }
      return { ...b, [lift]: { ...prev, [field]: val } }
    })
  }

  return (
    <div className="onboarding">
      <div className="flex items-center justify-between gap-3">
        <div className="brand" style={{ padding: 0 }}>
          <BrandMark size={30} />
          <div>
            <div className="brand__word" style={{ fontSize: 22 }}>Soma</div>
            <span className="brand__tag">BASELINE SETUP</span>
          </div>
        </div>
        <span className="overline">Step {step + 1} / 5</span>
      </div>
      <div className="ob-steps" aria-hidden="true">
        {[0, 1, 2, 3, 4].map((i) => <span key={i} className={i <= step ? 'on' : ''} />)}
      </div>

      <Card className="ob-card reveal">
        {step === 0 && (
          <>
            <div className="overline">01 · Calibration</div>
            <h1 className="ob-title">First, the machine</h1>
            <p className="ob-sub">These details drive your BMR, calorie targets and body-composition estimate. You can edit them any time in Settings.</p>
            <div className="form-grid">
              <Field label="Name" className="span-2"><Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" /></Field>
              <Field label="Sex">
                <Select value={sex} onChange={(e) => setSex(e.target.value)}>
                  <option value="male">Male</option>
                  <option value="female">Female</option>
                </Select>
              </Field>
              <Field label="Age"><Input type="number" inputMode="numeric" value={age} onChange={(e) => setAge(e.target.value)} /></Field>
              <Field label="Height (cm)" helper="Without shoes."><Input type="number" inputMode="decimal" value={height} onChange={(e) => setHeight(e.target.value)} /></Field>
              <Field label="Daily activity" helper="Before adding workouts.">
                <Select value={activity} onChange={(e) => setActivity(e.target.value)}>
                  <option value="sedentary">Sedentary — desk / mostly sitting</option>
                  <option value="light">Light — some walking</option>
                  <option value="moderate">Moderate — college + walking</option>
                  <option value="very">Very active — on feet a lot</option>
                  <option value="athlete">Athlete</option>
                </Select>
              </Field>
            </div>
          </>
        )}

        {step === 1 && (
          <>
            <div className="overline">02 · Body baseline</div>
            <h1 className="ob-title">Today's starting point</h1>
            <p className="ob-sub">Step on the scale tomorrow morning after the toilet, before food or water. Tape measurements: waist at the navel, neck below the larynx, relaxed.</p>
            <div className="form-grid">
              <Field label="Current weight (kg)" helper="Required. Morning weigh-in is best.">
                <Input type="number" inputMode="decimal" step="0.1" value={weight} onChange={(e) => setWeight(e.target.value)} placeholder="e.g. 80.0" />
              </Field>
              <Field label="Waist (cm)" helper="At the navel, end of normal exhale.">
                <Input type="number" inputMode="decimal" step="0.1" value={waist} onChange={(e) => setWaist(e.target.value)} placeholder="e.g. 85" />
              </Field>
              <Field label="Neck (cm)" helper="Below the larynx, tape level.">
                <Input type="number" inputMode="decimal" step="0.1" value={neck} onChange={(e) => setNeck(e.target.value)} placeholder="e.g. 38" />
              </Field>
              <Field label="Hip (cm)" helper="Optional. Around the widest point.">
                <Input type="number" inputMode="decimal" step="0.1" value={hip} onChange={(e) => setHip(e.target.value)} placeholder="Optional" />
              </Field>
            </div>
          </>
        )}

        {step === 2 && (
          <>
            <div className="overline">03 · Trajectory</div>
            <h1 className="ob-title">Pick the destination</h1>
            <p className="ob-sub">The forecast model works from your trend weight and real maintenance calories. You can change the pace any time.</p>
            <div className="form-grid">
              <Field label="Goal weight (kg)"><Input type="number" inputMode="decimal" step="0.1" value={goalWeight} onChange={(e) => setGoalWeight(e.target.value)} /></Field>
              <Field label="Pace">
                <Select value={rate} onChange={(e) => setRate(e.target.value)}>
                  <option value="0.75">0.75 kg / week — aggressive loss</option>
                  <option value="0.5">0.5 kg / week — steady loss (recommended)</option>
                  <option value="0.25">0.25 kg / week — gentle loss</option>
                  <option value="0">0 kg / week — maintain</option>
                  <option value="-0.25">−0.25 kg / week — lean gain</option>
                </Select>
              </Field>
              <Field label="Protein override (g)" helper="Leave blank for auto (1.8 g/kg)." className="span-2">
                <Input type="number" inputMode="numeric" value={targetProtein} onChange={(e) => setTargetProtein(e.target.value)} placeholder={preview ? String(preview.protein) : 'auto'} />
              </Field>
            </div>
            {preview && (
              <div className="card card-hot" style={{ marginTop: 16, padding: 16 }}>
                <div className="overline" style={{ color: 'var(--ice)' }}>Starting calibration</div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-2">
                  <div><div className="stat-label">Calories</div><div className="stat-value">{targetCal || preview.cals}</div></div>
                  <div><div className="stat-label">Protein</div><div className="stat-value">{targetProtein || preview.protein}<span className="unit">g</span></div></div>
                  <div><div className="stat-label">Fat</div><div className="stat-value">{preview.fat}<span className="unit">g</span></div></div>
                  <div><div className="stat-label">Carbs</div><div className="stat-value">{preview.carbs}<span className="unit">g</span></div></div>
                </div>
                <p className="helper" style={{ marginTop: 10 }}>
                  Formula BMR {fmt(preview.bmr)} kcal · estimated maintenance {fmt(preview.tdee)} kcal. This is the prior — the adaptive TDEE model replaces it with your real data after 7–10 days of weigh-ins and food logs.
                </p>
              </div>
            )}
          </>
        )}

        {step === 3 && (
          <>
            <div className="overline">04 · Strength calibration</div>
            <h1 className="ob-title">Where are your lifts?</h1>
            <p className="ob-sub">Optional but powerful: enter a recent set you could do with ~2 reps left. Leave any lift blank and the first logged session calibrates it. Weight is total load (for dumbbells, one hand's weight as labelled).</p>
            <div className="baseline-grid">
              {KEY_LIFTS.map((lift) => {
                const b = baselines[lift] || { weight: '', reps: '8', rir: '2' }
                return (
                  <div key={lift} className="baseline-row">
                    <div className="baseline-row__name" style={{ fontSize: 13.5, fontWeight: 500 }}>{lift}</div>
                    <Input aria-label={`${lift} weight`} type="number" inputMode="decimal" placeholder="kg" value={b.weight} onChange={(e) => setBase(lift, 'weight', e.target.value)} />
                    <Input aria-label={`${lift} reps`} type="number" inputMode="numeric" placeholder="reps" value={b.reps} onChange={(e) => setBase(lift, 'reps', e.target.value)} />
                    <Input aria-label={`${lift} RIR`} type="number" inputMode="decimal" placeholder="RIR" value={b.rir} onChange={(e) => setBase(lift, 'rir', e.target.value)} />
                  </div>
                )
              })}
            </div>
            <p className="helper" style={{ marginTop: 10 }}>Columns: weight (kg) · reps · reps in reserve (how many reps were left). Example: 60 kg × 8 reps × RIR 2.</p>
          </>
        )}

        {step === 4 && (
          <>
            <div className="overline">05 · Routine & recovery</div>
            <h1 className="ob-title">Set the rhythm</h1>
            <p className="ob-sub">Your 5-day Soma plan is preloaded: Mon Upper A · Tue Lower A · Wed Rest · Thu Push · Fri Pull + Arms · Sat Lower B + Core · Sun Rest. Default gym slot: 5:00–6:30pm.</p>
            <div className="form-grid">
              <Field label="Bedtime" helper="Aim 7+ hours. For 5am walks, 10:15pm."><Input type="time" value={bedtime} onChange={(e) => setBedtime(e.target.value)} /></Field>
              <Field label="Wake time"><Input type="time" value={wakeTime} onChange={(e) => setWakeTime(e.target.value)} /></Field>
              <Field label="Daily step target"><Input type="number" inputMode="numeric" value={stepsTarget} onChange={(e) => setStepsTarget(e.target.value)} /></Field>
              <Field label="Creatine 3–5 g daily">
                <Select value={creatine ? 'yes' : 'no'} onChange={(e) => setCreatine(e.target.value === 'yes')}>
                  <option value="yes">Yes — already taking it</option>
                  <option value="no">Not yet</option>
                </Select>
              </Field>
            </div>
            <div className="bg-field border border-line rounded-xl p-3 mt-4 text-[13px] text-text2">
              <div className="flex items-center gap-2 text-text font-semibold mb-1"><Lightning size={16} className="text-ice" /> What happens next</div>
              Log today's weigh-in, a meal and your first session. After ~7 days of paired weigh-ins + calories, the Kalman filter locks onto your real TDEE and starts printing per-exercise targets. Reminders and home-screen notifications can be enabled in Settings once installed.
            </div>
          </>
        )}

        {error && <div className="error-text mt-3" role="alert">{error}</div>}
        <div className="ob-foot">
          <Button variant="ghost" icon={<ArrowLeft size={16} />} disabled={step === 0 || busy} onClick={() => { setError(null); setStep((s) => Math.max(0, s - 1)) }}>
            Back
          </Button>
          {step < 4 ? (
            <Button variant="primary" icon={<ArrowRight size={16} weight="bold" />} onClick={next}>Continue</Button>
          ) : (
            <Button variant="primary" loading={busy} icon={<Check size={17} weight="bold" />} onClick={submit}>Enter Soma</Button>
          )}
        </div>
      </Card>
      <p className="text-center dim text-xs mt-4">
        {profile?.sex === 'male' && waist && neck ? `Estimated body fat will appear after you save.` : `Estimates are educational, not medical advice.`}
      </p>
    </div>
  )
}
