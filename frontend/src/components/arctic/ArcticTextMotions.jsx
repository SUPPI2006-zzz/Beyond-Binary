import { useEffect, useRef, useState } from 'react'
import { motion, useScroll, useTransform } from 'motion/react'
import { ArrowRight, ShieldCheck, Sparkles, Terminal } from 'lucide-react'
import { useMotionMode } from '../../context/MotionContext'

/** Responsive H3 heading with tight tracking and smooth theme transitions. */
export function ArcticHeading({ children, className = '' }) {
  return (
    <h3
      className={`font-editorial font-bold tracking-[-0.03em] leading-[1.05] text-[var(--bb-ink)] transition-colors duration-300 ${className}`}
      style={{ fontSize: 'clamp(1.35rem, 2.8vw, 2.35rem)' }}
    >
      {children}
    </h3>
  )
}

/** Per-letter fade, upward slide, and blur-reduction reveal. */
export function BlurLetterReveal({ text, className = '', delayStep = 0.024 }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'

  if (reduced) {
    return <span className={className}>{text}</span>
  }

  return (
    <span className={`inline-flex flex-wrap ${className}`} aria-label={text}>
      {Array.from(text).map((ch, idx) => (
        <motion.span
          key={`${idx}-${ch}`}
          aria-hidden="true"
          initial={{ opacity: 0, y: 14, filter: 'blur(8px)' }}
          whileInView={{ opacity: 1, y: 0, filter: 'blur(0px)' }}
          viewport={{ once: true, amount: 0.4 }}
          transition={{ duration: 0.42, delay: Math.min(idx * delayStep, 0.7), ease: [0.22, 1, 0.36, 1] }}
          className="inline-block whitespace-pre"
        >
          {ch}
        </motion.span>
      ))}
    </span>
  )
}

