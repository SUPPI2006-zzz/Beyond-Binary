import { Activity } from 'lucide-react'

/** Interactive SVG instrument readout driven by actual lab parameters & computed outputs. */
export function LabInstrumentPanel({ lab, params = {}, output = null }) {
  if (!lab) return null
  const numericEntries = Object.entries(params)
    .filter(([, v]) => typeof v === 'number' || !Number.isNaN(Number(v)))
    .slice(0, 4)

  const amp = Math.min(28, Math.max(8, Number(numericEntries[0]?.[1] || 14)))
  const freq = Math.min(0.06, Math.max(0.015, Number(numericEntries[1]?.[1] || 2) * 0.008))

  const points = []
  for (let x = 0; x <= 320; x += 10) {
    const y = 36 + Math.sin(x * freq) * amp
    points.push(`${x},${y.toFixed(1)}`)
  }

  return (
    <div className="rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 space-y-2">
      <div className="flex items-center justify-between text-xs">
        <span className="inline-flex items-center gap-1.5 font-data uppercase tracking-wider text-[var(--bb-cobalt-text)]">
          <Activity className="h-3.5 w-3.5" aria-hidden="true" />
          Simulated Instrument Readout · {lab.title}
        </span>
        <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">Mathematical Simulation (Non-Physical)</span>
      </div>
      <svg viewBox="0 0 320 72" className="w-full h-16 rounded bg-[var(--bb-surface)] border border-[var(--bb-border)]" aria-hidden="true">
        <line x1="0" y1="36" x2="320" y2="36" stroke="var(--bb-border)" strokeDasharray="3 4" />
        <polyline fill="none" stroke="var(--bb-cobalt)" strokeWidth="2.2" points={points.join(' ')} />
      </svg>
      <div className="flex flex-wrap gap-3 font-data text-[11px] text-[var(--bb-ink-muted)]">
        {numericEntries.map(([k, v]) => (
          <span key={k}>
            {k}: <strong className="text-[var(--bb-ink)]">{String(v)}</strong>
          </span>
        ))}
        {output?.simulation_label && (
          <span className="text-[var(--bb-emerald-ink)] font-semibold">{output.simulation_label}</span>
        )}
      </div>
    </div>
  )
}
