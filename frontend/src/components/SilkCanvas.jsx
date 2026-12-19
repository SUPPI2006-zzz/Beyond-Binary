import { useEffect, useRef } from 'react'
import { usePageVisibility } from '../hooks/useVisibility'

/**
 * Optional lightweight ribbon/silk canvas background rendered ONLY in Immersive Mode.
 * Pauses automatically when the tab is hidden and cleans up rAF on unmount.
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
    let t = 0

    const resize = () => {
      canvas.width = canvas.offsetWidth || window.innerWidth
      canvas.height = canvas.offsetHeight || 420
    }
    resize()
    window.addEventListener('resize', resize)

    const draw = () => {
      const w = canvas.width
      const h = canvas.height
      ctx.clearRect(0, 0, w, h)
      ctx.lineWidth = 1.2

      for (let i = 0; i < 4; i++) {
        ctx.beginPath()
        ctx.strokeStyle = i % 2 === 0 ? 'rgba(114, 87, 245, 0.14)' : 'rgba(34, 197, 139, 0.14)'
        for (let x = 0; x <= w; x += 24) {
          const y = h * 0.5 + Math.sin(x * 0.004 + t + i * 1.1) * (36 + i * 14) + Math.cos(x * 0.002 - t * 0.7) * 20
          if (x === 0) ctx.moveTo(x, y)
          else ctx.lineTo(x, y)
        }
        ctx.stroke()
      }

      t += 0.008
      rafId = window.requestAnimationFrame(draw)
    }
    rafId = window.requestAnimationFrame(draw)

    return () => {
      window.cancelAnimationFrame(rafId)
      window.removeEventListener('resize', resize)
    }
  }, [visible])

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full opacity-80"
    />
  )
}
