export type Tone = 'good' | 'warn' | 'info' | 'danger'

export interface User {
  id: number
  email: string
}

export interface Profile {
  user_id: number
  name: string
  sex: string
  age: number
  height_cm: number
  start_weight_kg: number | null
  goal_weight_kg: number | null
  goal_rate_kg_wk: number
  activity_level: string
  target_calories: number | null
  protein_target_g: number | null
  fat_target_g: number | null
  carb_target_g: number | null
  fiber_target_g: number | null
  water_target_ml: number | null
  steps_target: number | null
  sleep_target_h: number | null
  bedtime: string | null
  wake_time: string | null
  training_days: number[]
  onboarding_done: number
}

export interface Food {
  id: number
  name: string
  brand: string | null
  category: string | null
  serving_name: string | null
  serving_g: number
  kcal: number
  protein: number
  carbs: number
  fat: number
  fiber: number
  sugar: number
  sodium: number
  source: string
  barcode: string | null
  is_favorite: number
}

export interface FoodLogEntry {
  id: number
  date: string
  meal: string
  food_id: number | null
  recipe_id?: number | null
  servings?: number | null
  name: string
  quantity_g: number
  serving_label: string | null
  kcal: number
  protein: number
  carbs: number
  fat: number
  fiber: number
  sugar: number
  sodium: number
}

export interface NutritionDay {
  date: string
  entries: FoodLogEntry[]
  meals: Record<string, FoodLogEntry[]>
  meal_order: string[]
  totals: { kcal: number; protein: number; carbs: number; fat: number; fiber: number; sugar?: number; sodium?: number }
  targets: { calories: number; protein: number; carbs: number; fat: number; fiber: number; water_ml: number; steps: number }
  water_ml: number
  steps: number | null
}

export interface Recipe {
  id: number
  name: string
  servings: number
  serving_name: string
  items: Array<{ food_id: number; name: string; quantity_g: number; kcal: number; protein: number; carbs: number; fat: number }>
  kcal: number
  protein: number
  carbs: number
  fat: number
  fiber: number
  per_serving: { kcal: number; protein: number; carbs: number; fat: number; fiber: number; servings: number }
}

export interface Recommendation {
  exercise_id: number
  name: string
  action: 'increase' | 'hold' | 'decrease' | 'calibrate'
  confidence: 'low' | 'medium' | 'high'
  sets_planned?: number
  suggested_weight_kg: number | null
  rep_min: number
  rep_max: number
  target_rir: number
  rest_sec: number
  targets: Array<{ set: number; weight_kg: number | null; reps: number; rir: number }>
  reason: string
  plateau: boolean
  plateau_advice: string | null
  trend: { sessions: number; slope_kg_wk: number; e1rm_now: number; e1rm_best?: number; change_pct: number; plateau: boolean }
  last_session: { date: string; sets: Array<{ set_number: number; weight_kg: number; reps: number; rir: number }>; e1rm: number } | null
  pain_flag?: boolean
  pain_note?: string
  swap_exercise_id?: number | null
  swap_exercise_name?: string | null
  station?: {
    gym?: string; machine_series?: string; base_kg?: number; increment_kg?: number | null
    seat_setting?: string; pad_setting?: string; notes?: string; pain_flag?: boolean; pain_note?: string
  } | null
}

export interface PlanExercise {
  plan_exercise_id: number | null
  exercise_id: number
  name: string
  muscle_group: string
  secondary: string
  equipment: string
  load_type: string
  increment_kg: number
  is_compound: boolean
  cue: string
  machine_setup: string
  sets: number
  rep_min: number
  rep_max: number
  target_rir: number
  rest_sec: number
  notes: string
  recommendation: Recommendation
}

export interface PlanDay {
  id: number
  weekday: number
  name: string
  focus: string
  rest: number
  exercises: PlanExercise[]
}

export interface WorkoutSet {
  id: number
  session_id: number
  exercise_id: number
  set_number: number
  weight_kg: number
  reps: number
  rir: number | null
  is_warmup: number
  target_weight: number | null
  target_reps: number | null
  notes: string
  exercise_name?: string
}

export interface SessionDetail {
  session: {
    id: number
    user_id: number
    date: string
    plan_day_id: number | null
    name: string
    status: string
    started_at: string
    finished_at: string | null
    duration_min: number | null
    session_rpe: number | null
    notes: string
  }
  plan_day: { id: number; name: string; focus: string; weekday: number } | null
  exercises: PlanExercise[]
  sets: WorkoutSet[]
  sets_by_exercise: Record<string, WorkoutSet[]>
  working_sets: number
  total_volume_kg: number
}

export interface Insight {
  tone: 'good' | 'warn' | 'info'
  title: string
  body: string
  metric: string
}

export interface ForecastPoint {
  week: number
  weight: number
  low: number
  high: number
  lean: number
  fat: number
  bf_pct: number
}

export interface Forecast {
  start_weight_kg: number
  intake_kcal: number
  tdee: number
  weekly: ForecastPoint[]
  end: ForecastPoint
  weeks: number
  assumptions: { protein_protected: boolean; adaptive_thermogenesis_kcal_per_kg: number; lean_fraction_deficit: number }
}

export interface DailyLog {
  date: string
  steps: number | null
  water_ml: number | null
  sleep_hours: number | null
  sleep_quality: number | null
  soreness: number | null
  energy: number | null
  mood: number | null
  stress: number | null
  creatine: number
  notes: string | null
}

export interface ProgramPhase {
  key: string
  label: string
  week_start: number
  week_end: number
  training: string
  food_cardio: string
  checkpoint: string
}

export interface ProgramProtocol {
  title: string
  body: string
}

export interface ProgramStatus {
  name: string
  start_date: string
  block_weeks: number
  week: number
  day_in_week: number
  phase: ProgramPhase
  is_deload: boolean
  is_diet_break_week: boolean
  progress_pct: number
  guidance: string[]
  phases: ProgramPhase[]
  protocols: ProgramProtocol[]
}

export interface WeeklyScorecard {
  start: string
  end: string
  score: number
  max: number
  zone: 'green' | 'amber' | 'red' | 'empty'
  zone_label: string
  advice: string
  grace?: boolean
  life_mode?: { id: number; mode: string; label: string; start_date: string; end_date: string | null; note: string } | null
  breakdown: Array<{ key: string; label: string; points: number; max: number; detail: string }>
  seven_metrics: Array<{ key: string; label: string; value: string; detail: string; status: string }>
}

export interface ReadinessResult {
  date: string
  readiness: {
    score: number | null
    label: string
    estimated: boolean
    components: Record<string, number>
    advice: string
  }
  acwr: { acute_load_7d: number; chronic_weekly_load: number; ratio: number; zone: string }
  has_checkin: boolean
}
