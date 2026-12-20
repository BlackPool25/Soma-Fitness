import { useState } from 'react'
import {
  Bell, Check, Info, Plus, Sparkle, Trash, WarningCircle, X,
} from '@phosphor-icons/react'
import {
  Badge, Button, Card, Chip, Empty, Field, Input, PageHeader, ProgressBar, Ring, Segmented, Select, Sheet, Skeleton, Stat, Textarea, Toggle,
} from '../components/ui'

const SWATCHES = [
  ['bg', '#0c0d0e'], ['surface', '#141517'], ['raised', '#1b1d20'], ['hover', '#25272b'],
  ['line', '#2b2e33'], ['text', '#f5efe6'], ['text2', '#b4aea4'], ['ice', '#6fe3ff'],
  ['sun', '#ffae76'], ['ok', '#67e0ae'], ['warn', '#f2c95e'], ['bad', '#ff6f82'], ['info', '#8ca0ff'],
]

export default function Primitives() {
  const [seg, setSeg] = useState<'a' | 'b' | 'c'>('a')
  const [chip, setChip] = useState(true)
  const [toggle, setToggle] = useState(true)
  const [sheet, setSheet] = useState(false)
  const [text, setText] = useState('')
  return (
    <div className="page">
      <PageHeader title="Primitive showcase" sub="Design-system state harness · /dev/primitives" />
      <div className="stack">
        <Card>
          <div className="card-title mb-2">Color tokens</div>
          <div className="swatches">
            {SWATCHES.map(([name, hex]) => (
              <div key={name} className="swatch">
                <div className="swatch__chip" style={{ background: `var(--${name === 'bg' ? 'bg' : name === 'surface' ? 'surface' : name === 'raised' ? 'surface-raised' : name === 'hover' ? 'surface-hover' : name})` }} />
                <div className="swatch__meta">{name} · {hex}</div>
              </div>
            ))}
          </div>
        </Card>

        <div className="grid grid-auto">
          <Card>
            <div className="card-title mb-2">Buttons</div>
            <div className="flex flex-wrap gap-2 items-center">
              <Button variant="primary" icon={<Plus size={16} weight="bold" />}>Primary</Button>
              <Button variant="secondary">Secondary</Button>
              <Button variant="ghost">Ghost</Button>
              <Button variant="danger" icon={<Trash size={15} />}>Danger</Button>
              <Button variant="primary" loading>Loading</Button>
              <Button variant="secondary" disabled>Disabled</Button>
              <Button variant="secondary" size="sm">Small</Button>
              <Button variant="primary" size="lg">Large CTA</Button>
              <Button variant="ghost" icon={<X size={17} />} aria-label="Close" />
            </div>
          </Card>
          <Card>
            <div className="card-title mb-2">Chips, badges, segmented</div>
            <div className="flex flex-wrap gap-2 mb-3">
              <Chip active={chip} onClick={() => setChip((c) => !c)}>Active chip</Chip>
              <Chip>Idle chip</Chip>
              <Badge>Neutral</Badge><Badge tone="ice">Ice</Badge><Badge tone="sun">Warm</Badge><Badge tone="ok">On target</Badge>
              <Badge tone="warn">Plateau</Badge><Badge tone="bad">Error</Badge><Badge tone="info">Info</Badge>
            </div>
            <Segmented value={seg} onChange={setSeg} ariaLabel="Showcase segmented"
              options={[{ value: 'a', label: 'Week' }, { value: 'b', label: 'Month' }, { value: 'c', label: 'Year' }]} />
            <div className="mt-3 flex items-center gap-3">
              <Toggle on={toggle} onChange={setToggle} label="Showcase toggle" />
              <span className="helper">Toggle is {toggle ? 'on' : 'off'}</span>
            </div>
          </Card>
          <Card>
            <div className="card-title mb-2">Progress & stats</div>
            <ProgressBar value={72} />
            <div className="mt-3"><ProgressBar value={40} color="var(--warn)" height={8} /></div>
            <div className="mt-3"><ProgressBar value={95} color="var(--info)" height={8} /></div>
            <div className="flex gap-6 mt-4">
              <Stat label="Protein" value="148" unit="g" sub="of 160 g" />
              <Stat label="Readiness" value="82" sub="Primed" />
            </div>
            <div className="mt-4 flex gap-4 items-center">
              <Ring value={75} size={96} stroke={9}><div className="metric-m">75%</div></Ring>
              <Ring value={30} size={72} stroke={8} color="var(--warn)"><div className="text-[13px] num font-bold">30</div></Ring>
            </div>
          </Card>
          <Card>
            <div className="card-title mb-2">Forms</div>
            <div className="stack" style={{ gap: 10 }}>
              <Field label="Text input" helper="Helper text below."><Input placeholder="Placeholder" value={text} onChange={(e) => setText(e.target.value)} /></Field>
              <Field label="Error state" error="This field is required."><Input placeholder="Invalid input" /></Field>
              <Field label="Select"><Select defaultValue="b"><option value="a">Option A</option><option value="b">Option B</option></Select></Field>
              <Field label="Textarea"><Textarea placeholder="Write something…" /></Field>
            </div>
          </Card>
          <Card>
            <div className="card-title mb-2">Feedback states</div>
            <div className="flex flex-col gap-2">
              <div className="flex items-center gap-2 text-[13px] tone-ok"><Check size={16} weight="bold" /> Success — entry logged.</div>
              <div className="flex items-center gap-2 text-[13px] tone-warn"><WarningCircle size={16} /> Warning — hold load today.</div>
              <div className="flex items-center gap-2 text-[13px]" style={{ color: 'var(--bad)' }}><X size={16} /> Error — could not save.</div>
              <div className="flex items-center gap-2 text-[13px] tone-info"><Info size={16} /> Info — model calibrating.</div>
              <Skeleton height={16} /><Skeleton height={16} width="70%" />
              <div className="flex gap-2"><Button variant="primary" icon={<Sparkle size={16} />} onClick={() => setSheet(true)}>Open sheet</Button><Button variant="secondary" icon={<Bell size={16} />}>Reminders</Button></div>
            </div>
          </Card>
          <div className="flex flex-col gap-3">
            <Empty title="Empty state" action={<Button size="sm">Primary action</Button>}>A short explanation of how to fill this region.</Empty>
          </div>
        </div>
      </div>
      <Sheet open={sheet} onClose={() => setSheet(false)} title="Sheet primitive"
        footer={<><Button variant="ghost" onClick={() => setSheet(false)}>Cancel</Button><Button variant="primary" className="flex-1" onClick={() => setSheet(false)}>Confirm</Button></>}>
        <p className="text-text2 text-[14px]">Bottom sheet on mobile, centred modal on desktop. Escape closes, backdrop click closes, body scroll locked. Content scrolls inside the body region.</p>
      </Sheet>
    </div>
  )
}
