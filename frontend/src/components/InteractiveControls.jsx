import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Search, X } from 'lucide-react'
import { useMotionMode } from '../context/MotionContext'

/**
 * Expressive Toggle Switch with squash-and-stretch elastic spring physics.
 * Static instant flip in Lite Mode.
 */
export function SquashToggle({ checked, onChange, label, id, ariaLabel, className = '' }) {
  const { mode, config } = useMotionMode()
  return (
    <label htmlFor={id} className={`inline-flex items-center gap-2 cursor-pointer select-none ${className}`}>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={ariaLabel || label}
        onClick={() => onChange(!checked)}
        className={`relative inline-flex h-6 w-11 items-center rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 cursor-pointer transition-colors ${
          checked ? 'bg-[var(--bb-violet)]' : 'bg-[var(--bb-surface)]'
        }`}
      >
        <motion.span
          layout={mode !== 'lite'}
          transition={config.spring}
          whileTap={mode === 'immersive' ? { scaleX: 1.28, scaleY: 0.78 } : undefined}
          className="block h-4 w-4 rounded-[2px] bg-[var(--bb-surface-elevated)] border border-[var(--bb-border-strong)]"
          style={{ marginLeft: checked ? 'auto' : '0' }}
        />
      </button>
      {label && <span className="text-xs font-medium text-[var(--bb-ink)]">{label}</span>}
    </label>
  )
}

/**
 * Accessible Hold-to-Confirm button for destructive actions (~1.2s continuous hold).
 * Cancels on early release. Also supports an instant accessible confirmation dialog fallback.
 */
export function HoldToConfirmButton({
  onConfirm,
  children = 'Hold to delete',
  holdMs = 1200,
  className = '',
}) {
  const { mode } = useMotionMode()
  const [holding, setHolding] = useState(false)
  const [progress, setProgress] = useState(0)
  const [showDialog, setShowDialog] = useState(false)
  const startRef = useRef(0)
  const rafRef = useRef(0)

  const cancelHold = () => {
    setHolding(false)
    setProgress(0)
    if (rafRef.current) {
      window.cancelAnimationFrame(rafRef.current)
      rafRef.current = 0
    }
  }

  const startHold = () => {
    if (mode === 'lite') {
      setShowDialog(true)
      return
    }
    setHolding(true)
    startRef.current = performance.now()
    const tick = (now) => {
      const pct = Math.min(100, ((now - startRef.current) / holdMs) * 100)
      setProgress(pct)
      if (pct >= 100) {
        cancelHold()
        onConfirm?.()
        return
      }
      rafRef.current = window.requestAnimationFrame(tick)
    }
    rafRef.current = window.requestAnimationFrame(tick)
  }

  useEffect(() => () => cancelHold(), [])

  return (
    <span className="relative inline-flex items-center gap-1.5">
      <button
        type="button"
        onPointerDown={startHold}
        onPointerUp={cancelHold}
        onPointerLeave={cancelHold}
        onPointerCancel={cancelHold}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            setShowDialog(true)
          }
        }}
        className={`relative overflow-hidden rounded-[4px] border border-[var(--bb-coral)] px-2.5 py-1 text-xs font-medium text-[var(--bb-coral-ink)] bg-[var(--bb-surface-elevated)] cursor-pointer select-none ${className}`}
      >
        <span
          aria-hidden="true"
          className="absolute inset-y-0 left-0 bg-[var(--bb-coral)]/25 transition-none"
          style={{ width: `${progress}%` }}
        />
        <span className="relative z-10">{holding ? `Holding ${Math.round(progress)}%` : children}</span>
      </button>

      {showDialog && (
        <span
          role="alertdialog"
          aria-label="Confirm destructive action"
          className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] px-2 py-1 text-[11px]"
        >
          <span>Confirm?</span>
          <button
            type="button"
            onClick={() => { setShowDialog(false); onConfirm?.() }}
            className="underline font-semibold text-[var(--bb-coral-ink)] cursor-pointer"
          >
            Yes
          </button>
          <button
            type="button"
            onClick={() => setShowDialog(false)}
            className="underline cursor-pointer"
          >
            Cancel
          </button>
        </span>
      )}
    </span>
  )
}

/**
 * Interactive Search Expansion control with debounced input and Escape collapse.
 */
export function ExpandableSearch({ value, onChange, placeholder = 'Search…', label = 'Search' }) {
  const [expanded, setExpanded] = useState(Boolean(value))
  const inputRef = useRef(null)
  const { mode, config } = useMotionMode()

  useEffect(() => {
    if (expanded) inputRef.current?.focus()
  }, [expanded])

  return (
    <div className="inline-flex items-center">
      {!expanded ? (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          aria-label={label}
          className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]"
        >
          <Search className="h-3.5 w-3.5" aria-hidden="true" />
          <span>{label}</span>
        </button>
      ) : (
        <motion.div
          initial={mode === 'lite' ? false : { width: 120, opacity: 0.8 }}
          animate={{ width: 240, opacity: 1 }}
          transition={{ duration: config.durationBase }}
          className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-violet)] bg-[var(--bb-surface-elevated)] px-2.5 py-1"
        >
          <Search className="h-3.5 w-3.5 text-[var(--bb-ink-muted)] shrink-0" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                onChange('')
                setExpanded(false)
              }
            }}
            placeholder={placeholder}
            aria-label={label}
            className="w-full bg-transparent text-xs focus:outline-none"
          />
          <button
            type="button"
            aria-label="Clear search"
            onClick={() => { onChange(''); setExpanded(false) }}
            className="text-[var(--bb-ink-muted)] cursor-pointer"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </motion.div>
      )}
    </div>
  )
}

/**
 * Restrained pointer velocity & direction perspective tilt wrapper.
 * Automatically disabled on touch devices and in Lite Mode.
 */
export function VelocityTiltCard({ children, className = '', maxDeg = 7 }) {
  const { mode } = useMotionMode()
  const [tilt, setTilt] = useState({ rx: 0, ry: 0 })
  const lastRef = useRef({ x: 0, y: 0, t: 0 })

  const enabled =
    mode === 'immersive' &&
    typeof window !== 'undefined' &&
    window.matchMedia &&
    window.matchMedia('(hover: hover) and (pointer: fine)').matches

  const onMove = (e) => {
    if (!enabled) return
    const rect = e.currentTarget.getBoundingClientRect()
    const now = performance.now()
    const dx = e.clientX - (lastRef.current.x || e.clientX)
    const dt = Math.max(16, now - (lastRef.current.t || now))
    const vx = Math.max(-1, Math.min(1, dx / dt))
    lastRef.current = { x: e.clientX, y: e.clientY, t: now }

    const px = (e.clientX - rect.left) / rect.width - 0.5
    const py = (e.clientY - rect.top) / rect.height - 0.5
    setTilt({
      rx: Math.max(-maxDeg, Math.min(maxDeg, -py * maxDeg * 1.6)),
      ry: Math.max(-maxDeg, Math.min(maxDeg, px * maxDeg * 1.6 + vx * 2.5)),
    })
  }

  const onLeave = () => {
    if (enabled) setTilt({ rx: 0, ry: 0 })
  }

  return (
    <div
      onMouseMove={onMove}
      onMouseLeave={onLeave}
      style={
        enabled
          ? {
              transform: `perspective(1000px) rotateX(${tilt.rx.toFixed(2)}deg) rotateY(${tilt.ry.toFixed(2)}deg)`,
              transition: 'transform 160ms ease-out',
            }
          : undefined
      }
      className={className}
    >
      {children}
    </div>
  )
}

export { AnimatePresence }
