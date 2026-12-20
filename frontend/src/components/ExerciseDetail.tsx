import { useFetch } from '../lib/useFetch'
import { fmt, fmt1, muscleLabel } from '../lib/format'
import type { Recommendation, PlanExercise } from '../lib/types'
import { Badge, Sheet, Skeleton, Empty, ProgressBar } from './ui'
import { Info, Trophy, WarningCircle, Barbell } from '@phosphor-icons/react'

interface HistorySession {
  session_id: number
  date: string
  e1rm: number
  top_weight: number
  top_reps: number
  top_rir: number
  volume: number
  sets: Array<{ set_number: number; weight_kg: number; reps: number; rir: number }>
}

interface ExDetail {
  exercise: {
    id: number; name: string; muscle_group: string; secondary: string; equipment: string; load_type: string;
    increment_kg: number; is_compound: number; cue: string; machine_setup: string
  }
  history: HistorySession[]
  trend: { sessions: number; slope_kg_wk: number; e1rm_now: number; e1rm_best: number; change_pct: number; plateau: boolean }
  baseline: { weight_kg: number; reps: number; rir: number } | null
  recommendation: Recommendation
}

export function actionTone(action: string): 'ember' | 'warn' | 'ok' | 'neutral' | 'info' {
  if (action === 'increase') return 'ok'
  if (action === 'decrease') return 'warn'
  if (action === 'hold') return 'info'
  return 'neutral'
}

export function actionLabel(action: string): string {
  if (action === 'increase') return 'Add load'
  if (action === 'decrease') return 'Reduce load'
  if (action === 'hold') return 'Hold load'
  return 'Calibrate'
}

export function targetText(ex: PlanExercise | { rep_min: number; rep_max: number; sets: number; recommendation: Recommendation }): string {
  const w = ex.recommendation.suggested_weight_kg
  const reps = ex.recommendation.targets?.length
    ? ex.recommendation.targets.map((t) => t.reps).join('/')
    : `${ex.rep_min}–${ex.rep_max}`
  if (w == null) return `Pick a load · ${reps} reps`
  return `${w} kg × ${reps}`
}