/** Per-word inline-block stagger reveal (38ms step) for editorial copy. */
export function StaggeredWordReveal({ text, className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const words = String(text || '').split(' ')

  if (reduced) {
    return <span className={className}>{text}</span>
  }

  return (
    <span className={className}>
      {words.map((word, idx) => (
        <motion.span
          key={`${idx}-${word}`}
          initial={{ opacity: 0, y: '0.42em' }}
          whileInView={{ opacity: 1, y: '0em' }}
          viewport={{ once: true, amount: 0.25 }}
          transition={{ duration: 0.4, delay: Math.min(idx * 0.038, 0.6), ease: [0.22, 1, 0.36, 1] }}
          className="inline-block mr-[0.26em]"
        >
          {word}
        </motion.span>
      ))}
    </span>
  )
}

/** Bottom-up clip-path wipe on an exact duplicate overlay. */
export function ClipWipeManifesto({ text, className = '' }) {
  const { mode } = useMotionMode()
  const ref = useRef(null)
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start 0.85', 'end 0.35'] })
  const wipe = useTransform(scrollYProgress, [0, 1], ['0%', '100%'])
  const clipPath = useTransform(wipe, (v) => `inset(calc(100% - ${v}) 0 0 0)`)
  const scale = useTransform(scrollYProgress, [0, 1], [1, 1.03])
  const reduced = mode === 'lite' || mode === 'minimal'

  return (
    <div ref={ref} className={`relative py-10 md:py-14 ${className}`}>
      <motion.div style={reduced ? undefined : { scale }} className="relative mx-auto max-w-4xl">
        <p
          aria-hidden={!reduced}
          className="font-editorial font-bold leading-[1.08] tracking-[-0.03em] text-[var(--bb-ink)]/30 select-none"
          style={{ fontSize: 'clamp(1.75rem, 4.4vw, 3.6rem)' }}
        >
          {text}
        </p>
        {!reduced && (
          <motion.p
            style={{
              fontSize: 'clamp(1.75rem, 4.4vw, 3.6rem)',
              clipPath,
            }}
            className="pointer-events-none absolute inset-0 font-editorial font-bold leading-[1.08] tracking-[-0.03em] text-[var(--bb-ink)]"
          >
            {text}
          </motion.p>
        )}
      </motion.div>
    </div>
  )
}

/** Continuous horizontal text flow with inline icons acting as conjunctions. */
export function TickerSentenceFlow({ className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'

  const content = (
    <div className="flex items-center gap-6 whitespace-nowrap px-4 font-editorial text-lg md:text-2xl font-semibold tracking-tight text-[var(--bb-ink)]">
      <span>In every verified task, discover</span>
      <Sparkles className="h-5 w-5 text-[var(--bb-cobalt-text)] shrink-0" aria-hidden="true" />
      <span className="text-[var(--bb-cobalt-text)]">real demonstrated ability</span>
      <ArrowRight className="h-4 w-4 text-[var(--bb-ink-muted)] shrink-0" aria-hidden="true" />
      <span>backed by cryptographic receipts</span>
      <ShieldCheck className="h-5 w-5 text-[var(--bb-emerald-ink)] shrink-0" aria-hidden="true" />
      <span>built for fair, skill-first hiring</span>
      <Terminal className="h-5 w-5 text-[var(--bb-plasma-cyan)] shrink-0" aria-hidden="true" />
    </div>
  )

  return (
    <div className={`overflow-hidden border-y border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] py-4 ${className}`}>
      <div className={reduced ? 'flex flex-wrap justify-center gap-2' : 'flex w-max animate-[bb-ticker_28s_linear_infinite] hover:[animation-play-state:paused]'}>
        {content}
        {!reduced && <div aria-hidden="true">{content}</div>}
      </div>
    </div>
  )
}

/** Cursor-responsive variable-font TextPressure effect throttled with rAF. */
export function TextPressure({ text = 'ARCTIC', maxDistance = 180, className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const containerRef = useRef(null)
  const charRefs = useRef([])
  const [styles, setStyles] = useState(() => Array.from(text).map(() => ({ wght: 500, wdth: 100 })))
  const mouseRef = useRef({ x: -9999, y: -9999 })
  const rafRef = useRef(0)

  useEffect(() => {
    if (reduced) return
    const update = () => {
      const next = charRefs.current.map((el) => {
        if (!el) return { wght: 500, wdth: 100 }
        const rect = el.getBoundingClientRect()
        const cx = rect.left + rect.width / 2
        const cy = rect.top + rect.height / 2
        const dist = Math.hypot(mouseRef.current.x - cx, mouseRef.current.y - cy)
        const ratio = Math.max(0, 1 - dist / maxDistance)
        return {
          wght: Math.round(420 + ratio * 480),
          wdth: Math.round(92 + ratio * 28),
        }
      })
      setStyles(next)
    }
    const onMove = (e) => {
      mouseRef.current = { x: e.clientX, y: e.clientY }
      cancelAnimationFrame(rafRef.current)
      rafRef.current = requestAnimationFrame(update)
    }
    const node = containerRef.current
    node?.addEventListener('mousemove', onMove)
    return () => {
      node?.removeEventListener('mousemove', onMove)
      cancelAnimationFrame(rafRef.current)
    }
  }, [maxDistance, reduced, text])

  return (
    <div
      ref={containerRef}
      className={`inline-flex flex-wrap justify-center select-none ${className}`}
      aria-label={text}
    >
      {Array.from(text).map((ch, idx) => {
        const s = styles[idx] || { wght: 500, wdth: 100 }
        return (
          <span
            key={`${idx}-${ch}`}
            ref={(el) => {
              charRefs.current[idx] = el
            }}
            aria-hidden="true"
            className="inline-block transition-[font-weight,transform] duration-75"
            style={{
              fontWeight: s.wght,
              fontVariationSettings: `'wght' ${s.wght}, 'wdth' ${s.wdth}`,
              transform: reduced ? undefined : `scaleX(${(s.wdth / 100).toFixed(3)})`,
            }}
          >
            {ch === ' ' ? '\u00A0' : ch}
          </span>
        )
      })}
    </div>
  )
}
