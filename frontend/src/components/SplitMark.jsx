import { Check, Clock, AlertTriangle, XCircle, Minus } from 'lucide-react'

const STATUS_META = {
  verified: { label: 'Verified', icon: Check, color: 'var(--bb-emerald)', ink: 'var(--bb-emerald-ink)' },
  confirmed: { label: 'Confirmed', icon: Check, color: 'var(--bb-emerald)', ink: 'var(--bb-emerald-ink)' },
  completed: { label: 'Completed', icon: Check, color: 'var(--bb-emerald)', ink: 'var(--bb-emerald-ink)' },
  provisional: { label: 'Provisional', icon: Clock, color: 'var(--bb-cobalt)', ink: 'var(--bb-cobalt-text)' },
  unverified: { label: 'Unverified', icon: AlertTriangle, color: 'var(--bb-coral)', ink: 'var(--bb-coral-ink)' },
  missing: { label: 'Missing evidence', icon: Minus, color: 'var(--bb-coral)', ink: 'var(--bb-coral-ink)' },
  invalid: { label: 'Invalid', icon: XCircle, color: 'var(--bb-coral)', ink: 'var(--bb-coral-ink)' },
  revoked: { label: 'Revoked', icon: XCircle, color: 'var(--bb-coral)', ink: 'var(--bb-coral-ink)' },
}

/**
 * Signature motif: a circle divided into two halves representing unverified vs verified.
 * - verified/confirmed/completed: both halves filled in Verified Emerald.
 * - provisional: left half filled only.
 * - unverified/missing/invalid/revoked: empty or crossed mark.
 * Always pairs icon + text label when `showLabel` is true (never color alone).
 */
export function SplitMark({ state = 'unverified', size = 20, showLabel = false, label, className = '' }) {
  const meta = STATUS_META[state] || STATUS_META.unverified
  const textLabel = label || meta.label
  const Icon = meta.icon
  const r = 9
  const isFull = state === 'verified' || state === 'confirmed' || state === 'completed'
  const isHalf = state === 'provisional'
  const isCrossed = state === 'invalid' || state === 'revoked'

  return (
    <span className={`inline-flex items-center gap-1.5 ${className}`} data-status={state}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden="true"
        className="shrink-0"
      >
        <circle cx="12" cy="12" r={r} stroke={meta.color} strokeWidth="1.75" />
        {(isFull || isHalf) && (
          <path d={`M12 ${12 - r} A ${r} ${r} 0 0 0 12 ${12 + r} Z`} fill={meta.color} />
        )}
        {isFull && (
          <path d={`M12 ${12 - r} A ${r} ${r} 0 0 1 12 ${12 + r} Z`} fill={meta.color} />
        )}
        <line x1="12" y1={12 - r} x2="12" y2={12 + r} stroke={isFull ? 'var(--bb-bg)' : meta.color} strokeWidth="1.25" />
        {isCrossed && (
          <line x1="6" y1="6" x2="18" y2="18" stroke={meta.color} strokeWidth="1.75" />
        )}
      </svg>
      {showLabel && (
        <span className="inline-flex items-center gap-1 font-data text-xs font-medium" style={{ color: meta.ink }}>
          <Icon className="h-3 w-3 shrink-0" aria-hidden="true" />
          <span>{textLabel}</span>
        </span>
      )}
    </span>
  )
}
