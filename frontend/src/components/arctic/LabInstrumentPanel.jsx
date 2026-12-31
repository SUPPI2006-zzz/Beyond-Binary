import { Activity } from 'lucide-react'

/** Subject-specific interactive SVG instrument readout for all 8 virtual laboratories. */
export function LabInstrumentPanel({ lab, params = {}, output = null }) {
  if (!lab) return null
  const lid = String(lab.lab_id || '').toLowerCase()
  const numericEntries = Object.entries(params)
    .filter(([, v]) => typeof v === 'number' || !Number.isNaN(Number(v)))
    .slice(0, 4)

  const v1 = Number(numericEntries[0]?.[1] || 14)
  const v2 = Number(numericEntries[1]?.[1] || 2)
  const amp = Math.min(28, Math.max(8, v1))
  const freq = Math.min(0.06, Math.max(0.015, v2 * 0.008))

  const points = []
  for (let x = 0; x <= 320; x += 10) {
    const y = 36 + Math.sin(x * freq) * amp
    points.push(`${x},${y.toFixed(1)}`)
  }

  const isCircuit = lid.includes('circuit') || lid.includes('logic')
  const isChem = lid.includes('chem')

  return (
    <div className="rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 space-y-2.5">
      <div className="flex items-center justify-between text-xs">
        <span className="inline-flex items-center gap-1.5 font-data uppercase tracking-wider text-[var(--bb-cobalt-text)]">
          <Activity className="h-3.5 w-3.5" aria-hidden="true" />
          Subject Instrument · {lab.title}
        </span>
        <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">Mathematical Simulation (Non-Physical)</span>
      </div>

      {isCircuit ? (
        <div className="flex items-center justify-between rounded bg-[var(--bb-surface)] border border-[var(--bb-border)] px-4 py-3 font-data text-xs">
          <span>Gate Input A={String(params.input_a ?? 1)} · B={String(params.input_b ?? 0)}</span>
          <span className="text-[var(--bb-cobalt-text)]">──► Logic Probe: {output?.outputs?.result ?? 'Ready'}</span>
        </div>
      ) : isChem ? (
        <div className="flex items-center gap-3 rounded bg-[var(--bb-surface)] border border-[var(--bb-border)] px-4 py-2.5 font-data text-xs">
          <div className="h-9 w-7 rounded-b border-2 border-[var(--bb-cobalt)] flex items-end overflow-hidden">
            <div className="w-full bg-[var(--bb-plasma-cyan)]/60" style={{ height: `${Math.min(95, Math.max(20, Math.round(v1 * 5)))}%` }} />
          </div>
          <span>Titration / Molarity Vessel · Computed pH / Yield: {output?.outputs ? JSON.stringify(output.outputs).slice(0, 48) : 'Adjust parameters & run'}</span>
        </div>
      ) : (
        <svg viewBox="0 0 320 72" className="w-full h-16 rounded bg-[var(--bb-surface)] border border-[var(--bb-border)]" aria-hidden="true">
          <line x1="0" y1="36" x2="320" y2="36" stroke="var(--bb-border)" strokeDasharray="3 4" />
          <polyline fill="none" stroke="var(--bb-cobalt)" strokeWidth="2.2" points={points.join(' ')} />
        </svg>
      )}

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
