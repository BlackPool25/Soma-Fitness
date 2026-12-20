export function fmt(n: number | null | undefined, digits = 0): string {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return '—'
  return Number(n).toLocaleString('en-IN', { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

export function fmt1(n: number | null | undefined): string {
  return fmt(n, 1)
}

export function signed(n: number | null | undefined, digits = 1): string {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return '—'
  const v = Number(n)
  return `${v > 0 ? '+' : ''}${v.toFixed(digits)}`
}

export function pct(value: number | null | undefined, target: number | null | undefined): number {
  if (!value || !target) return 0
  return Math.max(0, Math.min(150, (value / target) * 100))
}

export function dateLabel(iso: string, opts: Intl.DateTimeFormatOptions = { weekday: 'short', month: 'short', day: 'numeric' }): string {
  const d = new Date(iso + 'T12:00:00')
  return d.toLocaleDateString('en-IN', opts)
}

export function longDate(iso: string): string {
  return new Date(iso + 'T12:00:00').toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })
}

export function shortDay(iso: string): string {
  return new Date(iso + 'T12:00:00').toLocaleDateString('en-IN', { weekday: 'short' })
}

export function dayNum(iso: string): string {
  return new Date(iso + 'T12:00:00').toLocaleDateString('en-IN', { day: 'numeric' })
}

export const MEALS: Array<{ key: string; label: string }> = [
  { key: 'breakfast', label: 'Breakfast' },
  { key: 'lunch', label: 'Lunch' },
  { key: 'snack', label: 'Snack' },
  { key: 'pre_workout', label: 'Pre-workout' },
  { key: 'post_workout', label: 'Post-workout' },
  { key: 'dinner', label: 'Dinner' },
  { key: 'other', label: 'Other' },
]

export function mealLabel(key: string): string {
  return MEALS.find((m) => m.key === key)?.label || key.replace('_', ' ')
}

export const MUSCLE_LABELS: Record<string, string> = {
  chest: 'Chest', back: 'Back', shoulders: 'Shoulders', rear_delts: 'Rear delts', biceps: 'Biceps',
  triceps: 'Triceps', quads: 'Quads', hamstrings: 'Hamstrings', glutes: 'Glutes', calves: 'Calves',
  core: 'Core', forearms: 'Forearms', traps: 'Traps', neck: 'Neck', adductors: 'Adductors', cardio: 'Cardio',
}

export function muscleLabel(m: string): string {
  return MUSCLE_LABELS[m] || m
}

export const CARDIO_TYPES: Array<{ key: string; label: string }> = [
  { key: 'incline_walk', label: 'Incline walk' },
  { key: 'walk', label: 'Walk' },
  { key: 'run', label: 'Run' },
  { key: 'cycle', label: 'Cycle' },
  { key: 'elliptical', label: 'Elliptical' },
  { key: 'sports', label: 'Sports' },
  { key: 'stairs', label: 'Stairs' },
  { key: 'other', label: 'Other' },
]

export function cardioLabel(t: string): string {
  return CARDIO_TYPES.find((c) => c.key === t)?.label || t
}

export const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export function fmtDateShort(iso: string | null | undefined): string {
  if (!iso) return '—'
  return new Date(iso.length <= 10 ? iso + 'T12:00:00' : iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
}

export function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, n))
}

export function minutesToHm(min: number | null | undefined): string {
  if (!min) return '0m'
  const m = Math.round(Number(min))
  if (m < 60) return `${m}m`
  return `${Math.floor(m / 60)}h ${m % 60}m`
}
