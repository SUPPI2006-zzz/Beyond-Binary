import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { Loader2, Check } from 'lucide-react'
import { useMotionMode } from '../context/MotionContext'

export function FadeIn({ children, delay = 0, className = '' }) {
  const { mode, config } = useMotionMode()
  if (mode === 'lite') {
    return <div className={className}>{children}</div>
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: config.durationBase, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export function StaggerGroup({ children, className = '' }) {
  const { mode } = useMotionMode()
  if (mode === 'lite') {
    return <div className={className}>{children}</div>
  }
  return (
    <motion.div
      initial="hidden"
      animate="visible"
      variants={{
        hidden: {},
        visible: { transition: { staggerChildren: 0.045 } },
      }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

export function PillIndicator({ layoutId = 'active-pill', className = '' }) {
  const { config } = useMotionMode()
  if (config.tapPillIndicator === 'off') {
    return (
      <span
        aria-hidden="true"
        className={`absolute inset-0 rounded-[4px] bg-[var(--bb-surface)] border border-[var(--bb-border-strong)] ${className}`}
      />
    )
  }
  return (
    <motion.span
      layoutId={layoutId}
      transition={config.spring}
      aria-hidden="true"
      className={`absolute inset-0 rounded-[4px] bg-[var(--bb-surface)] border border-[var(--bb-border-strong)] ${className}`}
    />
  )
}

export function SkeletonSwap({ loading, skeleton, children, className = '' }) {
  const { mode, config } = useMotionMode()
  if (mode === 'lite') {
    return <div className={className}>{loading ? skeleton : children}</div>
  }
  return (
    <div className={className}>
      <AnimatePresence mode="wait" initial={false}>
        {loading ? (
          <motion.div
            key="skeleton"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: config.durationFast }}
          >
            {skeleton}
          </motion.div>
        ) : (
          <motion.div
            key="content"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: config.durationFast }}
          >
            {children}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export function ProgressButton({
  state = 'idle', // 'idle' | 'loading' | 'success' | 'error'
  onClick,
  disabled,
  children,
  loadingLabel = 'Working…',
  successLabel = 'Done',
  progressPct = null, // determinate only when real progress data exists
  type = 'button',
  className = '',
}) {
  const { mode } = useMotionMode()
  const isLoading = state === 'loading'
  const isSuccess = state === 'success'

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled || isLoading}
      aria-busy={isLoading}
      className={`relative inline-flex items-center justify-center gap-2 rounded-[4px] px-4 py-2 text-sm font-medium bg-[var(--bb-violet)] text-[var(--bb-violet-ink)] border border-transparent cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed ${className}`}
    >
      {isLoading && (
        <Loader2
          className={`h-4 w-4 shrink-0 ${mode === 'lite' ? '' : 'animate-spin'}`}
          aria-hidden="true"
        />
      )}
      {isSuccess && <Check className="h-4 w-4 shrink-0" aria-hidden="true" />}
      <span>
        {isLoading
          ? `${loadingLabel}${progressPct !== null ? ` ${Math.round(progressPct)}%` : ''}`
          : isSuccess
            ? successLabel
            : children}
      </span>
    </button>
  )
}

export function OriginMenu({ triggerLabel, triggerIcon: TriggerIcon, children, align = 'right' }) {
  const [open, setOpen] = useState(false)
  const containerRef = useRef(null)
  const { mode, config } = useMotionMode()

  useEffect(() => {
    if (!open) return undefined
    const onDocClick = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false)
      }
    }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onDocClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDocClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const posClass = align === 'left' ? 'left-0' : 'right-0'
  return (
    <div ref={containerRef} className="relative inline-block">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--bb-ink)] cursor-pointer hover:bg-[var(--bb-surface)]"
      >
        {TriggerIcon && <TriggerIcon className="h-3.5 w-3.5" aria-hidden="true" />}
        <span>{triggerLabel}</span>
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            role="menu"
            initial={mode === 'lite' ? false : { opacity: 0, scale: 0.96, y: -4 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={mode === 'lite' ? undefined : { opacity: 0, scale: 0.96, y: -4 }}
            transition={{ duration: config.durationFast }}
            style={{ transformOrigin: align === 'left' ? 'top left' : 'top right' }}
            className={`absolute ${posClass} mt-2 z-50 min-w-[240px] rounded-[4px] bb-glass p-2 shadow-[var(--bb-shadow-stamp)]`}
          >
            {typeof children === 'function' ? children(() => setOpen(false)) : children}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

/**
 * Custom segmented proficiency meter with visible empty slots for missing evidence.
 * Always displays exact numeric value (e.g. "2 / 4") so missing evidence cannot be hidden.
 */
export function SegmentedMeter({ value = 0, max = 4, state = 'confirmed', label, className = '' }) {
  const { mode, config } = useMotionMode()
  const clamped = Math.max(0, Math.min(max, Number(value) || 0))
  const fillColor =
    state === 'provisional'
      ? 'var(--bb-violet)'
      : state === 'gap' || state === 'missing'
        ? 'var(--bb-coral)'
        : 'var(--bb-emerald)'

  return (
    <div
      className={`inline-flex items-center gap-2 ${className}`}
      role="meter"
      aria-label={label || 'Proficiency level'}
      aria-valuenow={clamped}
      aria-valuemin={0}
      aria-valuemax={max}
    >
      <div className="inline-flex items-center gap-1">
        {Array.from({ length: max }).map((_, idx) => {
          const filled = idx < clamped
          return (
            <motion.span
              key={idx}
              initial={mode === 'lite' || !filled ? false : { scaleY: 0.4, opacity: 0.5 }}
              animate={{ scaleY: 1, opacity: 1 }}
              transition={{ duration: config.durationBase, delay: mode === 'lite' ? 0 : idx * 0.04 }}
              className="block h-3.5 w-5 border border-[var(--bb-border-strong)]"
              style={{
                backgroundColor: filled ? fillColor : 'transparent',
                borderStyle: filled ? 'solid' : 'dashed',
              }}
            />
          )
        })}
      </div>
      <span className="font-data text-xs font-medium text-[var(--bb-ink)]">
        {clamped} / {max}
      </span>
    </div>
  )
}

export function AnimatedBar({ value = 0, max = 100, color = 'var(--bb-emerald)', label, className = '' }) {
  const { mode, config } = useMotionMode()
  const pct = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0

  return (
    <div className={`flex items-center gap-2 ${className}`} role="meter" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="h-2.5 flex-1 border border-[var(--bb-border-strong)] bg-transparent overflow-hidden">
        <motion.div
          initial={mode === 'lite' ? false : { width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: config.durationSlow, ease: [0.22, 1, 0.36, 1] }}
          className="h-full"
          style={{ backgroundColor: color }}
        />
      </div>
      <span className="font-data text-xs font-medium w-12 text-right">{Math.round(value)}%</span>
    </div>
  )
}
