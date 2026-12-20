import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowLeft, Barcode, Camera, Check, MagnifyingGlass, Plus, Sparkle, Star, Trash, WarningCircle,
} from '@phosphor-icons/react'
import { del, errorMessage, get, post } from '../lib/api'
import { useDebounced, useFetch } from '../lib/useFetch'
import { useToast } from '../state/AppContext'
import { MEALS, clamp, fmt, fmt1, mealLabel } from '../lib/format'
import type { Food, Recipe } from '../lib/types'
import { Button, Chip, Empty, Field, Input, Segmented, Select, Sheet, Spinner, Textarea } from './ui'

export type AddTab = 'search' | 'ai' | 'photo' | 'barcode' | 'custom' | 'recipes' | 'quick'

interface ParsedItem {
  name: string
  matched_name: string | null
  food_id: number | null
  quantity_g: number
  serving_label?: string
  kcal: number
  protein: number
  carbs: number
  fat: number
  fiber: number
  confidence?: number | null
  source: string
  include: boolean
}

interface ParsedResponse {
  items: ParsedItem[]
  totals: { kcal: number; protein: number; carbs: number; fat: number; fiber: number }
  notes?: string
}

async function compressImage(file: File, maxDim = 1024): Promise<string> {
  const dataUrl = await new Promise<string>((resolve, reject) => {
    const r = new FileReader()
    r.onload = () => resolve(String(r.result))
    r.onerror = () => reject(new Error('Could not read image'))
    r.readAsDataURL(file)
  })
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const i = new Image()
      i.onload = () => resolve(i)
      i.onerror = () => reject(new Error('Could not decode image'))
      i.src = dataUrl
    })
    const scale = Math.min(1, maxDim / Math.max(img.width, img.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.max(1, Math.round(img.width * scale))
    canvas.height = Math.max(1, Math.round(img.height * scale))
    const ctx = canvas.getContext('2d')
    if (!ctx) return dataUrl
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
    return canvas.toDataURL('image/jpeg', 0.82)
  } catch {
    return dataUrl
  }
}

function BarcodeScanner({ onCode }: { onCode: (code: string) => void }) {
  const videoRef = useRef<HTMLVideoElement>(null)
  const [error, setError] = useState<string | null>(null)
  const [manual, setManual] = useState('')

  useEffect(() => {
    let cancelled = false
    let controls: { stop: () => void } | undefined
    ;(async () => {
      try {
        const { BrowserMultiFormatReader } = await import('@zxing/browser')
        const reader = new BrowserMultiFormatReader()
        if (!videoRef.current) return
        controls = await reader.decodeFromVideoDevice(undefined, videoRef.current, (result, _err, ctrl) => {
          if (result && !cancelled) {
            cancelled = true
            try { ctrl.stop() } catch { /* noop */ }
            onCode(result.getText())
          }
        })
      } catch {
        if (!cancelled) setError('Camera unavailable. Enter the barcode digits below.')
      }
    })()
    return () => {
      cancelled = true
      try { controls?.stop() } catch { /* noop */ }
    }
  }, [onCode])

  return (
    <div className="stack">
      <div className="card card-tight" style={{ padding: 0, overflow: 'hidden', background: '#000' }}>
        <video ref={videoRef} className="barcode-video" muted playsInline aria-label="Barcode camera preview" />
      </div>
      {error && <div className="helper flex items-center gap-1.5"><WarningCircle size={15} className="tone-warn" /> {error}</div>}
      <div className="flex gap-2 items-end">
        <Field label="Or type the barcode" className="flex-1">
          <Input inputMode="numeric" placeholder="e.g. 8901058004833" value={manual} onChange={(e) => setManual(e.target.value)} />
        </Field>
        <Button variant="secondary" onClick={() => { if (manual.trim().length >= 6) onCode(manual.trim()) }}>Look up</Button>
      </div>
      <p className="helper">Uses Open Food Facts (free). The product is cached locally after the first lookup.</p>
    </div>
  )
}

