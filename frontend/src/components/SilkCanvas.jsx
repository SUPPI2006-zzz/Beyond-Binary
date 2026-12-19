import { useEffect, useRef } from 'react'
import { useTheme } from '../context/ThemeContext'

/**
 * Flowing Electric Cobalt silk waves, silver orbital wireframe rings,
 * sparse Acid Lime particles, and cursor-responsive fluid ripples.
 * Rendered ONLY in Immersive Mode on the landing hero.
 * Strictly opaque theme base — no frosted/liquid glass UI styling.
 */
export default function SilkCanvas() {
  const canvasRef = useRef(null)
  const { theme } = useTheme()

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let rafId = null
    let visible = true
    let inView = true
    let t = 0
    const pointer = { x: 0.5, y: 0.45, active: false }
    const ripples = []

    const particles = Array.from({ length: 24 }, (_, i) => ({
      x: ((i * 73) % 100) / 100,
      y: ((i * 41) % 100) / 100,
      r: i % 5 === 0 ? 3.2 : 1.8,
      speed: 0.00018 + (i % 5) * 0.00005,
      phase: i * 1.1,
      accent: i % 4 === 0 ? 'lime' : i % 3 === 0 ? 'silver' : 'cobalt',
    }))

    const resize = () => {
      const parent = canvas.parentElement
      const w = parent ? parent.clientWidth : window.innerWidth
      const h = parent ? parent.clientHeight : 520
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5)
      canvas.width = Math.max(1, Math.floor(w * dpr))
      canvas.height = Math.max(1, Math.floor(h * dpr))
      canvas.style.width = `${w}px`
      canvas.style.height = `${h}px`
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }

    const onPointerMove = (e) => {
      const rect = canvas.getBoundingClientRect()
      pointer.x = (e.clientX - rect.left) / Math.max(1, rect.width)
      pointer.y = (e.clientY - rect.top) / Math.max(1, rect.height)
      pointer.active = true
      if (ripples.length < 4 && Math.random() < 0.07) {
        ripples.push({ x: e.clientX - rect.left, y: e.clientY - rect.top, r: 8, alpha: 0.34 })
      }
    }

    const onVisibility = () => {
      visible = !document.hidden
      if (visible && inView && !rafId) loop()
    }

    const io = new IntersectionObserver(
      ([entry]) => {
        inView = entry.isIntersecting
        if (visible && inView && !rafId) loop()
      },
      { threshold: 0.01 }
    )

    const draw = () => {
      const w = canvas.clientWidth || 800
      const h = canvas.clientHeight || 480
      ctx.clearRect(0, 0, w, h)

      const isDark = theme === 'dark'

      // 1. Ambient Cobalt & subtle Acid Lime illumination over solid Midnight Black / Light bg
      const g1 = ctx.createRadialGradient(w * 0.22, h * 0.24, 16, w * 0.22, h * 0.24, w * 0.52)
      g1.addColorStop(0, isDark ? 'rgba(0, 71, 255, 0.28)' : 'rgba(0, 71, 255, 0.11)')
      g1.addColorStop(1, 'rgba(0, 71, 255, 0)')
      ctx.fillStyle = g1
      ctx.fillRect(0, 0, w, h)

      const g2 = ctx.createRadialGradient(w * 0.78, h * 0.62, 10, w * 0.78, h * 0.62, w * 0.44)
      g2.addColorStop(0, isDark ? 'rgba(204, 255, 0, 0.09)' : 'rgba(204, 255, 0, 0.18)')
      g2.addColorStop(1, 'rgba(204, 255, 0, 0)')
      ctx.fillStyle = g2
      ctx.fillRect(0, 0, w, h)

      // 2. Flowing Electric Cobalt liquid silk waves
      for (let layer = 0; layer < 4; layer++) {
        ctx.beginPath()
        const baseY = h * (0.28 + layer * 0.17)
        const amp = 26 + layer * 10
        const freq = 0.0046 - layer * 0.0005
        const speed = t * (0.011 + layer * 0.003)

        ctx.moveTo(0, h)
        for (let x = 0; x <= w; x += 18) {
          const pxOffset = pointer.active ? (pointer.x - x / w) * 14 : 0
          const y =
            baseY +
            Math.sin(x * freq + speed + layer * 1.1) * amp +
            Math.cos(x * freq * 1.8 - speed * 0.6) * (amp * 0.4) +
            Math.sin((x + pxOffset) * 0.01) * 5
          ctx.lineTo(x, y)
        }
        ctx.lineTo(w, h)
        ctx.closePath()

        const grad = ctx.createLinearGradient(0, baseY - amp, w, h)
        if (layer === 2) {
          grad.addColorStop(0, isDark ? 'rgba(204, 255, 0, 0.06)' : 'rgba(204, 255, 0, 0.11)')
          grad.addColorStop(1, 'rgba(0, 71, 255, 0)')
        } else {
          grad.addColorStop(0, isDark ? `rgba(0, 71, 255, ${0.14 - layer * 0.025})` : `rgba(0, 71, 255, ${0.07 - layer * 0.012})`)
          grad.addColorStop(1, isDark ? 'rgba(11, 11, 11, 0)' : 'rgba(247, 248, 250, 0)')
        }
        ctx.fillStyle = grad
        ctx.fill()

        ctx.strokeStyle =
          layer === 1
            ? (isDark ? 'rgba(204, 255, 0, 0.24)' : 'rgba(61, 82, 0, 0.18)')
            : (isDark ? 'rgba(0, 71, 255, 0.42)' : 'rgba(0, 71, 255, 0.22)')
        ctx.lineWidth = 1.2
        ctx.stroke()
      }

      // 3. Silver orbital wireframe ring (right side behind hero showcase)
      const cx = w * 0.78 + (pointer.active ? (pointer.x - 0.5) * 16 : 0)
      const cy = h * 0.46 + (pointer.active ? (pointer.y - 0.5) * 12 : 0)
      ctx.save()
      ctx.translate(cx, cy)
      ctx.rotate(t * 0.0022)
      ctx.strokeStyle = isDark ? 'rgba(217, 217, 217, 0.18)' : 'rgba(11, 11, 11, 0.1)'
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.ellipse(0, 0, Math.min(w, h) * 0.34, Math.min(w, h) * 0.11, 0.32, 0, Math.PI * 2)
      ctx.stroke()
      ctx.strokeStyle = isDark ? 'rgba(0, 71, 255, 0.32)' : 'rgba(0, 71, 255, 0.18)'
      ctx.beginPath()
      ctx.ellipse(0, 0, Math.min(w, h) * 0.26, Math.min(w, h) * 0.085, -0.55, 0, Math.PI * 2)
      ctx.stroke()
      ctx.restore()

      // 4. Sparse Cobalt, Silver & Acid Lime floating particles
      for (const p of particles) {
        const px = ((p.x + t * p.speed) % 1) * w
        const py = p.y * h + Math.sin(t * 0.015 + p.phase) * 12
        ctx.beginPath()
        ctx.arc(px, py, p.r, 0, Math.PI * 2)
        if (p.accent === 'lime') {
          ctx.fillStyle = isDark ? 'rgba(204, 255, 0, 0.65)' : 'rgba(109, 145, 0, 0.55)'
        } else if (p.accent === 'silver') {
          ctx.fillStyle = isDark ? 'rgba(217, 217, 217, 0.45)' : 'rgba(82, 88, 102, 0.35)'
        } else {
          ctx.fillStyle = isDark ? 'rgba(0, 71, 255, 0.62)' : 'rgba(0, 71, 255, 0.42)'
        }
        ctx.fill()
      }

      // 5. Cursor-responsive fluid ripples
      for (let i = ripples.length - 1; i >= 0; i--) {
        const rp = ripples[i]
        rp.r += 2.2
        rp.alpha -= 0.008
        if (rp.alpha <= 0) {
          ripples.splice(i, 1)
          continue
        }
        ctx.beginPath()
        ctx.arc(rp.x, rp.y, rp.r, 0, Math.PI * 2)
        ctx.strokeStyle = isDark ? `rgba(204, 255, 0, ${rp.alpha * 0.8})` : `rgba(0, 71, 255, ${rp.alpha})`
        ctx.lineWidth = 1.1
        ctx.stroke()
      }
    }

    const loop = () => {
      if (!visible || !inView) {
        rafId = null
        return
      }
      t += 1
      draw()
      rafId = requestAnimationFrame(loop)
    }

    resize()
    io.observe(canvas)
    window.addEventListener('resize', resize)
    window.addEventListener('pointermove', onPointerMove, { passive: true })
    document.addEventListener('visibilitychange', onVisibility)
    loop()

    return () => {
      if (rafId) cancelAnimationFrame(rafId)
      io.disconnect()
      window.removeEventListener('resize', resize)
      window.removeEventListener('pointermove', onPointerMove)
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [theme])

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full"
    />
  )
}
