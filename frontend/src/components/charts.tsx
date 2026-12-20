import { useId, useMemo, useState } from 'react'
import type { ForecastPoint } from '../lib/types'
import { dateLabel, fmt } from '../lib/format'

export function Sparkline({ values, height = 44, color = 'var(--ice)', fill = true, width = 160 }: {
  values: Array<number | null | undefined>; height?: number; color?: string; fill?: boolean; width?: number
}) {
  const id = useId().replace(/:/g, '')
  const nums = values.filter((v): v is number => typeof v === 'number' && Number.isFinite(v))
  if (nums.length < 2) {
    return <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-hidden="true" />
  }
  const min = Math.min(...nums)
  const max = Math.max(...nums)
  const span = max - min || 1
  const pad = 4
  const pts = values.map((v, i) => {
    const x = pad + (i / Math.max(1, values.length - 1)) * (width - pad * 2)
    const y = typeof v === 'number' ? pad + (1 - (v - min) / span) * (height - pad * 2) : null
    return { x, y }
  })
  let d = ''
  let started = false
  for (const p of pts) {
    if (p.y === null) { started = false; continue }
    d += `${started ? 'L' : 'M'}${p.x.toFixed(1)},${p.y.toFixed(1)} `
    started = true
  }
  const valid = pts.filter((p) => p.y !== null) as Array<{ x: number; y: number }>
  const last = valid[valid.length - 1]
  const area = `${d} L${last.x.toFixed(1)},${height - pad} L${valid[0].x.toFixed(1)},${height - pad} Z`
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="chart" aria-hidden="true">
      <defs>
        <linearGradient id={`sp-${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.25" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      {fill && <path className="chart__area" d={area} fill={`url(#sp-${id})`} />}
      <path className="chart__trend" pathLength={1} d={d} fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      <circle className="chart__dot" cx={last.x} cy={last.y} r="3" fill={color} />
    </svg>
  )
}

interface HistPoint { date: string; weight: number | null; trend: number }

function daysBetween(a: string, b: string): number {
  return Math.round((new Date(b + 'T12:00:00').getTime() - new Date(a + 'T12:00:00').getTime()) / 86400000)
}

export function TrajectoryChart({
  history, forecast, goal, height = 250, showRaw = true,
}: {
  history: HistPoint[]; forecast?: ForecastPoint[]; goal?: number | null; height?: number; showRaw?: boolean
}) {
  const W = 600
  const H = height
  const pad = { l: 42, r: 16, t: 16, b: 26 }
  const [hover, setHover] = useState<number | null>(null)
  const id = useId().replace(/:/g, '')

  const hist = history.length ? history : []
  const firstDate = hist[0]?.date || ''
  const lastHistDate = hist[hist.length - 1]?.date || ''
  const lastTrend = hist.length ? hist[hist.length - 1].trend : null
  const totalDays = forecast && forecast.length && hist.length
    ? daysBetween(firstDate, lastHistDate) + forecast[forecast.length - 1].week * 7
    : Math.max(1, hist.length - 1)

  const allHist = useMemo(() => hist.map((h) => ({
    ...h,
    day: firstDate ? daysBetween(firstDate, h.date) : 0,
  })), [hist, firstDate])

  const fcPts = useMemo(() => {
    if (!forecast || !forecast.length || !hist.length) return []
    const baseDay = daysBetween(firstDate, lastHistDate)
    return forecast.map((f) => ({ ...f, day: baseDay + f.week * 7 }))
  }, [forecast, hist.length, firstDate, lastHistDate])

  const values: number[] = []
  for (const h of allHist) {
    if (h.weight != null) values.push(h.weight)
    values.push(h.trend)
  }
  for (const f of fcPts) { values.push(f.low, f.high, f.weight) }
  if (goal) values.push(goal)
  if (!values.length) {
    return <div className="empty" style={{ height: 160 }}><div className="empty__title">No weight data yet</div></div>
  }
  const yMinRaw = Math.min(...values)
  const yMaxRaw = Math.max(...values)
  const yPad = Math.max(0.7, (yMaxRaw - yMinRaw) * 0.12)
  const yMin = Math.floor((yMinRaw - yPad) * 2) / 2
  const yMax = Math.ceil((yMaxRaw + yPad) * 2) / 2
  const xMax = Math.max(totalDays, 1)
  const sx = (day: number) => pad.l + (day / xMax) * (W - pad.l - pad.r)
  const sy = (v: number) => pad.t + (1 - (v - yMin) / Math.max(0.01, yMax - yMin)) * (H - pad.t - pad.b)
  const yTicks = [yMin, yMin + (yMax - yMin) * 0.33, yMin + (yMax - yMin) * 0.66, yMax]

  const trendPath = allHist.map((h, i) => `${i === 0 ? 'M' : 'L'}${sx(h.day).toFixed(1)},${sy(h.trend).toFixed(1)}`).join(' ')
  const rawPoints = allHist.filter((h) => h.weight != null).map((h) => ({ day: h.day, x: sx(h.day), y: sy(h.weight as number), w: h.weight as number, date: h.date }))
  const areaPath = allHist.length > 1
    ? `${trendPath} L${sx(allHist[allHist.length - 1].day).toFixed(1)},${H - pad.b} L${sx(allHist[0].day).toFixed(1)},${H - pad.b} Z`
    : ''

  let fcLine = ''
  let band = ''
  if (fcPts.length && lastTrend != null) {
    const startX = sx(daysBetween(firstDate, lastHistDate))
    const startY = sy(lastTrend)
    fcLine = `M${startX.toFixed(1)},${startY.toFixed(1)} ` + fcPts.map((f) => `L${sx(f.day).toFixed(1)},${sy(f.weight).toFixed(1)}`).join(' ')
    const upper = fcPts.map((f) => `L${sx(f.day).toFixed(1)},${sy(f.high).toFixed(1)}`).join(' ')
    const lower = [...fcPts].reverse().map((f) => `L${sx(f.day).toFixed(1)},${sy(f.low).toFixed(1)}`).join(' ')
    band = `M${startX.toFixed(1)},${startY.toFixed(1)} ${upper} ${lower} Z`
  }

  // x-axis tick dates
  const xTicks: Array<{ day: number; label: string }> = []
  if (firstDate) {
    const n = 4
    for (let i = 0; i <= n; i++) {
      const day = Math.round((xMax * i) / n)
      const d = new Date(new Date(firstDate + 'T12:00:00').getTime() + day * 86400000)
      const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
      xTicks.push({ day, label: new Date(iso + 'T12:00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }) })
    }
  }
  // Hover items: raw/tread on history dates + forecast weeks
  const hoverDays: number[] = []
  for (const h of allHist) hoverDays.push(h.day)
  for (const f of fcPts) hoverDays.push(f.day)

  const handleMove = (clientX: number, rect: DOMRect) => {
    if (!hoverDays.length) return
    const xView = ((clientX - rect.left) / rect.width) * W
    let best = 0
    let bestDist = Infinity
    hoverDays.forEach((d, i) => {
      const dist = Math.abs(sx(d) - xView)
      if (dist < bestDist) { bestDist = dist; best = i }
    })
    setHover(best)
  }

  const hoverInfo = (() => {
    if (hover == null) return null
    const day = hoverDays[hover]
    if (day == null) return null
    const h = allHist.find((x) => x.day === day)
    const f = fcPts.find((x) => x.day === day)
    const iso = new Date(new Date(firstDate + 'T12:00:00').getTime() + day * 86400000).toISOString().slice(0, 10)
    const x = sx(day)
    const yVal = f ? f.weight : h ? h.trend : yMin
    return { x, y: sy(yVal), date: iso, h, f }
  })()

  return (
    <div className="chart-box">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="chart"
        role="img"
        aria-label="Weight trajectory: raw weigh-ins, smoothed trend and 12-week forecast cone"
        onMouseMove={(e) => handleMove(e.clientX, e.currentTarget.getBoundingClientRect())}
        onMouseLeave={() => setHover(null)}
        onTouchStart={(e) => handleMove(e.touches[0].clientX, e.currentTarget.getBoundingClientRect())}
        onTouchMove={(e) => { handleMove(e.touches[0].clientX, e.currentTarget.getBoundingClientRect()) }}
      >
        <defs>
          <linearGradient id={`area-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--ice)" stopOpacity="0.16" />
            <stop offset="100%" stopColor="var(--ice)" stopOpacity="0" />
          </linearGradient>
          <linearGradient id={`band-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--ice)" stopOpacity="0.22" />
            <stop offset="100%" stopColor="var(--ice)" stopOpacity="0.07" />
          </linearGradient>
        </defs>
        {yTicks.map((t, i) => (
          <g key={i}>
            <line x1={pad.l} x2={W - pad.r} y1={sy(t)} y2={sy(t)} stroke="var(--line)" strokeWidth="1" opacity="0.65" />
            <text x={pad.l - 6} y={sy(t) + 3.5} textAnchor="end">{t.toFixed(1)}</text>
          </g>
        ))}
        {xTicks.map((t, i) => (
          <text key={i} x={sx(t.day)} y={H - 7} textAnchor={i === 0 ? 'start' : i === xTicks.length - 1 ? 'end' : 'middle'}>{t.label}</text>
        ))}
        {goal ? (
          <g>
            <line x1={pad.l} x2={W - pad.r} y1={sy(goal)} y2={sy(goal)} stroke="var(--warn)" strokeWidth="1.2" strokeDasharray="5 5" opacity="0.8" />
            <text x={W - pad.r} y={sy(goal) - 5} textAnchor="end" style={{ fill: 'var(--warn)' }}>GOAL {goal.toFixed(1)}</text>
          </g>
        ) : null}
        {band && <path className="chart__band" d={band} fill={`url(#band-${id})`} />}
        {areaPath && <path className="chart__area" d={areaPath} fill={`url(#area-${id})`} />}
        {showRaw && (
          <g className="chart__dots">
            {rawPoints.map((p, i) => <circle key={i} cx={p.x} cy={p.y} r="2.3" fill="var(--text-3)" opacity="0.75" />)}
          </g>
        )}
        {trendPath && <path className="chart__trend" pathLength={1} d={trendPath} fill="none" stroke="var(--ice)" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />}
        {fcLine && <path className="chart__forecast" d={fcLine} fill="none" stroke="var(--ice)" strokeWidth="2.1" strokeDasharray="4 4" strokeLinecap="round" vectorEffect="non-scaling-stroke" />}
        {fcPts.length > 0 && fcPts.filter((f) => f.week % 4 === 0 || f === fcPts[fcPts.length - 1]).map((f) => (
          <g key={f.week}>
            <circle cx={sx(f.day)} cy={sy(f.weight)} r="3" fill="var(--bg)" stroke="var(--ice)" strokeWidth="1.6" />
            <text x={sx(f.day)} y={sy(f.high) - 7} textAnchor={f === fcPts[fcPts.length - 1] ? 'end' : 'middle'} style={{ fill: 'var(--text-2)' }}>{f.weight.toFixed(1)}</text>
          </g>
        ))}
        {allHist.length > 0 && lastTrend != null && !fcPts.length && (
          <circle cx={sx(allHist[allHist.length - 1].day)} cy={sy(lastTrend)} r="4.2" fill="var(--ice)" />
        )}
        {hoverInfo && (
          <g>
            <line x1={hoverInfo.x} x2={hoverInfo.x} y1={pad.t} y2={H - pad.b} stroke="var(--line-strong)" strokeWidth="1" vectorEffect="non-scaling-stroke" />
            <circle cx={hoverInfo.x} cy={hoverInfo.y} r="4.5" fill="var(--ice)" stroke="var(--bg)" strokeWidth="2" />
          </g>
        )}
      </svg>
      {hoverInfo && (
        <div className="chart-tip" style={{ left: `${(hoverInfo.x / W) * 100}%`, top: `${(hoverInfo.y / H) * 100}%` }}>
          <div className="font-cond" style={{ fontWeight: 700, letterSpacing: '0.05em' }}>{dateLabel(hoverInfo.date, { day: 'numeric', month: 'short' })}</div>
          {hoverInfo.h && <div>Trend {hoverInfo.h.trend.toFixed(1)} kg</div>}
          {hoverInfo.h?.weight != null && <div>Scale {hoverInfo.h.weight.toFixed(1)} kg</div>}
          {hoverInfo.f && <div>Forecast {hoverInfo.f.weight.toFixed(1)} kg ({hoverInfo.f.low.toFixed(1)}–{hoverInfo.f.high.toFixed(1)})</div>}
        </div>
      )}
    </div>
  )
}

export function BarChart({ data, height = 150, color = 'var(--ice)', unit = '', formatValue }: {
  data: Array<{ label: string; value: number; highlight?: boolean; secondary?: number }>
  height?: number
  color?: string
  unit?: string
  formatValue?: (v: number) => string
}) {
  const W = 600
  const H = height
  const pad = { l: 8, r: 8, t: 16, b: 24 }
  if (!data.length) {
    return <div className="empty" style={{ height: 120 }}><div className="empty__title">No data yet</div></div>
  }
  const max = Math.max(1, ...data.map((d) => d.value))
  const n = data.length
  const slot = (W - pad.l - pad.r) / n
  const bw = Math.min(34, Math.max(8, slot * 0.58))
  const labelEvery = n > 16 ? Math.ceil(n / 8) : n > 10 ? 2 : 1
  const sy = (v: number) => pad.t + (1 - v / max) * (H - pad.t - pad.b)
  const ticks = [0.5, 1].map((f) => max * f)
  return (
    <div className="chart-box">
      <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Bar chart">
        {ticks.map((t, i) => (
          <g key={i}>
            <line x1={pad.l} x2={W - pad.r} y1={sy(t)} y2={sy(t)} stroke="var(--line)" strokeWidth="1" opacity="0.6" />
            <text x={pad.l} y={sy(t) - 4}>{formatValue ? formatValue(t) : Math.round(t)}{unit}</text>
          </g>
        ))}
        <line x1={pad.l} x2={W - pad.r} y1={sy(0)} y2={sy(0)} stroke="var(--line)" strokeWidth="1" />
        {data.map((d, i) => {
          const h = Math.max(0, sy(0) - sy(d.value))
          const x = pad.l + i * slot + (slot - bw) / 2
          return (
            <g key={i}>
              <rect
                x={x} y={sy(d.value)} width={bw} height={h} rx={Math.min(4, bw / 2)}
                fill={d.highlight ? color : 'var(--line-strong)'}
                style={{ transition: 'height 300ms var(--ease)' }}
              >
                <title>{d.label}: {formatValue ? formatValue(d.value) : d.value}{unit}</title>
              </rect>
              {d.highlight && h > 2 && (
                <rect x={x} y={sy(d.value)} width={bw} height={Math.min(3, h)} rx={1.5} fill="var(--text)" opacity="0.65" />
              )}
              {(i % labelEvery === 0 || i === n - 1) && (
                <text x={x + bw / 2} y={H - 7} textAnchor="middle">{d.label}</text>
              )}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

export function WeightDelta({ value, digits = 1, invert = false }: { value: number | null | undefined; digits?: number; invert?: boolean }) {
  if (value == null || Number.isNaN(value)) return null
  const good = invert ? value < 0 : value > 0
  const cls = Math.abs(value) < 0.01 ? 'delta-flat' : good ? 'delta-up' : 'delta-down'
  return <span className={`delta ${cls}`}>{value > 0 ? '+' : ''}{fmt(value, digits)}</span>
}
