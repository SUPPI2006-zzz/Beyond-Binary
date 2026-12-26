import { useEffect, useRef } from 'react'
import { useTheme } from '../context/ThemeContext'
import { useMotionMode } from '../context/MotionContext'
import { useLowBandwidth } from '../context/LowBandwidthContext'

/**
 * Single persistent Arctic Intelligence animated background mounted once at the
 * AppShell level so flowing Indigo & Teal silk ribbons continue smoothly across
 * every route change without restarting or flashing.
 *
 * - Immersive: 4 flowing indigo/teal ribbons + drifting particles + subtle pointer parallax.
 * - Balanced (default): 3 gentle ribbons + sparse particles.
 * - Lite or Low-Bandwidth: static SVG ribbon composition (zero continuous Canvas loop).
 *
 * Strictly fixed, pointer-events: none, behind all UI content.
 */
export function GlobalAnimatedBackground() {
  const canvasRef = useRef(null)
  const { theme } = useTheme()
  const { mode } = useMotionMode()
  const { lowBandwidth } = useLowBandwidth()

  useEffect(() => {
    if (mode === 'lite' || lowBandwidth) return undefined
    const canvas = canvasRef.current
    if (!canvas) return undefined
    const ctx = canvas.getContext('2d')
    if (!ctx) return undefined

    const isImmersive = mode === 'immersive'
    const ribbonCount = isImmersive ? 4 : 3
    const particleCount = isImmersive ? 22 : 10

    let rafId = null
    let visible = true
    let t = 0
    const pointer = { x: 0.5, y: 0.4 }

    const particles = Array.from({ length: particleCount }, (_, i) => ({
      x: ((i * 67 + 13) % 100) / 100,
      y: ((i * 43 + 19) % 100) / 100,
      r: i % 4 === 0 ? 2.4 : 1.4,
      speed: 0.00012 + (i % 4) * 0.00004,
      phase: i * 1.4,
      isTeal: i % 2 === 0,
    }))

    const resize = () => {
      const w = window.innerWidth
      const h = window.innerHeight
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5)
      canvas.width = Math.max(1, Math.floor(w * dpr))
      canvas.height = Math.max(1, Math.floor(h * dpr))
      canvas.style.width = `${w}px`
      canvas.style.height = `${h}px`
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }

    const onPointerMove = (e) => {
      if (!isImmersive) return
      pointer.x = e.clientX / Math.max(1, window.innerWidth)
      pointer.y = e.clientY / Math.max(1, window.innerHeight)
    }

    const onVisibility = () => {
      visible = !document.hidden
      if (visible && !rafId) loop()
    }

    const drawRibbon = (w, h, idx, isDark) => {
      const dir = idx % 2 === 0 ? 1 : -1
      const speed = (0.0042 + idx * 0.0014) * dir
      const baseY = h * (0.26 + idx * 0.2)
      const amp = 38 + idx * 14
      const thickness = 54 + idx * 16

      const topPts = []
      const botPts = []
      const steps = 14
      for (let i = 0; i <= steps; i++) {
        const u = i / steps
        const x = u * (w + 80) - 40
        const wave =
          Math.sin(u * Math.PI * 2 + t * speed + idx * 1.3) * amp +
          Math.cos(u * Math.PI * 1.1 - t * speed * 0.6 + idx) * (amp * 0.4)
        const pull = isImmersive ? (pointer.x - 0.5) * 18 : 0
        topPts.push([x, baseY + wave - thickness * 0.5 + pull * 0.2])
        botPts.push([x, baseY + wave + thickness * 0.5 + pull * 0.2])
      }

      ctx.beginPath()
      ctx.moveTo(topPts[0][0], topPts[0][1])
      for (let i = 1; i < topPts.length; i++) {
        const xc = (topPts[i - 1][0] + topPts[i][0]) / 2
        const yc = (topPts[i - 1][1] + topPts[i][1]) / 2
        ctx.quadraticCurveTo(topPts[i - 1][0], topPts[i - 1][1], xc, yc)
      }
      ctx.lineTo(topPts[topPts.length - 1][0], topPts[topPts.length - 1][1])
      for (let i = botPts.length - 1; i >= 0; i--) {
        const prev = botPts[Math.min(i + 1, botPts.length - 1)]
        const xc = (prev[0] + botPts[i][0]) / 2
        const yc = (prev[1] + botPts[i][1]) / 2
        ctx.quadraticCurveTo(prev[0], prev[1], xc, yc)
      }
      ctx.closePath()

      const grad = ctx.createLinearGradient(0, baseY - amp, w, baseY + amp + thickness)
      if (isDark) {
        if (idx % 2 === 0) {
          grad.addColorStop(0, 'rgba(129, 140, 248, 0.04)')
          grad.addColorStop(0.5, 'rgba(129, 140, 248, 0.14)')
          grad.addColorStop(1, 'rgba(45, 212, 191, 0.05)')
        } else {
          grad.addColorStop(0, 'rgba(45, 212, 191, 0.03)')
          grad.addColorStop(0.5, 'rgba(45, 212, 191, 0.12)')
          grad.addColorStop(1, 'rgba(129, 140, 248, 0.04)')
        }
      } else {
        if (idx % 2 === 0) {
          grad.addColorStop(0, 'rgba(79, 70, 229, 0.03)')
          grad.addColorStop(0.5, 'rgba(79, 70, 229, 0.08)')
          grad.addColorStop(1, 'rgba(15, 118, 110, 0.03)')
        } else {
          grad.addColorStop(0, 'rgba(15, 118, 110, 0.025)')
          grad.addColorStop(0.5, 'rgba(15, 118, 110, 0.07)')
          grad.addColorStop(1, 'rgba(79, 70, 229, 0.03)')
        }
      }
      ctx.fillStyle = grad
      ctx.fill()

      // Soft edge highlight
      ctx.beginPath()
      ctx.moveTo(topPts[0][0], topPts[0][1])
      for (let i = 1; i < topPts.length; i++) {
        const xc = (topPts[i - 1][0] + topPts[i][0]) / 2
        const yc = (topPts[i - 1][1] + topPts[i][1]) / 2
        ctx.quadraticCurveTo(topPts[i - 1][0], topPts[i - 1][1], xc, yc)
      }
      ctx.lineWidth = 1
      ctx.strokeStyle = isDark
        ? (idx % 2 === 0 ? 'rgba(129, 140, 248, 0.34)' : 'rgba(45, 212, 191, 0.3)')
        : (idx % 2 === 0 ? 'rgba(79, 70, 229, 0.18)' : 'rgba(15, 118, 110, 0.16)')
      ctx.stroke()
    }

    const draw = () => {
      const w = window.innerWidth
      const h = window.innerHeight
      const isDark = theme === 'dark'
      ctx.clearRect(0, 0, w, h)

      // Subtle atmospheric glow
      const g1 = ctx.createRadialGradient(w * 0.2, h * 0.18, 10, w * 0.2, h * 0.18, w * 0.5)
      g1.addColorStop(0, isDark ? 'rgba(129, 140, 248, 0.14)' : 'rgba(79, 70, 229, 0.06)')
      g1.addColorStop(1, 'rgba(0,0,0,0)')
      ctx.fillStyle = g1
      ctx.fillRect(0, 0, w, h)

      const g2 = ctx.createRadialGradient(w * 0.82, h * 0.72, 10, w * 0.82, h * 0.72, w * 0.44)
      g2.addColorStop(0, isDark ? 'rgba(45, 212, 191, 0.10)' : 'rgba(15, 118, 110, 0.05)')
      g2.addColorStop(1, 'rgba(0,0,0,0)')
      ctx.fillStyle = g2
      ctx.fillRect(0, 0, w, h)

      for (let i = 0; i < ribbonCount; i++) {
        drawRibbon(w, h, i, isDark)
      }

      for (const p of particles) {
        const px = ((p.x + t * p.speed) % 1) * w
        const py = p.y * h + Math.sin(t * 0.012 + p.phase) * 12
        ctx.beginPath()
        ctx.arc(px, py, p.r, 0, Math.PI * 2)
        ctx.fillStyle = p.isTeal
          ? (isDark ? 'rgba(45, 212, 191, 0.45)' : 'rgba(15, 118, 110, 0.28)')
          : (isDark ? 'rgba(129, 140, 248, 0.45)' : 'rgba(79, 70, 229, 0.28)')
        ctx.fill()
      }
    }

    const loop = () => {
      if (!visible) {
        rafId = null
        return
      }
      t += 1
      draw()
      rafId = requestAnimationFrame(loop)
    }

    resize()
    window.addEventListener('resize', resize)
    window.addEventListener('pointermove', onPointerMove, { passive: true })
    document.addEventListener('visibilitychange', onVisibility)
    loop()

    return () => {
      if (rafId) cancelAnimationFrame(rafId)
      window.removeEventListener('resize', resize)
      window.removeEventListener('pointermove', onPointerMove)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [theme, mode, lowBandwidth])

  if (mode === 'lite' || lowBandwidth) {
    return (
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-0 overflow-hidden">
        <svg viewBox="0 0 1440 900" preserveAspectRatio="none" className="h-full w-full opacity-55">
          <path
            d="M0 320 Q 360 190 720 330 T 1440 280 L 1440 430 Q 1080 320 720 460 T 0 400 Z"
            fill={theme === 'dark' ? 'rgba(129, 140, 248, 0.08)' : 'rgba(79, 70, 229, 0.05)'}
          />
          <path
            d="M0 600 Q 420 490 860 620 T 1440 560"
            fill="none"
            stroke={theme === 'dark' ? 'rgba(45, 212, 191, 0.22)' : 'rgba(15, 118, 110, 0.14)'}
            strokeWidth="1.5"
          />
        </svg>
      </div>
    )
  }

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 h-full w-full"
    />
  )
}
