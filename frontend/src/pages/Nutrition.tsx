import { useMemo, useState } from 'react'
import {
  CaretLeft, CaretRight, Copy, Drop, Plus, Trash, ForkKnife, Camera,
} from '@phosphor-icons/react'
import { useQuickAdd } from '../components/QuickAdd'
import AddFoodSheet, { type AddTab } from '../components/AddFoodSheet'
import { BarChart } from '../components/charts'
import {
  Badge, Button, Card, Empty, Field, Input, PageHeader, ProgressBar, Ring, Segmented, Select, Sheet, Skeleton,
} from '../components/ui'
import { useFetch } from '../lib/useFetch'
import { del, errorMessage, post, put, todayISO, addDays } from '../lib/api'
import { fmt, fmt1, longDate, MEALS, mealLabel, pct, shortDay } from '../lib/format'
import type { FoodLogEntry, NutritionDay } from '../lib/types'
import { useToast } from '../state/AppContext'

interface RecentsResp {
  recents: Array<{ id: number; name: string; serving_name: string | null; serving_g: number; kcal: number; protein: number; usual_meal: string; usual_quantity_g: number; uses: number; last_date: string }>
  usuals: Array<{
    meal: string; title: string; count: number; last_date: string
    items: Array<{ meal: string; food_id: number | null; name: string; quantity_g: number; serving_label: string | null; kcal: number; protein: number; carbs: number; fat: number; fiber: number }>
    totals: { kcal: number; protein: number; carbs: number; fat: number; fiber: number }
  }>
  recent_dates: string[]
}

interface SummaryResp {
  days: number
  series: Array<{ date: string; kcal: number; protein: number; carbs: number; fat: number; fiber: number; logged: boolean; water_ml: number | null }>
  averages: { kcal: number; protein: number; carbs: number; fat: number; fiber: number }
  logged_days: number
  protein_hit_days: number
  calorie_hit_days: number
  targets: NutritionDay['targets']
}