export default function AddFoodSheet({
  open, onClose, onLogged, date, defaultMeal = 'lunch', initialTab = 'search',
}: {
  open: boolean
  onClose: () => void
  onLogged: () => void
  date: string
  defaultMeal?: string
  initialTab?: AddTab
}) {
  const { toast } = useToast()
  const [tab, setTab] = useState<AddTab>(initialTab)
  const [meal, setMeal] = useState(defaultMeal)
  const [query, setQuery] = useState('')
  const debounced = useDebounced(query, 220)
  const [picked, setPicked] = useState<Food | null>(null)
  const [qtyUnit, setQtyUnit] = useState<'serving' | 'g'>('serving')
  const [qty, setQty] = useState('1')
  const [busy, setBusy] = useState(false)

  // AI / photo state
  const [aiText, setAiText] = useState('')
  const [aiParsed, setAiParsed] = useState<ParsedResponse | null>(null)
  const [aiBusy, setAiBusy] = useState(false)
  const [aiError, setAiError] = useState<string | null>(null)
  const [photoData, setPhotoData] = useState<string | null>(null)
  const [photoHint, setPhotoHint] = useState('')

  // barcode
  const [barcodeError, setBarcodeError] = useState<string | null>(null)
  const [barcodeBusy, setBarcodeBusy] = useState(false)

  // custom food
  const [cfName, setCfName] = useState('')
  const [cfServingName, setCfServingName] = useState('1 serving')
  const [cfServingG, setCfServingG] = useState('100')
  const [cfKcal, setCfKcal] = useState('')
  const [cfProtein, setCfProtein] = useState('')
  const [cfCarbs, setCfCarbs] = useState('')
  const [cfFat, setCfFat] = useState('')
  const [cfFiber, setCfFiber] = useState('')

  // quick macros (no food record needed)
  const [qName, setQName] = useState('')
  const [qKcal, setQKcal] = useState('')
  const [qProtein, setQProtein] = useState('')
  const [qCarbs, setQCarbs] = useState('')
  const [qFat, setQFat] = useState('')
  const [qFiber, setQFiber] = useState('')

  // recipes
  const [recipeServings, setRecipeServings] = useState<Record<number, string>>({})
  const [builderOpen, setBuilderOpen] = useState(false)
  const [rName, setRName] = useState('')
  const [rServings, setRServings] = useState('1')
  const [rItemQuery, setRItemQuery] = useState('')
  const [rItems, setRItems] = useState<Array<{ food: Food; qty: string }>>([])
  const rDebounced = useDebounced(rItemQuery, 200)

  useEffect(() => {
    if (open) {
      setTab(initialTab)
      setMeal(defaultMeal)
      setPicked(null)
      setQuery('')
      setAiParsed(null)
      setAiError(null)
      setBarcodeError(null)
      setCfName('')
      setQName(''); setQKcal(''); setQProtein(''); setQCarbs(''); setQFat(''); setQFiber('')
      setBuilderOpen(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialTab, defaultMeal])

  const searchPath = open && tab === 'search' ? `/api/foods/search?q=${encodeURIComponent(debounced)}&limit=40` : null
  const { data: searchData, loading: searchLoading, refetch: refetchSearch } = useFetch<{ foods: Food[] }>(searchPath, [debounced])
  const { data: recipesData, refetch: refetchRecipes } = useFetch<{ recipes: Recipe[] }>(open && tab === 'recipes' ? '/api/recipes' : null)
  const { data: rSearchData } = useFetch<{ foods: Food[] }>(open && tab === 'recipes' && builderOpen && rDebounced ? `/api/foods/search?q=${encodeURIComponent(rDebounced)}&limit=12` : null, [rDebounced, builderOpen])

  function pickFood(f: Food) {
    setPicked(f)
    setQtyUnit('serving')
    setQty('1')
  }

  const pickedGrams = useMemo(() => {
    if (!picked) return 0
    const n = parseFloat(qty) || 0
    return qtyUnit === 'serving' ? n * (picked.serving_g || 100) : n
  }, [picked, qty, qtyUnit])

  const pickedMacros = useMemo(() => {
    if (!picked) return null
    const f = pickedGrams / 100
    return {
      kcal: picked.kcal * f, protein: picked.protein * f, carbs: picked.carbs * f,
      fat: picked.fat * f, fiber: (picked.fiber || 0) * f,
    }
  }, [picked, pickedGrams])

  async function logPicked() {
    if (!picked || pickedGrams <= 0) return
    setBusy(true)
    try {
      await post('/api/nutrition/log', { date, meal, food_id: picked.id, quantity_g: pickedGrams })
      toast(`${picked.name} added to ${mealLabel(meal)}`, 'ok')
      setPicked(null)
      onLogged()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function toggleFav(f: Food, e: React.MouseEvent) {
    e.stopPropagation()
    try {
      const res = await post<{ is_favorite: number }>(`/api/foods/${f.id}/favorite`)
      refetchSearch()
      toast(res.is_favorite ? `${f.name} favourited` : `${f.name} removed from favourites`, 'info')
    } catch (err) {
      toast(errorMessage(err), 'err')
    }
  }

  async function runParseText() {
    if (!aiText.trim()) return
    setAiBusy(true)
    setAiError(null)
    setAiParsed(null)
    try {
      const res = await post<ParsedResponse>('/api/ai/parse-text', { text: aiText.trim(), date, meal })
      setAiParsed({ ...res, items: res.items.map((i) => ({ ...i, include: true })) })
    } catch (e) {
      setAiError(errorMessage(e))
    } finally {
      setAiBusy(false)
    }
  }

  async function onPhotoFile(file: File | null) {
    if (!file) return
    setAiError(null)
    setAiParsed(null)
    try {
      const data = await compressImage(file)
      setPhotoData(data)
    } catch (e) {
      setAiError(errorMessage(e))
    }
  }

  async function runParsePhoto() {
    if (!photoData) return
    setAiBusy(true)
    setAiError(null)
    setAiParsed(null)
    try {
      const res = await post<ParsedResponse>('/api/ai/parse-photo', { image_base64: photoData, hint: photoHint, date, meal })
      setAiParsed({ ...res, items: res.items.map((i) => ({ ...i, include: true })) })
    } catch (e) {
      setAiError(errorMessage(e))
    } finally {
      setAiBusy(false)
    }
  }

  function updateParsedQty(idx: number, newQty: number) {
    setAiParsed((p) => {
      if (!p) return p
      const items = p.items.map((it, i) => {
        if (i !== idx) return it
        const old = it.quantity_g || 1
        const ratio = newQty / old
        return {
          ...it, quantity_g: newQty, kcal: +(it.kcal * ratio).toFixed(1), protein: +(it.protein * ratio).toFixed(1),
          carbs: +(it.carbs * ratio).toFixed(1), fat: +(it.fat * ratio).toFixed(1), fiber: +(it.fiber * ratio).toFixed(1),
        }
      })
      return { ...p, items, totals: { kcal: +items.filter((i) => i.include).reduce((s, i) => s + i.kcal, 0).toFixed(1), protein: +items.filter((i) => i.include).reduce((s, i) => s + i.protein, 0).toFixed(1), carbs: +items.filter((i) => i.include).reduce((s, i) => s + i.carbs, 0).toFixed(1), fat: +items.filter((i) => i.include).reduce((s, i) => s + i.fat, 0).toFixed(1), fiber: +items.filter((i) => i.include).reduce((s, i) => s + i.fiber, 0).toFixed(1) } }
    })
  }

  function toggleParsed(idx: number) {
    setAiParsed((p) => {
      if (!p) return p
      const items = p.items.map((it, i) => (i === idx ? { ...it, include: !it.include } : it))
      const inc = items.filter((i) => i.include)
      return { ...p, items, totals: { kcal: +inc.reduce((s, i) => s + i.kcal, 0).toFixed(1), protein: +inc.reduce((s, i) => s + i.protein, 0).toFixed(1), carbs: +inc.reduce((s, i) => s + i.carbs, 0).toFixed(1), fat: +inc.reduce((s, i) => s + i.fat, 0).toFixed(1), fiber: +inc.reduce((s, i) => s + i.fiber, 0).toFixed(1) } }
    })
  }

  async function logParsed() {
    if (!aiParsed) return
    const items = aiParsed.items.filter((i) => i.include)
    if (!items.length) return
    setBusy(true)
    let ok = 0
    try {
      for (const it of items) {
        if (it.food_id) {
          await post('/api/nutrition/log', { date, meal, food_id: it.food_id, quantity_g: it.quantity_g })
        } else {
          await post('/api/nutrition/log', {
            date, meal, name: it.name, quantity_g: it.quantity_g, serving_label: it.serving_label || 'AI estimate',
            kcal: it.kcal, protein: it.protein, carbs: it.carbs, fat: it.fat, fiber: it.fiber,
          })
        }
        ok += 1
      }
      toast(`${ok} item${ok > 1 ? 's' : ''} added to ${mealLabel(meal)}`, 'ok')
      setAiParsed(null)
      setAiText('')
      setPhotoData(null)
      onLogged()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  const handleBarcode = useCallback(async (code: string) => {
    setBarcodeBusy(true)
    setBarcodeError(null)
    try {
      const res = await get<{ food: Food }>(`/api/foods/barcode/${encodeURIComponent(code)}`)
      pickFood(res.food)
    } catch (e) {
      setBarcodeError(errorMessage(e))
    } finally {
      setBarcodeBusy(false)
    }
  }, [])

  async function createCustomFood() {
    const sg = parseFloat(cfServingG) || 100
    const per = (v: string) => (parseFloat(v) || 0) / sg * 100
    if (!cfName.trim()) { toast('Give the food a name', 'warn'); return }
    setBusy(true)
    try {
      const res = await post<{ food: Food }>('/api/foods/custom', {
        name: cfName.trim(), serving_name: cfServingName.trim() || `${sg} g`, serving_g: sg,
        kcal: per(cfKcal), protein: per(cfProtein), carbs: per(cfCarbs), fat: per(cfFat), fiber: per(cfFiber),
        category: 'custom',
      })
      await post('/api/nutrition/log', { date, meal, food_id: res.food.id, servings: 1 })
      toast(`${res.food.name} saved & added`, 'ok')
      onLogged()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function logRecipe(r: Recipe) {
    const count = parseFloat(recipeServings[r.id] || '1') || 1
    setBusy(true)
    try {
      await post('/api/nutrition/log', { date, meal, recipe_id: r.id, servings: count })
      toast(`${r.name} added`, 'ok')
      onLogged()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function saveRecipe() {
    if (!rName.trim() || !rItems.length) { toast('Name the recipe and add ingredients', 'warn'); return }
    setBusy(true)
    try {
      await post('/api/recipes', {
        name: rName.trim(), servings: parseFloat(rServings) || 1, serving_name: '1 serving',
        items: rItems.map((i) => ({ food_id: i.food.id, quantity_g: parseFloat(i.qty) || 100 })),
      })
      toast('Recipe saved', 'ok')
      setBuilderOpen(false); setRName(''); setRServings('1'); setRItems([]); setRItemQuery('')
      refetchRecipes()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  async function logQuick() {
    if (!qName.trim()) { toast('Give this meal a name', 'warn'); return }
    if (!(parseFloat(qKcal) >= 0) || !qKcal) { toast('Enter calories', 'warn'); return }
    setBusy(true)
    try {
      await post('/api/nutrition/log', {
        date, meal, name: qName.trim(), kcal: parseFloat(qKcal) || 0,
        protein: parseFloat(qProtein) || 0, carbs: parseFloat(qCarbs) || 0,
        fat: parseFloat(qFat) || 0, fiber: parseFloat(qFiber) || 0, serving_label: 'quick macros',
      })
      toast(`${qName.trim()} added to ${mealLabel(meal)}`, 'ok')
      onLogged()
      onClose()
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  const parsedTotals = useMemo(() => {
    if (!aiParsed) return null
    const inc = aiParsed.items.filter((i) => i.include)
    return {
      kcal: inc.reduce((s, i) => s + i.kcal, 0), protein: inc.reduce((s, i) => s + i.protein, 0),
      carbs: inc.reduce((s, i) => s + i.carbs, 0), fat: inc.reduce((s, i) => s + i.fat, 0),
    }
  }, [aiParsed])

  const tabs: Array<{ key: AddTab; label: string }> = [
    { key: 'search', label: 'Search' }, { key: 'quick', label: 'Quick macros' }, { key: 'ai', label: 'AI text' },
    { key: 'photo', label: 'AI photo' }, { key: 'barcode', label: 'Barcode' }, { key: 'recipes', label: 'Recipes' }, { key: 'custom', label: 'Custom' },
  ]

  const title = picked ? picked.name : 'Add food'

  return (
    <Sheet open={open} onClose={onClose} title={title} wide={!picked}>
      {picked ? (
        <div className="food-picked">
          <button type="button" className="btn btn-ghost btn-sm self-start" onClick={() => setPicked(null)}>
            <ArrowLeft size={16} /> Back to foods
          </button>
          <div className="text-text2 text-[13px]">
            {fmt(picked.kcal)} kcal · P {fmt1(picked.protein)} · C {fmt1(picked.carbs)} · F {fmt1(picked.fat)} per 100 g
            {picked.serving_name ? ` · 1 serving = ${picked.serving_name}` : ''}
          </div>
          <div className="form-grid">
            <Field label="Meal">
              <Select value={meal} onChange={(e) => setMeal(e.target.value)}>
                {MEALS.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
              </Select>
            </Field>
            <div className="field">
              <span className="label">Unit</span>
              <Segmented value={qtyUnit} onChange={(v) => { setQtyUnit(v); setQty(v === 'serving' ? '1' : String(picked.serving_g || 100)) }}
                options={[{ value: 'serving', label: 'Servings' }, { value: 'g', label: 'Grams' }]} ariaLabel="Quantity unit" />
            </div>
            <Field label={qtyUnit === 'serving' ? `Servings (1 = ${fmt(picked.serving_g)} g)` : 'Quantity in grams'} className="span-2">
              <div className="flex gap-2">
                <Button variant="secondary" size="sm" icon={<span className="text-lg leading-none">−</span>} aria-label="Decrease quantity"
                  onClick={() => setQty(String(Math.max(0.25, (parseFloat(qty) || 0) - (qtyUnit === 'serving' ? 0.5 : 10))))} />
                <Input type="number" inputMode="decimal" step={qtyUnit === 'serving' ? 0.25 : 5} value={qty} onChange={(e) => setQty(e.target.value)} className="text-center" />
                <Button variant="secondary" size="sm" icon={<Plus size={14} />} aria-label="Increase quantity"
                  onClick={() => setQty(String((parseFloat(qty) || 0) + (qtyUnit === 'serving' ? 0.5 : 10)))} />
              </div>
            </Field>
          </div>
          {pickedMacros && (
            <div className="card card-hot" style={{ padding: 14 }}>
              <div className="overline" style={{ color: 'var(--ice)' }}>{fmt(pickedGrams)} g total</div>
              <div className="flex flex-wrap items-baseline gap-x-5 gap-y-1 mt-1">
                <span className="metric-m">{fmt(pickedMacros.kcal)}<span className="unit">kcal</span></span>
                <span className="text-[13px] text-text2">P <b className="text-text num">{fmt1(pickedMacros.protein)} g</b></span>
                <span className="text-[13px] text-text2">C <b className="text-text num">{fmt1(pickedMacros.carbs)} g</b></span>
                <span className="text-[13px] text-text2">F <b className="text-text num">{fmt1(pickedMacros.fat)} g</b></span>
                <span className="text-[13px] text-text2">Fibre <b className="text-text num">{fmt1(pickedMacros.fiber)} g</b></span>
              </div>
            </div>
          )}
          <Button variant="primary" size="lg" block loading={busy} onClick={logPicked} icon={<Check size={18} weight="bold" />}>
            Add to {mealLabel(meal)}
          </Button>
        </div>
      ) : (
        <div className="stack">
          <div className="flex flex-wrap gap-2">
            {tabs.map((t) => <Chip key={t.key} active={tab === t.key} onClick={() => { setTab(t.key); setAiError(null); setBarcodeError(null) }}>{t.label}</Chip>)}
          </div>
          <Field label="Meal">
            <Select value={meal} onChange={(e) => setMeal(e.target.value)}>
              {MEALS.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
            </Select>
          </Field>

          {tab === 'search' && (
            <>
              <div className="input-wrap">
                <MagnifyingGlass size={17} className="dim" style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)' }} />
                <Input autoFocus placeholder="Search soya, paneer, roti, dal, whey…" value={query} onChange={(e) => setQuery(e.target.value)} style={{ paddingLeft: 36 }} />
              </div>
              <div className="list">
                {searchLoading && !searchData && <div className="flex justify-center py-6"><Spinner /></div>}
                {(searchData?.foods || []).map((f) => (
                  <div key={f.id} className="search-result">
                    <button type="button" className="flex-1 min-w-0 text-left bg-transparent border-0 p-0" onClick={() => pickFood(f)}>
                      <div className="truncate" style={{ fontWeight: 500, fontSize: 14 }}>{f.name}</div>
                      <div className="helper truncate">
                        {fmt(f.kcal)} kcal · P {fmt1(f.protein)} · C {fmt1(f.carbs)} · F {fmt1(f.fat)} / 100 g
                        {f.brand ? ` · ${f.brand}` : ''}
                      </div>
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label="Favourite" onClick={(e) => toggleFav(f, e)}>
                      <Star size={17} weight={f.is_favorite ? 'fill' : 'regular'} className={f.is_favorite ? 'tone-ice' : ''} />
                    </button>
                  </div>
                ))}
                {!searchLoading && searchData && searchData.foods.length === 0 && (
                  <Empty title="No match">Try fewer words, scan a barcode, or add it as a custom food.</Empty>
                )}
              </div>
            </>
          )}

          {tab === 'ai' && (
            <>
              <div className="ai-box">
                <div className="flex items-center gap-2 font-semibold text-[13.5px]"><Sparkle size={17} className="tone-ice" /> Describe your meal, Soma does the math</div>
                <p className="helper" style={{ marginTop: 4 }}>Runs on your local model — no cloud, no per-use cost. First request can take a few seconds.</p>
              </div>
              <Textarea placeholder="e.g. 2 roti, 100g paneer sabzi, 1 katori dal, 1 scoop whey with 250ml milk" value={aiText} onChange={(e) => setAiText(e.target.value)} />
              <div className="flex flex-wrap gap-2">
                {['2 roti, 100g paneer, 1 katori dal', '75g soya chunks + 1 roti + salad', '1 scoop whey + 250ml milk + 1 banana'].map((s) => (
                  <Chip key={s} onClick={() => setAiText(s)}>{s}</Chip>
                ))}
              </div>
              <Button variant="primary" loading={aiBusy} onClick={runParseText} icon={<Sparkle size={17} weight="fill" />}>
                {aiBusy ? 'Local model is reading…' : 'Parse meal'}
              </Button>
              {aiError && <div className="error-text flex items-start gap-1.5"><WarningCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} /><span>{aiError}</span></div>}
            </>
          )}

          {tab === 'photo' && (
            <>
              <div className="ai-box">
                <div className="flex items-center gap-2 font-semibold text-[13.5px]"><Camera size={17} className="tone-ice" /> Snap your plate — local vision estimates portions</div>
                <p className="helper" style={{ marginTop: 4 }}>Uses the local Qwen3-VL model on your GPU. Treat estimates as a starting point and adjust grams.</p>
              </div>
              <Field label="Meal photo">
                <input type="file" accept="image/*" capture="environment" className="input" style={{ paddingTop: 9 }} onChange={(e) => onPhotoFile(e.target.files?.[0] || null)} />
              </Field>
              {photoData && (
                <img src={photoData} alt="Meal preview" style={{ width: '100%', maxHeight: 220, objectFit: 'cover', borderRadius: 12, border: '1px solid var(--line)' }} />
              )}
              <Field label="Optional note" helper="e.g. 'paneer sabzi with 2 rotis, home oil'">
                <Input value={photoHint} onChange={(e) => setPhotoHint(e.target.value)} placeholder="Anything the camera can't know" />
              </Field>
              <Button variant="primary" loading={aiBusy} disabled={!photoData} onClick={runParsePhoto} icon={<Sparkle size={17} weight="fill" />}>
                {aiBusy ? 'Vision model is analysing…' : 'Analyse photo'}
              </Button>
              {aiError && <div className="error-text flex items-start gap-1.5"><WarningCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} /><span>{aiError}</span></div>}
            </>
          )}

          {tab === 'barcode' && (
            <>
              <BarcodeScanner onCode={handleBarcode} />
              {barcodeBusy && <div className="flex items-center gap-2 text-[13px] text-text2"><Spinner size={16} /> Looking up product…</div>}
              {barcodeError && <div className="error-text flex items-start gap-1.5"><WarningCircle size={16} style={{ flexShrink: 0, marginTop: 1 }} /><span>{barcodeError}</span></div>}
            </>
          )}

          {tab === 'recipes' && (
            <>
              {!builderOpen ? (
                <>
                  <Button variant="secondary" icon={<Plus size={16} />} onClick={() => setBuilderOpen(true)}>New recipe / saved meal</Button>
                  {(recipesData?.recipes || []).length === 0 && <Empty title="No recipes yet">Build a recipe once — e.g. "whey oats shake" or "soya rice bowl" — then log it in one tap.</Empty>}
                  <div className="stack" style={{ gap: 10 }}>
                    {(recipesData?.recipes || []).map((r) => (
                      <div key={r.id} className="card card-tight">
                        <div className="flex justify-between gap-2 items-start">
                          <div>
                            <div style={{ fontWeight: 600 }}>{r.name}</div>
                            <div className="helper">
                              per serving: {fmt(r.per_serving.kcal)} kcal · P {fmt1(r.per_serving.protein)} · C {fmt1(r.per_serving.carbs)} · F {fmt1(r.per_serving.fat)}
                            </div>
                          </div>
                          <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label="Delete recipe"
                            onClick={async () => { await del(`/api/recipes/${r.id}`); refetchRecipes(); toast('Recipe deleted', 'info') }}>
                            <Trash size={16} />
                          </button>
                        </div>
                        <div className="flex gap-2 items-center mt-2">
                          <Input type="number" inputMode="decimal" step="0.5" min="0.5" style={{ width: 84, minHeight: 38 }} value={recipeServings[r.id] ?? '1'}
                            onChange={(e) => setRecipeServings((s) => ({ ...s, [r.id]: e.target.value }))} aria-label="Servings" />
                          <span className="helper">servings</span>
                          <Button variant="primary" size="sm" className="ml-auto" loading={busy} onClick={() => logRecipe(r)}>Log recipe</Button>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <>
                  <button type="button" className="btn btn-ghost btn-sm self-start" onClick={() => setBuilderOpen(false)}><ArrowLeft size={16} /> Recipes</button>
                  <div className="form-grid">
                    <Field label="Recipe name" className="span-2"><Input value={rName} onChange={(e) => setRName(e.target.value)} placeholder="e.g. Soya rice bowl" /></Field>
                    <Field label="Servings it makes"><Input type="number" inputMode="decimal" value={rServings} onChange={(e) => setRServings(e.target.value)} /></Field>
                  </div>
                  <Field label="Add ingredient">
                    <Input placeholder="Search a food to add…" value={rItemQuery} onChange={(e) => setRItemQuery(e.target.value)} />
                  </Field>
                  {rItemQuery && (rSearchData?.foods || []).slice(0, 6).map((f) => (
                    <button key={f.id} type="button" className="search-result" onClick={() => { setRItems((it) => [...it, { food: f, qty: String(f.serving_g || 100) }]); setRItemQuery('') }}>
                      <span style={{ fontSize: 13.5 }}>{f.name}</span><Plus size={15} className="tone-ice" />
                    </button>
                  ))}
                  {rItems.map((it, i) => (
                    <div key={i} className="flex gap-2 items-center">
                      <span className="flex-1 text-[13.5px] truncate">{it.food.name}</span>
                      <Input type="number" inputMode="decimal" style={{ width: 88, minHeight: 38 }} value={it.qty} aria-label="grams"
                        onChange={(e) => setRItems((arr) => arr.map((x, j) => (j === i ? { ...x, qty: e.target.value } : x)))} />
                      <span className="helper">g</span>
                      <button type="button" className="btn btn-ghost btn-sm btn-icon" aria-label="Remove" onClick={() => setRItems((arr) => arr.filter((_, j) => j !== i))}><Trash size={15} /></button>
                    </div>
                  ))}
                  <Button variant="primary" loading={busy} disabled={!rItems.length} onClick={saveRecipe}>Save recipe</Button>
                </>
              )}
            </>
          )}

          {tab === 'quick' && (
            <>
              <p className="helper">Fastest path when you already know the numbers — logs directly to your day without saving a food.</p>
              <div className="form-grid">
                <Field label="Meal name / description" className="span-2"><Input value={qName} onChange={(e) => setQName(e.target.value)} placeholder="e.g. Hostel thali, protein shake…" /></Field>
                <Field label="Calories (kcal)"><Input type="number" inputMode="decimal" value={qKcal} onChange={(e) => setQKcal(e.target.value)} /></Field>
                <Field label="Protein (g)"><Input type="number" inputMode="decimal" value={qProtein} onChange={(e) => setQProtein(e.target.value)} /></Field>
                <Field label="Carbs (g)"><Input type="number" inputMode="decimal" value={qCarbs} onChange={(e) => setQCarbs(e.target.value)} /></Field>
                <Field label="Fat (g)"><Input type="number" inputMode="decimal" value={qFat} onChange={(e) => setQFat(e.target.value)} /></Field>
                <Field label="Fibre (g)"><Input type="number" inputMode="decimal" value={qFiber} onChange={(e) => setQFiber(e.target.value)} /></Field>
              </div>
              <Button variant="primary" loading={busy} onClick={logQuick} icon={<Check size={17} weight="bold" />}>Log quick macros to {mealLabel(meal)}</Button>
            </>
          )}

          {tab === 'custom' && (
            <>
              <p className="helper">Enter the label values for one serving — Soma converts everything to per-100 g.</p>
              <div className="form-grid">
                <Field label="Food name" className="span-2"><Input value={cfName} onChange={(e) => setCfName(e.target.value)} placeholder="e.g. Mom's paneer sabzi" /></Field>
                <Field label="Serving name"><Input value={cfServingName} onChange={(e) => setCfServingName(e.target.value)} placeholder="1 katori" /></Field>
                <Field label="Serving size (g)"><Input type="number" inputMode="decimal" value={cfServingG} onChange={(e) => setCfServingG(e.target.value)} /></Field>
                <Field label="Calories / serving"><Input type="number" inputMode="decimal" value={cfKcal} onChange={(e) => setCfKcal(e.target.value)} /></Field>
                <Field label="Protein (g) / serving"><Input type="number" inputMode="decimal" value={cfProtein} onChange={(e) => setCfProtein(e.target.value)} /></Field>
                <Field label="Carbs (g) / serving"><Input type="number" inputMode="decimal" value={cfCarbs} onChange={(e) => setCfCarbs(e.target.value)} /></Field>
                <Field label="Fat (g) / serving"><Input type="number" inputMode="decimal" value={cfFat} onChange={(e) => setCfFat(e.target.value)} /></Field>
                <Field label="Fibre (g) / serving"><Input type="number" inputMode="decimal" value={cfFiber} onChange={(e) => setCfFiber(e.target.value)} /></Field>
              </div>
              <Button variant="primary" loading={busy} onClick={createCustomFood}>Save & add to {mealLabel(meal)}</Button>
            </>
          )}

          {aiParsed && (
            <div className="card card-hot" style={{ padding: 14 }}>
              <div className="flex items-center justify-between gap-2">
                <div className="overline" style={{ color: 'var(--ice)' }}>Check & confirm · {aiParsed.items.length} items</div>
                <span className="num font-bold text-ice">{fmt(parsedTotals?.kcal || 0)} kcal</span>
              </div>
              {aiParsed.notes && <p className="helper" style={{ marginTop: 4 }}>{aiParsed.notes}</p>}
              <div className="mt-2">
                {aiParsed.items.map((it, i) => (
                  <div key={i} className="py-2.5" style={{ borderTop: i ? '1px solid var(--line)' : 'none' }}>
                    <div className="flex items-start gap-2">
                      <input type="checkbox" checked={it.include} onChange={() => toggleParsed(i)} aria-label={`Include ${it.name}`} className="mt-1" style={{ accentColor: 'var(--ice)', width: 17, height: 17 }} />
                      <div className="flex-1 min-w-0">
                        <div className="text-[13.5px] font-medium">{it.matched_name || it.name}</div>
                        <div className="helper">
                          {it.food_id ? 'matched in database' : 'AI estimate — not in database'} · {fmt(it.kcal)} kcal · P {fmt1(it.protein)} · C {fmt1(it.carbs)} · F {fmt1(it.fat)}
                        </div>
                      </div>
                      <div className="flex items-center gap-1">
                        <Input type="number" inputMode="decimal" value={it.quantity_g} style={{ width: 74, minHeight: 36, padding: '4px 8px' }} aria-label={`${it.name} quantity in grams`}
                          onChange={(e) => updateParsedQty(i, Math.max(1, parseFloat(e.target.value) || 0))} />
                        <span className="helper">g</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <Button variant="primary" block loading={busy} disabled={!aiParsed.items.some((i) => i.include)} onClick={logParsed} icon={<Check size={17} weight="bold" />}>
                Log {aiParsed.items.filter((i) => i.include).length} item{aiParsed.items.filter((i) => i.include).length === 1 ? '' : 's'} to {mealLabel(meal)} · {fmt(parsedTotals?.kcal || 0)} kcal
              </Button>
            </div>
          )}
        </div>
      )}
    </Sheet>
  )
}