export default function ExerciseDetailSheet({ exerciseId, onClose }: { exerciseId: number | null; onClose: () => void }) {
  const { data, loading, error } = useFetch<ExDetail>(exerciseId ? `/api/workouts/exercise/${exerciseId}` : null, [exerciseId])
  const ex = data?.exercise
  const rec = data?.recommendation
  return (
    <Sheet open={exerciseId != null} onClose={onClose} title={ex?.name || 'Exercise'} wide>
      {loading && !data && <div className="stack"><Skeleton height={90} /><Skeleton height={160} /></div>}
      {error && <Empty title="Could not load exercise">{error}</Empty>}
      {data && ex && rec && (
        <div className="stack">
          <div className="flex flex-wrap gap-2">
            <Badge tone="ember">{muscleLabel(ex.muscle_group)}</Badge>
            <Badge>{ex.equipment}</Badge>
            <Badge>{ex.load_type} · +{fmt1(ex.increment_kg)} kg steps</Badge>
            {rec.confidence && <Badge tone={rec.confidence === 'high' ? 'ok' : rec.confidence === 'medium' ? 'info' : 'neutral'}>{rec.confidence} confidence</Badge>}
          </div>

          {ex.machine_setup && (
            <div className="machine-info">
              <div className="flex items-center gap-1.5 text-text font-semibold mb-1"><Barbell size={15} className="tone-ember" /> Machine / setup</div>
              {ex.machine_setup}
            </div>
          )}
          {ex.cue && (
            <div className="machine-info">
              <div className="flex items-center gap-1.5 text-text font-semibold mb-1"><Info size={15} className="tone-ember" /> Technique cue</div>
              {ex.cue}
            </div>
          )}

          <div className="card card-hot" style={{ padding: 14 }}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="overline" style={{ color: 'var(--ember)' }}>Next session model target</div>
              <Badge tone={actionTone(rec.action)}>{actionLabel(rec.action)}</Badge>
            </div>
            <div className="flex flex-wrap items-baseline gap-4 mt-2">
              <span className="metric-m">{targetText({ rep_min: rec.rep_min, rep_max: rec.rep_max, sets: rec.sets_planned ?? 3, recommendation: rec })}</span>
              <span className="text-[13px] text-text2">{rec.sets_planned ?? 3} sets · RIR {rec.target_rir} · rest {rec.rest_sec}s</span>
            </div>
            <p className="helper mt-2">{rec.reason}</p>
            {rec.plateau && rec.plateau_advice && (
              <div className="mt-2 flex items-start gap-1.5 text-[12.5px]" style={{ color: 'var(--warn)' }}>
                <WarningCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} /> {rec.plateau_advice}
              </div>
            )}
            <div className="mt-3 grid gap-1.5">
              {rec.targets.map((t) => (
                <div key={t.set} className="flex justify-between text-[13px] border-t border-line pt-1.5">
                  <span className="dim">Set {t.set}</span>
                  <span className="num font-semibold">{t.weight_kg != null ? `${t.weight_kg} kg` : 'pick load'} × {t.reps} <span className="dim font-normal">@ RIR {t.rir}</span></span>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <div className="mini-tile">
              <div className="overline">e1RM now</div>
              <div className="mini-tile__value">{fmt1(data.trend.e1rm_now)}<span className="unit">kg</span></div>
              <div className="mini-tile__sub">{data.trend.sessions} sessions</div>
            </div>
            <div className="mini-tile">
              <div className="overline">Trend</div>
              <div className="mini-tile__value" style={{ color: data.trend.slope_kg_wk > 0.05 ? 'var(--ok)' : data.trend.slope_kg_wk < -0.05 ? 'var(--warn)' : undefined }}>
                {data.trend.slope_kg_wk > 0 ? '+' : ''}{fmt1(data.trend.slope_kg_wk)}<span className="unit">kg/wk</span>
              </div>
              <div className="mini-tile__sub">{fmt1(data.trend.change_pct)}% total</div>
            </div>
            <div className="mini-tile">
              <div className="overline">Best e1RM</div>
              <div className="mini-tile__value">{fmt1(data.trend.e1rm_best)}<span className="unit">kg</span></div>
              <div className="mini-tile__sub">{data.trend.plateau ? 'Plateau flagged' : 'Progressing'}</div>
            </div>
          </div>

          {data.baseline && (
            <div className="helper">Baseline: {fmt1(data.baseline.weight_kg)} kg × {data.baseline.reps} @ RIR {fmt1(data.baseline.rir)}</div>
          )}

          <div>
            <div className="card-title mb-2">Logged history</div>
            {data.history.length === 0 ? (
              <Empty title="No sessions logged yet">Your first set calibrates this exercise. The model will start prescribing after one session.</Empty>
            ) : (
              <div className="list">
                {[...data.history].reverse().slice(0, 10).map((h) => (
                  <div key={h.session_id} className="list-row" style={{ alignItems: 'flex-start' }}>
                    <div className="avatar" style={{ width: 30, height: 30, flexBasis: 30, fontSize: 13 }}><Trophy size={14} /></div>
                    <div className="flex-1 min-w-0">
                      <div className="flex justify-between gap-2">
                        <span className="text-[13.5px] font-medium">{h.date}</span>
                        <span className="num text-[13px] text-text2">e1RM {fmt1(h.e1rm)} kg</span>
                      </div>
                      <div className="helper mt-0.5">
                        {h.sets.map((s) => `${s.weight_kg}×${s.reps}@${s.rir ?? '—'}`).join('  ·  ')}
                      </div>
                      <div className="helper">Volume {fmt(h.volume, 0)} kg</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </Sheet>
  )
}
