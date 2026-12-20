import { useState } from 'react'
import { Plus } from '@phosphor-icons/react'
import { Button, Field, Input, Select } from './ui'
import { ApiError, errorMessage, post } from '../lib/api'
import { MUSCLE_LABELS } from '../lib/format'
import { useToast } from '../state/AppContext'

const LOAD_TYPES = ['machine', 'cable', 'barbell', 'dumbbell', 'assisted', 'bodyweight']

export default function NewExerciseForm({ onCreated }: { onCreated: () => void }) {
  const { toast } = useToast()
  const [name, setName] = useState('')
  const [muscle, setMuscle] = useState('chest')
  const [loadType, setLoadType] = useState('machine')
  const [increment, setIncrement] = useState('2.5')
  const [busy, setBusy] = useState(false)

  async function create() {
    if (!name.trim()) { toast('Name the new exercise', 'warn'); return }
    setBusy(true)
    try {
      await post('/api/workouts/exercises', {
        name: name.trim(), muscle_group: muscle, load_type: loadType,
        increment_kg: parseFloat(increment) || 2.5,
        equipment: loadType === 'machine' ? 'Machine' : loadType === 'cable' ? 'Cable' : loadType,
      })
      toast(`"${name.trim()}" added to the library`, 'ok')
      setName('')
      onCreated()
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) toast(`"${name.trim()}" already exists in the library`, 'err')
      else toast(errorMessage(e), 'err')
    } finally { setBusy(false) }
  }

  return (
    <div className="card card-tight">
      <div className="card-title mb-2">New exercise</div>
      <div className="form-grid">
        <Field label="Name" className="span-2"><Input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Viking press" /></Field>
        <Field label="Muscle group">
          <Select value={muscle} onChange={(e) => setMuscle(e.target.value)}>
            {Object.entries(MUSCLE_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </Select>
        </Field>
        <Field label="Load type">
          <Select value={loadType} onChange={(e) => setLoadType(e.target.value)}>
            {LOAD_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </Select>
        </Field>
        <Field label="Increment (kg)"><Input type="number" inputMode="decimal" step="0.5" min="0" value={increment} onChange={(e) => setIncrement(e.target.value)} /></Field>
      </div>
      <Button variant="secondary" size="sm" className="mt-3" icon={<Plus size={15} />} loading={busy} onClick={create}>Create exercise</Button>
    </div>
  )
}
