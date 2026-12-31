import { useEffect, useRef, useState } from 'react'
import { motion, useScroll, useTransform } from 'motion/react'
import { useMotionMode } from '../../context/MotionContext'

/** Scroll-driven SVG journey connector that draws itself with scroll progress. */
export function ScrollJourneyLine({ className = '' }) {
  const { mode } = useMotionMode()
  const ref = useRef(null)
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start 0.85', 'end 0.3'] })
  const pathLength = useTransform(scrollYProgress, [0, 1], [0.08, 1])
  const reduced = mode === 'lite' || mode === 'minimal'

  return (
    <div ref={ref} className={`w-full py-3 ${className}`} aria-hidden="true">
      <svg viewBox="0 0 900 44" className="w-full h-9 overflow-visible" fill="none">
        <path
          d="M 8 22 C 180 4, 300 40, 450 22 C 600 4, 720 40, 892 22"
          stroke="var(--bb-border-strong)"
          strokeWidth="2"
          strokeDasharray="4 6"
        />
        <motion.path
          d="M 8 22 C 180 4, 300 40, 450 22 C 600 4, 720 40, 892 22"
          stroke="var(--bb-cobalt)"
          strokeWidth="3"
          strokeLinecap="round"
          style={reduced ? undefined : { pathLength }}
        />
      </svg>
    </div>
  )
}

