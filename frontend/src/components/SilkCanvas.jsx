import { useEffect, useRef } from 'react'
import { useTheme } from '../context/ThemeContext'
import { useMotionMode } from '../context/MotionContext'

/**
 * Layered flowing Bézier silk ribbon Canvas 2D environment.
 * - Immersive: 5 flowing ribbons, glowing edge highlights, moving light nodes,
 *   pointer spotlight & ripples, full atmospheric diffusion.
 * - Balanced (DEFAULT): 3 clearly visible flowing ribbons, thin lime/cyan edges,
 *   sparse drifting particles — immediately alive on first load.
 * - Lite: Does not run a continuous Canvas loop (renders static SVG fallback).
 *
 * Pauses automatically when tab is hidden or scrolled off-screen.
 */
export default function SilkCanvas() {
  const canvasRef = useRef(null)
  const { theme } = useTheme()
  const { mode } = useMotionMode()

  useEffect(() => {
    if (mode === 'lite') return
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const isImmersive = mode === 'immersive'
    const ribbonCount = isImmersive ? 5 : 4
    const particleCount = isImmersive ? 28 : 12

    let rafId = null
    let visible = true
    let inView = true
    let t = 0
    const pointer = { x: 0.5, y: 0.42, active: false }
    const ripples = []

    const particles = Array.from({ length: particleCount }, (_, i) => ({
      x: ((i * 73 + 11) % 100) / 100,
      y: ((i * 41 + 17) % 100) / 100,
      r: i % 5 === 0 ? 2.6 : 1.4,
      speed: 0.00014 + (i % 5) * 0.00004,
      phase: i * 1.3,
      accent: i % 4 === 0 ? 'lime' : i % 3 === 0 ? 'cyan' : i % 2 === 0 ? 'violet' : 'cobalt',
    }))

    const resize = () => {
      const parent = canvas.parentElement
      const w = parent ? parent.clientWidth : window.innerWidth
      const h = parent ? parent.clientHeight : window.innerHeight
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5)
      canvas.width = Math.max(1, Math.floor(w * dpr))
      canvas.height = Math.max(1, Math.floor(h * dpr))
      canvas.style.width = `${w}px`
      canvas.style.height = `${h}px`
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }

    const onPointerMove = (e) => {
      if (!isImmersive) return
      const rect = canvas.getBoundingClientRect()
      pointer.x = (e.clientX - rect.left) / Math.max(1, rect.width)
      pointer.y = (e.clientY - rect.top) / Math.max(1, rect.height)
      pointer.active = true
      if (ripples.length < 4 && Math.random() < 0.06) {
        ripples.push({ x: e.clientX - rect.left, y: e.clientY - rect.top, r: 8, alpha: 0.3 })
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

    const drawRibbon = (w, h, idx, isDark) => {
      const dir = idx % 2 === 0 ? 1 : -1
      const speed = (0.0055 + idx * 0.0018) * dir
      const baseY = h * (0.28 + idx * 0.145)
      const amp = 46 + idx * 14
      const thickness = 58 + idx * 18

      const topPts = []
      const botPts = []
      const steps = 16
      for (let i = 0; i <= steps; i++) {
        const u = i / steps
        const x = u * (w + 80) - 40
        const wave =
          Math.sin(u * Math.PI * 2.1 + t * speed + idx * 1.4) * amp +
          Math.cos(u * Math.PI * 1.2 - t * speed * 0.65 + idx) * (amp * 0.45)
        const pPull = pointer.active ? (0.5 - Math.abs(u - pointer.x)) * 18 : 0
        const yTop = baseY + wave - thickness * 0.5 + pPull * 0.35
        const yBot = baseY + wave + thickness * (0.45 + 0.25 * Math.sin(u * Math.PI + t * 0.006 + idx))
        topPts.push([x, yTop])
        botPts.push([x, yBot])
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
        if (idx === 1) {
          grad.addColorStop(0, 'rgba(0, 71, 255, 0.04)')
          grad.addColorStop(0.5, 'rgba(56, 217, 255, 0.16)')
          grad.addColorStop(1, 'rgba(120, 104, 246, 0.06)')
        } else if (idx === 2) {
          grad.addColorStop(0, 'rgba(120, 104, 246, 0.05)')
          grad.addColorStop(0.45, 'rgba(0, 71, 255, 0.22)')
          grad.addColorStop(0.85, 'rgba(204, 255, 0, 0.08)')
          grad.addColorStop(1, 'rgba(11, 11, 11, 0)')
        } else {
          grad.addColorStop(0, 'rgba(0, 71, 255, 0.06)')
          grad.addColorStop(0.5, 'rgba(0, 71, 255, 0.24)')
          grad.addColorStop(1, 'rgba(16, 21, 34, 0.04)')
        }
      } else {
        if (idx === 2) {
          grad.addColorStop(0, 'rgba(0, 71, 255, 0.05)')
          grad.addColorStop(0.5, 'rgba(204, 255, 0, 0.16)')
          grad.addColorStop(1, 'rgba(8, 145, 178, 0.06)')
        } else {
          grad.addColorStop(0, 'rgba(0, 71, 255, 0.04)')
          grad.addColorStop(0.5, 'rgba(0, 71, 255, 0.12)')
          grad.addColorStop(1, 'rgba(98, 82, 232, 0.04)')
        }
      }
      ctx.fillStyle = grad
      ctx.fill()

      // Illuminated silk edge along the top curve
      ctx.beginPath()
      ctx.moveTo(topPts[0][0], topPts[0][1])
      for (let i = 1; i < topPts.length; i++) {
        const xc = (topPts[i - 1][0] + topPts[i][0]) / 2
        const yc = (topPts[i - 1][1] + topPts[i][1]) / 2
        ctx.quadraticCurveTo(topPts[i - 1][0], topPts[i - 1][1], xc, yc)
      }
      ctx.lineWidth = idx === 2 ? 1.5 : 1.1
      ctx.strokeStyle =
        idx === 2
          ? (isDark ? 'rgba(204, 255, 0, 0.55)' : 'rgba(47, 99, 0, 0.35)')
          : idx === 1
            ? (isDark ? 'rgba(56, 217, 255, 0.45)' : 'rgba(8, 145, 178, 0.3)')
            : (isDark ? 'rgba(0, 71, 255, 0.55)' : 'rgba(0, 71, 255, 0.28)')
      ctx.stroke()

      // Moving point of light traveling along ribbon curve
      const pulseIdx = Math.floor(((t * 0.008 * Math.abs(dir) + idx * 0.27) % 1) * (topPts.length - 1))
      const lp = topPts[pulseIdx]
      if (lp) {
        ctx.beginPath()
        ctx.arc(lp[0], lp[1], 2.5, 0, Math.PI * 2)
        ctx.fillStyle = idx === 2 ? '#CCFF00' : '#38D9FF'
        ctx.fill()
      }
    }

    const draw = () => {
      const w = canvas.clientWidth || 1200
      const h = canvas.clientHeight || 720
      ctx.clearRect(0, 0, w, h)
      const isDark = theme === 'dark'

      // Atmospheric drifting radial lighting
      const gx1 = w * (0.22 + Math.sin(t * 0.002) * 0.06)
      const gy1 = h * (0.24 + Math.cos(t * 0.0018) * 0.05)
      const g1 = ctx.createRadialGradient(gx1, gy1, 20, gx1, gy1, w * 0.52)
      g1.addColorStop(0, isDark ? 'rgba(0, 71, 255, 0.26)' : 'rgba(0, 71, 255, 0.09)')
      g1.addColorStop(1, 'rgba(0, 71, 255, 0)')
      ctx.fillStyle = g1
      ctx.fillRect(0, 0, w, h)

      const gx2 = w * (0.78 + Math.cos(t * 0.0015) * 0.05)
      const gy2 = h * (0.34 + Math.sin(t * 0.0022) * 0.06)
      const g2 = ctx.createRadialGradient(gx2, gy2, 16, gx2, gy2, w * 0.44)
      g2.addColorStop(0, isDark ? 'rgba(120, 104, 246, 0.16)' : 'rgba(98, 82, 232, 0.07)')
      g2.addColorStop(1, 'rgba(120, 104, 246, 0)')
      ctx.fillStyle = g2
      ctx.fillRect(0, 0, w, h)

      if (isImmersive && pointer.active) {
        const pg = ctx.createRadialGradient(pointer.x * w, pointer.y * h, 0, pointer.x * w, pointer.y * h, 240)
        pg.addColorStop(0, isDark ? 'rgba(56, 217, 255, 0.11)' : 'rgba(0, 71, 255, 0.05)')
        pg.addColorStop(1, 'rgba(0, 0, 0, 0)')
        ctx.fillStyle = pg
        ctx.fillRect(0, 0, w, h)
      }

      // Layered flowing silk ribbons
      for (let i = 0; i < ribbonCount; i++) {
        drawRibbon(w, h, i, isDark)
      }

      // Sparse twinkling particles
      for (const p of particles) {
        const px = ((p.x + t * p.speed) % 1) * w
        const py = p.y * h + Math.sin(t * 0.013 + p.phase) * 14
        ctx.beginPath()
        ctx.arc(px, py, p.r, 0, Math.PI * 2)
        if (p.accent === 'lime') ctx.fillStyle = isDark ? 'rgba(204, 255, 0, 0.65)' : 'rgba(47, 99, 0, 0.45)'
        else if (p.accent === 'cyan') ctx.fillStyle = isDark ? 'rgba(56, 217, 255, 0.55)' : 'rgba(8, 145, 178, 0.35)'
        else if (p.accent === 'violet') ctx.fillStyle = isDark ? 'rgba(120, 104, 246, 0.55)' : 'rgba(98, 82, 232, 0.32)'
        else ctx.fillStyle = isDark ? 'rgba(0, 71, 255, 0.6)' : 'rgba(0, 71, 255, 0.38)'
        ctx.fill()
      }

      // Pointer ripples (Immersive only)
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
        ctx.strokeStyle = isDark ? `rgba(56, 217, 255, ${rp.alpha})` : `rgba(0, 71, 255, ${rp.alpha})`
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
  }, [theme, mode])

  if (mode === 'lite') {
    return (
      <svg
        aria-hidden="true"
        viewBox="0 0 1440 720"
        preserveAspectRatio="none"
        className="pointer-events-none absolute inset-0 h-full w-full opacity-55"
      >
        <path
          d="M0 360 Q 360 220 720 350 T 1440 310 L 1440 440 Q 1080 340 720 470 T 0 430 Z"
          fill={theme === 'dark' ? 'rgba(0, 71, 255, 0.14)' : 'rgba(0, 71, 255, 0.08)'}
        />
        <path
          d="M0 490 Q 420 370 860 510 T 1440 450"
          fill="none"
          stroke={theme === 'dark' ? 'rgba(204, 255, 0, 0.35)' : 'rgba(47, 99, 0, 0.25)'}
          strokeWidth="1.5"
        />
      </svg>
    )
  }

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full"
    />
  )
}
