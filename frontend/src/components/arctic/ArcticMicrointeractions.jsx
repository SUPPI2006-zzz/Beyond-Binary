import { useEffect, useState } from 'react'
import { motion } from 'motion/react'
import { ChevronDown } from 'lucide-react'
import { useMotionMode } from '../../context/MotionContext'

/** 3D perspective card tilt with cursor-aware border spotlight (disabled in Lite/minimal). */
export function TiltGlowCard({ children, className = '', maxTilt = 5 }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, gx: 50, gy: 50, active: false })

  return (
    <div
      onMouseMove={(e) => {
        if (reduced) return
        const rect = e.currentTarget.getBoundingClientRect()
        const px = (e.clientX - rect.left) / Math.max(rect.width, 1)
        const py = (e.clientY - rect.top) / Math.max(rect.height, 1)
        setTilt({
          rx: (0.5 - py) * maxTilt * 2,
          ry: (px - 0.5) * maxTilt * 2,
          gx: Math.round(px * 100),
          gy: Math.round(py * 100),
          active: true,
        })
      }}
      onMouseLeave={() => setTilt({ rx: 0, ry: 0, gx: 50, gy: 50, active: false })}
      style={{
        transform: reduced ? undefined : `perspective(900px) rotateX(${tilt.rx.toFixed(2)}deg) rotateY(${tilt.ry.toFixed(2)}deg)`,
        backgroundImage:
          !reduced && tilt.active
            ? `radial-gradient(280px circle at ${tilt.gx}% ${tilt.gy}%, rgba(99, 102, 241, 0.12), transparent 65%)`
            : undefined,
      }}
      className={`transition-transform duration-150 ease-[cubic-bezier(0.22,1,0.36,1)] ${className}`}
    >
      {children}
    </div>
  )
}

/** Smooth SVG progress ring for learning, mastery, and round completion. */
export function AnimatedProgressRing({ value = 0, max = 100, size = 54, strokeWidth = 5, label = '' }) {
  const pct = Math.max(0, Math.min(100, max > 0 ? (value / max) * 100 : 0))
  const r = (size - strokeWidth) / 2
  const circ = 2 * Math.PI * r
  const offset = circ - (pct / 100) * circ

  return (
    <div className="inline-flex items-center gap-2" aria-label={label || `${Math.round(pct)}%`}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--bb-surface-muted)" strokeWidth={strokeWidth} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--bb-cobalt)"
          strokeWidth={strokeWidth}
          strokeDasharray={circ}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-[stroke-dashoffset] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]"
        />
      </svg>
      <span className="font-data text-xs font-semibold text-[var(--bb-ink)]">{Math.round(pct)}%</span>
    </div>
  )
}

/** Real-data animated numerical counter (renders target immediately under reduced motion). */
export function AnimatedCounter({ value = 0, suffix = '', className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const [display, setDisplay] = useState(value)

  useEffect(() => {
    if (reduced) {
      setDisplay(value)
      return
    }
    let raf = 0
    const start = performance.now()
    const from = 0
    const dur = 360
    const tick = (now) => {
      const p = Math.min(1, (now - start) / dur)
      const eased = 1 - Math.pow(1 - p, 3)
      setDisplay(Math.round(from + (value - from) * eased))
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [reduced, value])

  return <span className={`font-data tabular-nums ${className}`}>{display}{suffix}</span>
}

/** Animated checkmark badge for verified/completed milestones. */
export function MorphingCheckmark({ active = true, size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="10" stroke="var(--bb-emerald-ink)" strokeWidth="2" opacity={active ? 1 : 0.35} />
      <motion.path
        d="M7.5 12.5l3 3 6-6.5"
        stroke="var(--bb-emerald-ink)"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        initial={false}
        animate={{ pathLength: active ? 1 : 0 }}
        transition={{ duration: 0.25 }}
      />
    </svg>
  )
}

/** Accessible expandable accordion with smooth transition. */
export function SpringAccordion({ title, children, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)]">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-4 py-3 text-left text-xs font-semibold text-[var(--bb-ink)] cursor-pointer"
      >
        <span>{title}</span>
        <ChevronDown className={`h-4 w-4 transition-transform duration-200 ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </button>
      {open && <div className="border-t border-[var(--bb-border)] px-4 py-3 text-xs text-[var(--bb-ink-muted)]">{children}</div>}
    </div>
  )
}

/** Gradient text sweep + masked reveal heading. */
export function GradientSweepHeading({ children, className = '' }) {
  return (
    <span
      className={`bg-gradient-to-r from-[var(--bb-ink)] via-[var(--bb-cobalt-text)] to-[var(--bb-plasma-cyan)] bg-clip-text text-transparent ${className}`}
    >
      {children}
    </span>
  )
}