export default function Nutrition() {
  const { toast } = useToast()
  const { bumpVersion, version, openQuickAdd } = useQuickAdd()
  const today = todayISO()
  const [date, setDate] = useState(today)
  const [addOpen, setAddOpen] = useState(false)
  const [addTab, setAddTab] = useState<AddTab>('search')
  const [addMeal, setAddMeal] = useState('lunch')
  const [metric, setMetric] = useState<'kcal' | 'protein'>('kcal')
  const [editEntry, setEditEntry] = useState<FoodLogEntry | null>(null)
  const [editMeal, setEditMeal] = useState('lunch')
  const [editQty, setEditQty] = useState('')
  const [busy, setBusy] = useState(false)

  const dayQ = useFetch<NutritionDay>(`/api/nutrition/day?date=${date}`, [date, version])
  const sumQ = useFetch<SummaryResp>(`/api/nutrition/summary?days=7&end=${date}`, [date, version])
  const recentsQ = useFetch<RecentsResp>('/api/nutrition/recents', [version])
  const day = dayQ.data
  const [quickBusy, setQuickBusy] = useState<string | null>(null)

  const chartData = useMemo(() => {
    const s = sumQ.data?.series || []
    return s.map((d, i) => ({
      label: shortDay(d.date),
      value: metric === 'kcal' ? d.kcal : d.protein,
      highlight: i === s.length - 1,
    }))
  }, [sumQ.data, metric])

  function openAdd(meal: string, tab: AddTab = 'search') {
    setAddMeal(meal)
    setAddTab(tab)
    setAddOpen(true)
  }

  function openEdit(e: FoodLogEntry) {
    setEditEntry(e)
    setEditMeal(e.meal)
    setEditQty(e.recipe_id ? String(e.servings ?? 1) : String(e.quantity_g))
  }

  async function saveEdit() {
    if (!editEntry) return
    setBusy(true)
    try {
      const body = editEntry.recipe_id
        ? { meal: editMeal, servings: Math.min(50, Math.max(0.25, parseFloat(editQty) || 1)) }
        : { meal: editMeal, quantity_g: parseFloat(editQty) || editEntry.quantity_g }
      await put(`/api/nutrition/log/${editEntry.id}`, body)
      toast('Entry updated', 'ok')
      setEditEntry(null)
      dayQ.refetch()
      sumQ.refetch()
      bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function deleteEdit() {
    if (!editEntry) return
    setBusy(true)
    try {
      await del(`/api/nutrition/log/${editEntry.id}`)
      toast('Entry removed', 'info')
      setEditEntry(null)
      dayQ.refetch()
      sumQ.refetch()
      bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function water(delta: number) {
    try {
      await post(`/api/daily/${date}/water`, { delta_ml: delta })
      dayQ.refetch()
      bumpVersion()
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  function refreshNutrition() {
    dayQ.refetch(); sumQ.refetch(); recentsQ.refetch(); bumpVersion()
  }

  async function logRecent(f: RecentsResp['recents'][number]) {
    setQuickBusy(`recent-${f.id}`)
    try {
      await post('/api/nutrition/log', {
        date, meal: f.usual_meal || guessMeal(), food_id: f.id, quantity_g: f.usual_quantity_g || f.serving_g,
      })
      toast(`${f.name} added to ${mealLabel(f.usual_meal || guessMeal())}`, 'ok')
      refreshNutrition()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setQuickBusy(null) }
  }

  async function logUsual(u: RecentsResp['usuals'][number]) {
    if (!u.items.length) return
    setQuickBusy(`usual-${u.meal}-${u.last_date}`)
    try {
      const byMeal = new Map<string, unknown[]>()
      for (const it of u.items) {
        const item = it.food_id
          ? { food_id: it.food_id, quantity_g: it.quantity_g }
          : { name: it.name, quantity_g: it.quantity_g, serving_label: it.serving_label || 'usual meal', kcal: it.kcal, protein: it.protein, carbs: it.carbs, fat: it.fat, fiber: it.fiber }
        byMeal.set(it.meal, [...(byMeal.get(it.meal) || []), item])
      }
      for (const [mealKey, items] of byMeal) {
        await post('/api/nutrition/log-batch', { date, meal: mealKey, items })
      }
      toast(`${u.title} added`, 'ok')
      refreshNutrition()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setQuickBusy(null) }
  }

  async function copyYesterday() {
    setQuickBusy('copy')
    try {
      const res = await post<{ copied?: number; queued?: boolean }>('/api/nutrition/copy', { from_date: addDays(date, -1), to_date: date })
      if (res?.queued) toast('Copy queued — it will sync when you are back online', 'info')
      else toast(`${res.copied ?? 0} entr${res.copied === 1 ? 'y' : 'ies'} copied from ${addDays(date, -1).slice(5)}`, 'ok')
      refreshNutrition()
    } catch (e) { toast(errorMessage(e), 'err') } finally { setQuickBusy(null) }
  }

  const targets = day?.targets
  const totals = day?.totals
  const kcalPct = pct(totals?.kcal, targets?.calories)
  const remaining = Math.max(0, (targets?.calories || 0) - (totals?.kcal || 0))
  const over = Math.max(0, (totals?.kcal || 0) - (targets?.calories || 0))

  return (
    <div className="page">
      <PageHeader
        kicker="Fuel log"
        title="Nutrition"
        sub={longDate(date)}
        actions={
          <>
            <div className="date-nav">
              <Button variant="secondary" size="sm" icon={<CaretLeft size={16} />} aria-label="Previous day" onClick={() => setDate((d) => addDays(d, -1))} />
              {date !== today && <Button variant="ghost" size="sm" onClick={() => setDate(today)}>Today</Button>}
              <Button variant="secondary" size="sm" icon={<CaretRight size={16} />} aria-label="Next day" disabled={date >= today} onClick={() => setDate((d) => addDays(d, 1))} />
            </div>
            <Button variant="primary" icon={<Plus size={17} weight="bold" />} onClick={() => openAdd(guessMeal(), 'search')}>Add food</Button>
          </>
        }
      />

      {!day && dayQ.loading && (
        <div className="stack"><Skeleton height={190} /><Skeleton height={120} /></div>
      )}
      {dayQ.error && <Empty title="Could not load nutrition">{dayQ.error}</Empty>}

      {day && targets && totals && (
        <>
          <div className="split">
            <div className="stack">
              <Card className="card-feature">
                <div className="flex flex-wrap items-center gap-3 sm:gap-7">
                  <Ring
                    value={Math.min(100, kcalPct)} size={118} stroke={10}
                    color={over > 0 ? 'var(--bad)' : 'var(--ice)'}
                    ariaLabel={`${fmt(totals.kcal)} of ${fmt(targets.calories)} kcal`}
                  >
                    <div className="metric-l" style={{ fontSize: 30 }}>{over > 0 ? fmt(over) : fmt(remaining)}</div>
                    <div className="overline" style={{ fontSize: 9 }}>{over > 0 ? 'kcal over' : 'kcal left'}</div>
                    <div className="text-[10.5px] dim mt-0.5">{fmt(totals.kcal)} / {fmt(targets.calories)}</div>
                  </Ring>
                  <div className="flex-1 min-w-[150px] flex flex-col gap-3">
                    <div className="macro-row">
                      <span className="text-text2">Protein</span>
                      <ProgressBar value={pct(totals.protein, targets.protein)} color="var(--ice)" />
                      <span className="num font-semibold text-[13px]">{fmt(totals.protein)}<span className="dim"> / {fmt(targets.protein)}g</span></span>
                    </div>
                    <div className="macro-row">
                      <span className="text-text2">Carbs</span>
                      <ProgressBar value={pct(totals.carbs, targets.carbs)} color="var(--warn)" />
                      <span className="num font-semibold text-[13px]">{fmt(totals.carbs)}<span className="dim"> / {fmt(targets.carbs)}g</span></span>
                    </div>
                    <div className="macro-row">
                      <span className="text-text2">Fat</span>
                      <ProgressBar value={pct(totals.fat, targets.fat)} color="var(--bad)" />
                      <span className="num font-semibold text-[13px]">{fmt(totals.fat)}<span className="dim"> / {fmt(targets.fat)}g</span></span>
                    </div>
                    <div className="macro-row">
                      <span className="text-text2">Fibre</span>
                      <ProgressBar value={pct(totals.fiber, targets.fiber)} color="var(--info)" />
                      <span className="num font-semibold text-[13px]">{fmt(totals.fiber)}<span className="dim"> / {fmt(targets.fiber)}g</span></span>
                    </div>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 mt-4">
                  <Button variant="secondary" size="sm" icon={<Camera size={15} />} onClick={() => openAdd(guessMeal(), 'photo')}>Photo log</Button>
                  <Button variant="secondary" size="sm" icon={<ForkKnife size={15} />} onClick={() => openAdd(guessMeal(), 'ai')}>Describe meal</Button>
                </div>
              </Card>

              <Card className="card-quiet">
                <div className="card-head">
                  <div>
                    <div className="card-title">Quick log</div>
                    <div className="helper">Usual meals, recents and yesterday's plate — one tap.</div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button variant="secondary" size="sm" icon={<Copy size={15} />} loading={quickBusy === 'copy'} onClick={copyYesterday}>Copy yesterday</Button>
                    <Button variant="secondary" size="sm" icon={<Plus size={15} />} onClick={() => openAdd(guessMeal(), 'quick')}>Quick macros</Button>
                  </div>
                </div>
                {(recentsQ.data?.usuals?.length || 0) > 0 && (
                  <>
                    <div className="overline mb-2">Usual meals</div>
                    <div className="flex flex-wrap gap-2 mb-4">
                      {(recentsQ.data?.usuals || []).map((u) => (
                        <button key={`${u.meal}-${u.last_date}`} type="button" className="chip"
                          disabled={quickBusy === `usual-${u.meal}-${u.last_date}`} onClick={() => logUsual(u)}>
                          <Plus size={13} /> {u.title} · {fmt(u.totals.kcal)} kcal · P {fmt(u.totals.protein)}g
                        </button>
                      ))}
                    </div>
                  </>
                )}
                {(recentsQ.data?.recents?.length || 0) > 0 ? (
                  <>
                    <div className="overline mb-2">Recents</div>
                    <div className="quick-grid">
                      {(recentsQ.data?.recents || []).slice(0, 8).map((f) => (
                        <button key={f.id} type="button" className="quick-item" disabled={quickBusy === `recent-${f.id}`} onClick={() => logRecent(f)}>
                          <span className="min-w-0">
                            <span className="block truncate text-[13px] font-medium">{f.name}</span>
                            <span className="block helper">{fmt1(f.usual_quantity_g)} g · {fmt(f.kcal * (f.usual_quantity_g / 100))} kcal · {mealLabel(f.usual_meal || guessMeal())}</span>
                          </span>
                          <Plus size={15} className="tone-ice" style={{ flexShrink: 0 }} />
                        </button>
                      ))}
                    </div>
                  </>
                ) : (
                  <div className="helper">Log a few meals and your recents + usual combinations will appear here.</div>
                )}
              </Card>

              <div className="stack" style={{ gap: 12 }}>
                {MEALS.map((m) => {
                  const entries = day.meals[m.key] || []
                  const mealKcal = entries.reduce((s, e) => s + e.kcal, 0)
                  const mealP = entries.reduce((s, e) => s + e.protein, 0)
                  return (
                    <Card key={m.key} className="meal-section" style={{ padding: 0 }}>
                      <div style={{ padding: '14px 16px' }}>
                        <div className="meal-section__head">
                          <div className="meal-section__title">
                            {m.label}
                            {entries.length > 0 && <span className="dim num text-[13px] font-medium tracking-normal normal-case" style={{ fontFamily: 'Instrument Sans Variable' }}>{fmt(mealKcal)} kcal · {fmt(mealP)}g P</span>}
                          </div>
                          <Button variant="ghost" size="sm" icon={<Plus size={16} />} aria-label={`Add to ${m.label}`} onClick={() => openAdd(m.key, 'search')}>
                            Add
                          </Button>
                        </div>
                        {entries.length === 0 ? (
                          <div className="meal-empty">Nothing logged yet.</div>
                        ) : entries.map((e) => (
                          <button key={e.id} type="button" className="food-row w-full text-left bg-transparent border-0 px-0" onClick={() => openEdit(e)}>
                            <div className="flex-1 min-w-0">
                              <div className="food-row__name">{e.name}</div>
                              <div className="food-row__meta">
                                {e.serving_label || `${fmt(e.quantity_g)} g`} · P {fmt1(e.protein)} · C {fmt1(e.carbs)} · F {fmt1(e.fat)}
                              </div>
                            </div>
                            <div className="food-row__kcal">{fmt(e.kcal)}<span className="unit">kcal</span></div>
                          </button>
                        ))}
                      </div>
                    </Card>
                  )
                })}
              </div>
            </div>

            <div className="stack">
              <Card className="card-quiet">
                <div className="card-head">
                  <div className="card-title">Water</div>
                  <Badge tone={(day.water_ml || 0) >= (targets.water_ml || 3000) ? 'ice' : 'neutral'}>{fmt(day.water_ml)} / {fmt(targets.water_ml)} ml</Badge>
                </div>
                <ProgressBar value={pct(day.water_ml, targets.water_ml)} color="var(--info)" height={9} />
                <div className="grid grid-cols-4 gap-2 mt-3">
                  {[-250, 250, 500, 1000].map((ml) => (
                    <Button key={ml} variant={ml > 0 ? 'secondary' : 'ghost'} size="sm" onClick={() => water(ml)}>
                      {ml > 0 ? `+${ml}` : `${ml}`}
                    </Button>
                  ))}
                </div>
                <div className="helper mt-2 flex items-center gap-1.5"><Drop size={14} className="tone-info" /> Target {fmt(targets.water_ml)} ml/day · creatine with water</div>
              </Card>

              <Card className="card-quiet">
                <div className="card-head">
                  <div>
                    <div className="card-title">7-day intake</div>
                    <div className="helper">{sumQ.data ? `${sumQ.data.logged_days}/7 days logged` : 'Loading…'}</div>
                  </div>
                  <Segmented value={metric} onChange={setMetric} ariaLabel="Chart metric"
                    options={[{ value: 'kcal', label: 'kcal' }, { value: 'protein', label: 'Protein' }]} />
                </div>
                {sumQ.loading && !sumQ.data ? (
                  <Skeleton height={160} />
                ) : (
                  <BarChart
                    data={chartData} height={150}
                    color="var(--ice)"
                    unit={metric === 'kcal' ? '' : 'g'}
                    formatValue={(v) => (metric === 'kcal' ? fmt(v) : `${Math.round(v)}g`)}
                  />
                )}
                {sumQ.data && (
                  <div className="grid grid-cols-3 gap-2 mt-3">
                    <div><div className="stat-label">Avg kcal</div><div className="metric-m">{fmt(sumQ.data.averages.kcal)}</div></div>
                    <div><div className="stat-label">Avg protein</div><div className="metric-m">{fmt(sumQ.data.averages.protein)}<span className="unit">g</span></div></div>
                    <div><div className="stat-label">Protein days</div><div className="metric-m">{sumQ.data.protein_hit_days}<span className="unit">/ 7</span></div></div>
                  </div>
                )}
                <p className="helper mt-3">Targets: {fmt(targets.calories)} kcal · {fmt(targets.protein)} g protein · bars are daily totals; the last bar is today.</p>
              </Card>

              <Card className="card-quiet card-warm">
                <div className="card-title mb-2">Protein anchors</div>
                <div className="text-[13px] text-text2 flex flex-col gap-1.5">
                  <div className="flex justify-between"><span>Soya chunks (dry)</span><span className="num text-text">52 g / 100 g</span></div>
                  <div className="flex justify-between"><span>Whey scoop</span><span className="num text-text">~24 g</span></div>
                  <div className="flex justify-between"><span>Paneer</span><span className="num text-text">18 g / 100 g</span></div>
                  <div className="flex justify-between"><span>Tofu (firm)</span><span className="num text-text">12.5 g / 100 g</span></div>
                  <div className="flex justify-between"><span>Dal / rajma (dry)</span><span className="num text-text">22–24 g / 100 g</span></div>
                </div>
              </Card>
            </div>
          </div>
        </>
      )}

      <AddFoodSheet
        open={addOpen}
        onClose={() => setAddOpen(false)}
        onLogged={() => { dayQ.refetch(); sumQ.refetch(); bumpVersion() }}
        date={date}
        defaultMeal={addMeal}
        initialTab={addTab}
      />

      <Sheet
        open={!!editEntry}
        onClose={() => setEditEntry(null)}
        title={editEntry?.name || 'Edit entry'}
        footer={
          <div className="flex gap-2 w-full">
            <Button variant="danger" icon={<Trash size={16} />} loading={busy} onClick={deleteEdit}>Delete</Button>
            <Button variant="primary" className="flex-1" loading={busy} onClick={saveEdit}>Save changes</Button>
          </div>
        }
      >
        {editEntry && (
          <div className="stack">
            <div className="card card-tight text-[13px] text-text2">
              {fmt(editEntry.kcal)} kcal · P {fmt1(editEntry.protein)} · C {fmt1(editEntry.carbs)} · F {fmt1(editEntry.fat)}
            </div>
            <div className="form-grid">
              <Field label="Meal">
                <Select value={editMeal} onChange={(e) => setEditMeal(e.target.value)}>
                  {MEALS.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
                </Select>
              </Field>
              <Field label={editEntry.recipe_id ? 'Servings' : 'Quantity'} helper={editEntry.recipe_id ? 'Recipe servings (max 50). Macros scale automatically.' : 'Grams. Macros scale automatically.'}>
                <Input type="number" inputMode="decimal" step={editEntry.recipe_id ? '0.25' : undefined} min={editEntry.recipe_id ? '0.25' : undefined} max={editEntry.recipe_id ? 50 : undefined} value={editQty} onChange={(e) => setEditQty(e.target.value)} />
              </Field>
            </div>
            <p className="helper">Current serving: {editEntry.serving_label || `${fmt(editEntry.quantity_g)} g`}</p>
          </div>
        )}
      </Sheet>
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