/** Independent 3-variable CSS custom property scroll lockup (--hero-type-y, --hero-type-scale, --hero-type-alpha). */
export function CinematicHeroLockup({ eyebrow, title, subtitle, className = '' }) {
  const { mode } = useMotionMode()
  const ref = useRef(null)
  const reduced = mode === 'lite' || mode === 'minimal'
  const [vars, setVars] = useState({ y: 0, scale: 1, alpha: 1 })

  useEffect(() => {
    if (reduced) return
    const onScroll = () => {
      if (!ref.current) return
      const rect = ref.current.getBoundingClientRect()
      const progress = Math.max(0, Math.min(1, -rect.top / Math.max(rect.height, 260)))
      setVars({
        y: Math.round(-progress * 38),
        scale: Number((1 - progress * 0.12).toFixed(3)),
        alpha: Number((1 - progress * 0.35).toFixed(3)),
      })
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [reduced])

  const charCount = Math.max(10, String(title || '').length)

  return (
    <div
      ref={ref}
      style={{
        '--hero-type-y': `${vars.y}px`,
        '--hero-type-scale': vars.scale,
        '--hero-type-alpha': vars.alpha,
        transform: reduced ? undefined : 'translateY(var(--hero-type-y)) scale(var(--hero-type-scale))',
        opacity: reduced ? 1 : 'var(--hero-type-alpha)',
      }}
      className={`transition-transform duration-75 will-change-transform ${className}`}
    >
      {eyebrow && <div className="bb-label-caps mb-2">{eyebrow}</div>}
      <h2
        className="font-editorial font-bold tracking-[-0.035em] leading-[0.95] text-[var(--bb-ink)]"
        style={{ fontSize: `min(clamp(1.75rem, 4.5vw, 3.5rem), calc(92vw / (${charCount} * 0.44)))` }}
      >
        {title}
      </h2>
      {subtitle && <p className="mt-2 max-w-2xl text-sm text-[var(--bb-ink-muted)]">{subtitle}</p>}
    </div>
  )
}

/** Scroll-based sticky stacking card deck for dossier milestones. */
export function StackingCardsDeck({ cards = [], className = '' }) {
  return (
    <div className={`space-y-4 ${className}`}>
      {cards.map((card, idx) => (
        <div
          key={card.id || idx}
          style={{ top: `${5.25 + idx * 0.75}rem` }}
          className="sticky rounded-[16px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-5 shadow-[var(--bb-shadow-stamp)] transition-transform duration-200"
        >
          <div className="flex items-center justify-between gap-2 mb-1.5">
            <span className="font-data text-[11px] uppercase tracking-widest text-[var(--bb-cobalt-text)]">
              {card.badge || `Layer 0${idx + 1}`}
            </span>
            {card.meta && <span className="font-data text-[11px] text-[var(--bb-ink-subtle)]">{card.meta}</span>}
          </div>
          <h4 className="font-editorial text-lg font-semibold text-[var(--bb-ink)]">{card.title}</h4>
          <p className="mt-1 text-xs md:text-sm text-[var(--bb-ink-muted)] leading-relaxed">{card.body}</p>
        </div>
      ))}
    </div>
  )
}

/** Measured horizontal scrolling card rail with live Arctic progress meter. */
export function MeasuredHorizontalRail({ items = [], title = 'Verified Track Rail', className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const containerRef = useRef(null)
  const trackRef = useRef(null)
  const [progress, setProgress] = useState(0)
  const [overflowW, setOverflowW] = useState(0)

  useEffect(() => {
    const measure = () => {
      if (!containerRef.current || !trackRef.current) return
      setOverflowW(Math.max(0, trackRef.current.scrollWidth - containerRef.current.clientWidth))
    }
    measure()
    window.addEventListener('resize', measure)
    return () => window.removeEventListener('resize', measure)
  }, [items])

  return (
    <div ref={containerRef} className={`space-y-3 overflow-hidden ${className}`}>
      <div className="flex items-center justify-between gap-3">
        <div className="bb-label-caps">{title}</div>
        <div className="flex items-center gap-2 font-data text-[11px] text-[var(--bb-ink-muted)]">
          <span>Scroll Rail</span>
          <input
            aria-label="Scroll horizontal rail"
            type="range"
            min={0}
            max={100}
            value={Math.round(progress * 100)}
            onChange={(e) => setProgress(Number(e.target.value) / 100)}
            className="w-28 accent-[var(--bb-cobalt)]"
          />
        </div>
      </div>

      <div
        ref={trackRef}
        style={
          reduced
            ? undefined
            : { transform: `translate3d(${-progress * overflowW}px, 0, 0)`, transition: 'transform 120ms ease-out' }
        }
        className={reduced ? 'flex flex-wrap justify-center gap-3' : 'flex flex-nowrap gap-4 will-change-transform'}
      >
        {items.map((item, idx) => (
          <div
            key={item.id || idx}
            className="flex-[0_0_clamp(230px,26vw,310px)] rounded-[14px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-4 flex flex-col justify-between gap-2"
          >
            <div>
              <div className="font-data text-[10px] uppercase tracking-widest text-[var(--bb-cobalt-text)]">
                {item.tag || `TRACK ${idx + 1}`}
              </div>
              <div className="mt-1 font-editorial text-base font-bold text-[var(--bb-ink)]">{item.title}</div>
              <p className="mt-1 text-xs text-[var(--bb-ink-muted)] line-clamp-2">{item.summary}</p>
            </div>
            <div className="font-data text-[11px] text-[var(--bb-emerald-ink)]">{item.meta}</div>
          </div>
        ))}
      </div>

      <div className="h-1 w-full rounded-full bg-[var(--bb-surface-muted)] overflow-hidden">
        <div
          className="h-full bg-[var(--bb-cobalt)] transition-all duration-150"
          style={{ width: `${Math.max(8, Math.round(progress * 100))}%` }}
        />
      </div>
    </div>
  )
}

/** 22-line harmonic sine contour canvas that pauses off-screen and respects reduced motion. */
export function ParallaxContourPlate({ className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const canvasRef = useRef(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let visible = true
    const obs = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
    })
    obs.observe(canvas)

    let raf = 0
    let t = 0
    const draw = () => {
      const w = (canvas.width = canvas.clientWidth || 640)
      const h = (canvas.height = canvas.clientHeight || 220)
      ctx.clearRect(0, 0, w, h)
      const isDark = document.documentElement.getAttribute('data-theme') === 'dark'
      for (let i = 0; i < 22; i++) {
        ctx.beginPath()
        const isAccent = i % 5 === 0
        ctx.strokeStyle = isAccent
          ? isDark
            ? 'rgba(45, 212, 191, 0.35)'
            : 'rgba(79, 70, 229, 0.28)'
          : isDark
          ? 'rgba(148, 163, 184, 0.14)'
          : 'rgba(15, 23, 42, 0.09)'
        ctx.lineWidth = isAccent ? 1.5 : 1
        const baseY = (h / 23) * (i + 1)
        for (let x = 0; x <= w; x += 12) {
          const y = baseY + Math.sin(x * 0.012 + t + i * 0.35) * 9 + Math.cos(x * 0.005 - t * 0.6) * 5
          if (x === 0) ctx.moveTo(x, y)
          else ctx.lineTo(x, y)
        }
        ctx.stroke()
      }
      if (!reduced && visible) {
        t += 0.018
        raf = requestAnimationFrame(draw)
      }
    }
    draw()
    return () => {
      cancelAnimationFrame(raf)
      obs.disconnect()
    }
  }, [reduced])

  return <canvas ref={canvasRef} className={`w-full h-full pointer-events-none ${className}`} aria-hidden="true" />
}

/** Scroll-driven 3-chapter transition band backed by ParallaxContourPlate. */
export function ScrollChapterBand({ chapters = [], className = '' }) {
  const [activeIdx, setActiveIdx] = useState(0)
  const ref = useRef(null)

  useEffect(() => {
    const onScroll = () => {
      if (!ref.current) return
      const rect = ref.current.getBoundingClientRect()
      const vh = window.innerHeight || 800
      const prog = Math.max(0, Math.min(0.999, (vh - rect.top) / (vh + rect.height)))
      setActiveIdx(Math.min(chapters.length - 1, Math.floor(prog * chapters.length)))
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [chapters.length])

  return (
    <section ref={ref} className={`relative overflow-hidden rounded-[18px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-6 md:p-8 ${className}`}>
      <div className="absolute inset-0 opacity-75">
        <ParallaxContourPlate />
      </div>
      <div className="relative z-10 space-y-4">
        <div className="bb-label-caps">Chapter Progression · Click or Scroll</div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {chapters.map((ch, idx) => (
            <button
              key={ch.id || idx}
              type="button"
              onClick={() => setActiveIdx(idx)}
              style={{ opacity: idx === activeIdx ? 1 : 0.38 }}
              className="text-left rounded-[12px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)]/95 p-4 transition-opacity duration-300 cursor-pointer"
            >
              <div className="font-data text-[10px] uppercase tracking-widest text-[var(--bb-cobalt-text)]">
                Chapter 0{idx + 1}
              </div>
              <div className="mt-1 font-editorial text-lg font-bold text-[var(--bb-ink)]">{ch.title}</div>
              <p className="mt-1 text-xs text-[var(--bb-ink-muted)] leading-relaxed">{ch.body}</p>
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
