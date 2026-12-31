import { useEffect, useRef, useState } from 'react'
import { useMotionMode } from '../../context/MotionContext'

const ARCTIC_PALETTES = [
  ['#4F46E5', '#0D9488', '#6366F1'],
  ['#0EA5E9', '#14B8A6', '#818CF8'],
  ['#2563EB', '#10B981', '#A78BFA'],
]

/** Local cursor-responsive Arctic tubes canvas (zero external CDN dependencies, reduced-motion safe). */
export function ArcticTubesBackground({ children, className = '', enableClickInteraction = true }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const canvasRef = useRef(null)
  const [paletteIdx, setPaletteIdx] = useState(0)
  const pointerRef = useRef({ x: 0.5, y: 0.5 })

  useEffect(() => {
    if (reduced) return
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
    const colors = ARCTIC_PALETTES[paletteIdx % ARCTIC_PALETTES.length]
    const draw = () => {
      const w = (canvas.width = canvas.clientWidth || 800)
      const h = (canvas.height = canvas.clientHeight || 260)
      ctx.clearRect(0, 0, w, h)
      const px = pointerRef.current.x * w
      const py = pointerRef.current.y * h

      colors.forEach((col, i) => {
        ctx.beginPath()
        ctx.strokeStyle = col
        ctx.globalAlpha = 0.28
        ctx.lineWidth = 4 - i * 0.7
        for (let x = 0; x <= w; x += 20) {
          const pull = Math.exp(-Math.abs(x - px) / 220) * (py - h / 2) * 0.45
          const y = h / 2 + Math.sin(x * 0.01 + t + i * 1.4) * 28 + pull
          if (x === 0) ctx.moveTo(x, y)
          else ctx.lineTo(x, y)
        }
        ctx.stroke()
      })
      ctx.globalAlpha = 1
      if (visible) {
        t += 0.025
        raf = requestAnimationFrame(draw)
      }
    }
    draw()
    return () => {
      cancelAnimationFrame(raf)
      obs.disconnect()
    }
  }, [paletteIdx, reduced])

  return (
    <div
      onMouseMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect()
        pointerRef.current = {
          x: (e.clientX - rect.left) / Math.max(rect.width, 1),
          y: (e.clientY - rect.top) / Math.max(rect.height, 1),
        }
      }}
      onClick={() => {
        if (enableClickInteraction) setPaletteIdx((p) => (p + 1) % ARCTIC_PALETTES.length)
      }}
      className={`relative overflow-hidden rounded-[18px] border border-[var(--bb-border)] bg-[var(--bb-surface)] ${className}`}
    >
      {!reduced && (
        <canvas ref={canvasRef} className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true" />
      )}
      <div className="relative z-10">{children}</div>
    </div>
  )
}

/** Inertia-based curved circular gallery with drag, wheel, and keyboard Left/Right controls. */
export function ArcticCircularGallery({ items = [], bend = 2.6, className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const [offset, setOffset] = useState(0)
  const dragging = useRef(false)
  const startX = useRef(0)

  if (!items.length) return null

  return (
    <div
      tabIndex={0}
      role="region"
      aria-label="Curved Credential & Role Gallery"
      onKeyDown={(e) => {
        if (e.key === 'ArrowRight') setOffset((p) => p + 1)
        if (e.key === 'ArrowLeft') setOffset((p) => p - 1)
      }}
      onMouseDown={(e) => {
        dragging.current = true
        startX.current = e.clientX
      }}
      onMouseMove={(e) => {
        if (!dragging.current) return
        const dx = e.clientX - startX.current
        if (Math.abs(dx) > 36) {
          setOffset((p) => p + (dx < 0 ? 1 : -1))
          startX.current = e.clientX
        }
      }}
      onMouseUp={() => {
        dragging.current = false
      }}
      onMouseLeave={() => {
        dragging.current = false
      }}
      className={`rounded-[18px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-5 select-none cursor-grab active:cursor-grabbing focus:outline-none focus:ring-2 focus:ring-[var(--bb-focus)] ${className}`}
    >
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="bb-label-caps">Curved Circular Gallery · Drag or Arrow Keys</div>
        <div className="flex gap-2">
          <button type="button" onClick={() => setOffset((p) => p - 1)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
            Prev
          </button>
          <button type="button" onClick={() => setOffset((p) => p + 1)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
            Next
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-center py-2">
        {[-1, 0, 1].map((slot) => {
          const idx = ((offset + slot) % items.length + items.length) % items.length
          const item = items[idx]
          const rot = reduced ? 0 : slot * -bend * 2.5
          const yShift = reduced ? 0 : Math.abs(slot) * bend * 4
          return (
            <div
              key={`${slot}-${item.id || idx}`}
              style={{
                transform: `translateY(${yShift}px) rotate(${rot}deg) scale(${slot === 0 ? 1 : 0.94})`,
              }}
              className={`rounded-[14px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-4 transition-all duration-300 ${
                slot === 0 ? 'ring-2 ring-[var(--bb-cobalt)]/50 shadow-[var(--bb-shadow-depth)]' : 'opacity-80'
              }`}
            >
              <div className="font-data text-[10px] uppercase tracking-widest text-[var(--bb-cobalt-text)]">{item.tag}</div>
              <div className="mt-1 font-editorial text-lg font-bold text-[var(--bb-ink)]">{item.title}</div>
              <p className="mt-1 text-xs text-[var(--bb-ink-muted)]">{item.subtitle}</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
