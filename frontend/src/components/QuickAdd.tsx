import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Barbell, Camera, Drop, ForkKnife, Heartbeat, Moon, Scales, Sparkle, Barcode, Plus,
} from '@phosphor-icons/react'
import AddFoodSheet, { type AddTab } from './AddFoodSheet'
import DailyCheckinSheet from './DailyCheckin'
import { Button, Field, Input, Sheet } from './ui'
import { useToast } from '../state/AppContext'
import { errorMessage, post, todayISO } from '../lib/api'

interface QuickCtx {
  openQuickAdd: (opts?: { tab?: AddTab; meal?: string }) => void
  version: number
  bumpVersion: () => void
}
const Ctx = createContext<QuickCtx>({ openQuickAdd: () => {}, version: 0, bumpVersion: () => {} })
export function useQuickAdd() { return useContext(Ctx) }

const QUICK_WATER = [
  { ml: 250, label: '1 glass' }, { ml: 500, label: '500 ml' }, { ml: 1000, label: '1 litre' },
]

export function QuickAddProvider({ children }: { children: ReactNode }) {
  const { toast } = useToast()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [foodOpen, setFoodOpen] = useState(false)
  const [foodTab, setFoodTab] = useState<AddTab>('search')
  const [foodMeal, setFoodMeal] = useState('lunch')
  const [checkinOpen, setCheckinOpen] = useState(false)
  const [weightOpen, setWeightOpen] = useState(false)
  const [weight, setWeight] = useState('')
  const [busy, setBusy] = useState(false)
  const [version, setVersion] = useState(0)

  const bumpVersion = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    const onSynced = () => bumpVersion()
    window.addEventListener('soma:synced', onSynced)
    return () => window.removeEventListener('soma:synced', onSynced)
  }, [bumpVersion])

  const openQuickAdd = useCallback((opts?: { tab?: AddTab; meal?: string }) => {
    if (opts?.tab) {
      setFoodTab(opts.tab)
      setFoodMeal(opts.meal || 'lunch')
      setFoodOpen(true)
    } else {
      setMenuOpen(true)
    }
  }, [])

  const ctx = useMemo<QuickCtx>(() => ({ openQuickAdd, version, bumpVersion }), [openQuickAdd, version, bumpVersion])

  function openFood(tab: AddTab) {
    setMenuOpen(false)
    setFoodTab(tab)
    setFoodMeal(guessMeal())
    setFoodOpen(true)
  }

  async function addWater(ml: number) {
    try {
      await post(`/api/daily/${todayISO()}/water`, { delta_ml: ml })
      toast(`+${ml} ml water`, 'ok')
      bumpVersion()
      setMenuOpen(false)
    } catch (e) {
      toast(errorMessage(e), 'err')
    }
  }

  async function saveWeight() {
    const w = parseFloat(weight)
    if (!(w >= 30 && w <= 250)) { toast('Enter a valid weight in kg', 'warn'); return }
    setBusy(true)
    try {
      await post('/api/body/logs', { date: todayISO(), weight_kg: w })
      toast(`Weight ${w} kg logged`, 'ok')
      setWeight('')
      bumpVersion()
      setWeightOpen(false)
      setMenuOpen(false)
    } catch (e) {
      toast(errorMessage(e), 'err')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Ctx.Provider value={ctx}>
      {children}

      <Sheet open={menuOpen} onClose={() => setMenuOpen(false)} title="Quick add">
        <div className="stack">
          <div className="grid grid-cols-2 gap-2.5">
            <button type="button" className="card card-hover text-left flex items-center gap-3 p-3.5" onClick={() => openFood('search')}>
              <ForkKnife size={22} className="tone-ice" /><div><div style={{ fontWeight: 600, fontSize: 14 }}>Food search</div><div className="helper">Database + Indian foods</div></div>
            </button>
            <button type="button" className="card card-hover text-left flex items-center gap-3 p-3.5" onClick={() => openFood('ai')}>
              <Sparkle size={22} className="tone-ice" /><div><div style={{ fontWeight: 600, fontSize: 14 }}>AI text meal</div><div className="helper">Type it, we parse it</div></div>
            </button>
            <button type="button" className="card card-hover text-left flex items-center gap-3 p-3.5" onClick={() => openFood('photo')}>
              <Camera size={22} className="tone-ice" /><div><div style={{ fontWeight: 600, fontSize: 14 }}>AI photo</div><div className="helper">Local vision model</div></div>
            </button>
            <button type="button" className="card card-hover text-left flex items-center gap-3 p-3.5" onClick={() => openFood('barcode')}>
              <Barcode size={22} className="tone-ice" /><div><div style={{ fontWeight: 600, fontSize: 14 }}>Barcode scan</div><div className="helper">Packaged foods</div></div>
            </button>
          </div>
          <div className="card card-tight">
            <div className="overline mb-2">Hydration</div>
            <div className="grid grid-cols-3 gap-2">
              {QUICK_WATER.map((w) => (
                <Button key={w.ml} variant="secondary" size="sm" icon={<Drop size={15} className="tone-info" />} onClick={() => addWater(w.ml)}>
                  +{w.ml} ml
                </Button>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-3 gap-2">
            <Button variant="secondary" icon={<Scales size={16} className="tone-ice" />} onClick={() => { setMenuOpen(false); setWeightOpen(true) }}>Weight</Button>
            <Button variant="secondary" icon={<Heartbeat size={16} className="tone-ice" />} onClick={() => { setMenuOpen(false); setCheckinOpen(true) }}>Check-in</Button>
            <Button variant="secondary" icon={<Barbell size={16} className="tone-ice" />} onClick={() => { setMenuOpen(false); navigate('/training') }}>Train</Button>
          </div>
        </div>
      </Sheet>

      <AddFoodSheet
        open={foodOpen}
        onClose={() => setFoodOpen(false)}
        onLogged={bumpVersion}
        date={todayISO()}
        initialTab={foodTab}
        defaultMeal={foodMeal}
      />

      <DailyCheckinSheet
        open={checkinOpen}
        onClose={() => setCheckinOpen(false)}
        date={todayISO()}
        onSaved={bumpVersion}
      />

      <Sheet
        open={weightOpen}
        onClose={() => setWeightOpen(false)}
        title="Log weight"
        footer={<Button variant="primary" block loading={busy} onClick={saveWeight}>Save weigh-in</Button>}
      >
        <div className="stack">
          <p className="helper" style={{ marginTop: -4 }}>Morning, after the toilet, before food — the cleanest signal for the trend model.</p>
          <Field label="Weight today (kg)">
            <Input autoFocus type="number" inputMode="decimal" step="0.1" placeholder="e.g. 84.6" value={weight} onChange={(e) => setWeight(e.target.value)} />
          </Field>
        </div>
      </Sheet>
    </Ctx.Provider>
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
