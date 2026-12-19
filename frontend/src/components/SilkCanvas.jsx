import { useEffect, useRef } from 'react'
import { usePageVisibility } from '../hooks/useVisibility'

/**
 * Midnight Aurora ambient silk waves, indigo/violet/coral lighting,
 * orbital wireframe rings, sparse particles, and cursor-responsive ripples.
 * Rendered ONLY in Immersive Mode. Pauses when hidden or off-screen.
 */
export default function SilkCanvas() {
  const canvasRef = useRef(null)
  const visible = usePageVisibility()

  useEffect(() => {
    if (!visible) return undefined
    const canvas = canvasRef.current
    if (!canvas) return undefined
    const ctx = canvas.getContext('2d')
    if (!ctx) return undefined

    let rafId = 0
    let inViewport = true
    let t = 0
    const pointer = { x: 0.5, y: 0.5, active: false }
    const ripples = []

    const resize = () => {
      canvas.width = canvas.offsetWidth || window.innerWidth
      canvas.height = canvas.offsetHeight || 540
    }
    resize()
    window.addEventListener('resize', resize)

    const onPointerMove = (e) => {
      const rect = canvas.getBoundingClientRect()
      pointer.x = (e.clientX - rect.left) / Math.max(1, rect.width)
      pointer.y = (e.clientY - rect.top) / Math.max(1, rect.height)
      pointer.active = pointer.x >= 0 && pointer.x <= 1 && pointer.y >= 0 && pointer.y <= 1
    }
    const onPointerDown = (e) => {
      const rect = canvas.getBoundingClientRect()
      const x = e.clientX - rect.left
      const y = e.clientY - rect.top
      if (x >= 0 && x <= rect.width && y >= 0 && y <= rect.height) {
        ripples.push({ x, y, r: 8, alpha: 0.42 })
        if (ripples.length > 5) ripples.shift()
      }
    }
    window.addEventListener('pointermove', onPointerMove, { passive: true })
    window.addEventListener('pointerdown', onPointerDown, { passive: true })

    const particles = Array.from({ length: 20 }, (_, i) => ({
      px: (i * 0.053 + 0.07) % 1,
      py: (i * 0.14 + 0.1) % 1,
      r: 1.4 + (i % 3) * 1.1,
      speed: 0.00042 + (i % 4) * 0.00018,
    }))

    const observer =
      typeof IntersectionObserver !== 'undefined'
        ? new IntersectionObserver(([entry]) => {
            inViewport = entry.isIntersecting
          })
        : null
    observer?.observe(canvas)

    const draw = () => {
      if (inViewport) {
        const w = canvas.width
        const h = canvas.height
        const isDark = document.documentElement.dataset.theme === 'dark'
        ctx.clearRect(0, 0, w, h)

        // Layered Midnight Aurora ambient glow: violet, indigo, coral
        const gx = w * (pointer.active ? pointer.x : 0.64)
        const gy = h * (pointer.active ? pointer.y : 0.40)

        const violetGlow = ctx.createRadialGradient(gx, gy, 10, gx, gy, Math.max(w, h) * 0.44)
        violetGlow.addColorStop(0, isDark ? 'rgba(184, 164, 255, 0.22)' : 'rgba(105, 72, 219, 0.12)')
        violetGlow.addColorStop(0.5, isDark ? 'rgba(67, 56, 202, 0.14)' : 'rgba(67, 56, 202, 0.06)')
        violetGlow.addColorStop(1, 'rgba(0,0,0,0)')
        ctx.fillStyle = violetGlow
        ctx.fillRect(0, 0, w, h)

        const coralGlow = ctx.createRadialGradient(w * 0.24, h * 0.68, 12, w * 0.24, h * 0.68, Math.max(w, h) * 0.36)
        coralGlow.addColorStop(0, isDark ? 'rgba(255, 153, 122, 0.16)' : 'rgba(231, 135, 99, 0.14)')
        coralGlow.addColorStop(0.6, isDark ? 'rgba(255, 153, 122, 0.04)' : 'rgba(255, 209, 184, 0.10)')
        coralGlow.addColorStop(1, 'rgba(0,0,0,0)')
        ctx.fillStyle = coralGlow
        ctx.fillRect(0, 0, w, h)

        // Flowing silk ribbons (violet, indigo, coral, emerald accents)
        const ribbonPalette = isDark
          ? ['rgba(184, 164, 255, 0.26)', 'rgba(129, 140, 248, 0.22)', 'rgba(255, 153, 122, 0.20)', 'rgba(84, 230, 177, 0.16)']
          : ['rgba(105, 72, 219, 0.20)', 'rgba(67, 56, 202, 0.16)', 'rgba(231, 135, 99, 0.20)', 'rgba(22, 138, 98, 0.14)']

        for (let i = 0; i < 6; i++) {
          ctx.beginPath()
          ctx.lineWidth = i < 2 ? 1.6 : 1.0
          ctx.strokeStyle = ribbonPalette[i % ribbonPalette.length]
          const parallaxShift = (pointer.x - 0.5) * (10 + i * 5)
          for (let x = 0; x <= w; x += 22) {
            const y =
              h * 0.48 +
              Math.sin(x * 0.0038 + t + i * 0.95) * (34 + i * 13) +
              Math.cos(x * 0.0021 - t * 0.65 + i) * 18 +
              parallaxShift * 0.35
            if (x === 0) ctx.moveTo(x, y)
            else ctx.lineTo(x, y)
          }
          ctx.stroke()
        }

        // Orbital wireframe rings
        const ox = w * 0.78 + (pointer.x - 0.5) * -18
        const oy = h * 0.46 + (pointer.y - 0.5) * -12
        ctx.save()
        ctx.translate(ox, oy)
        for (let k = 0; k < 2; k++) {
          ctx.rotate(t * (k === 0 ? 0.18 : -0.14))
          ctx.beginPath()
          ctx.strokeStyle = k === 0 ? ribbonPalette[0] : ribbonPalette[2]
          ctx.lineWidth = 1.1
          ctx.ellipse(0, 0, 112 - k * 26, 44 + k * 14, 0.45 * k, 0, Math.PI * 2)
          ctx.stroke()
        }
        ctx.restore()

        // Sparse floating particles
        ctx.fillStyle = isDark ? 'rgba(184, 164, 255, 0.45)' : 'rgba(105, 72, 219, 0.28)'
        for (const p of particles) {
          p.py = (p.py - p.speed + 1) % 1
          const px = p.px * w + Math.sin(t + p.py * 6) * 8
          const py = p.py * h
          ctx.beginPath()
          ctx.arc(px, py, p.r, 0, Math.PI * 2)
          ctx.fill()
        }

        // Cursor-responsive fluid ripples
        for (let i = ripples.length - 1; i >= 0; i--) {
          const rp = ripples[i]
          rp.r += 2.6
          rp.alpha -= 0.008
          if (rp.alpha <= 0) {
            ripples.splice(i, 1)
            continue
          }
          ctx.beginPath()
          ctx.strokeStyle = isDark
            ? `rgba(255, 153, 122, ${rp.alpha.toFixed(3)})`
            : `rgba(105, 72, 219, ${rp.alpha.toFixed(3)})`
          ctx.lineWidth = 1.2
          ctx.arc(rp.x, rp.y, rp.r, 0, Math.PI * 2)
          ctx.stroke()
        }

        t += 0.009
      }
      rafId = window.requestAnimationFrame(draw)
    }
    rafId = window.requestAnimationFrame(draw)

    return () => {
      window.cancelAnimationFrame(rafId)
      observer?.disconnect()
      window.removeEventListener('resize', resize)
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerdown', onPointerDown)
    }
  }, [visible])

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full"
    />
  )
}
