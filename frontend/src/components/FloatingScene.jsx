import { useMotionMode } from '../context/MotionContext'
import { useTheme } from '../context/ThemeContext'

/**
 * Floating 3D geometric objects arranged asymmetrically around the centered hero.
 * - Immersive: full object set (metallic cobalt cube, acid-lime orbital ring,
 *   rotating wireframe cube, obsidian metallic sphere, polyhedron, interlocking rings).
 * - Balanced (DEFAULT): core floating geometry visibly drifting & rotating.
 * - Lite: static subtle ambient glow only (no continuous motion).
 */
export function FloatingScene() {
  const { mode } = useMotionMode()
  const { theme } = useTheme()
  const isDark = theme === 'dark'
  const isLite = mode === 'lite'
  const isImmersive = mode === 'immersive'

  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden select-none">
      {/* Subtle low-opacity perspective grid floor */}
      {!isLite && (
        <div className="bb-scene-grid absolute inset-x-0 bottom-0 h-64 opacity-45" />
      )}

      {/* 1. Metallic Electric Cobalt Cube — upper right flank (visible in Balanced & Immersive) */}
      <div
        className={`${isLite ? '' : 'bb-float-a'} absolute right-[8%] top-[16%] hidden md:block`}
        style={{ width: 64, height: 64, animationDuration: '9s' }}
      >
        <div
          className="h-full w-full rounded-[12px] border border-white/25"
          style={{
            background: isDark
              ? 'linear-gradient(135deg, #2DD4BF 0%, #818CF8 55%, #1E293B 100%)'
              : 'linear-gradient(135deg, #818CF8 0%, #4F46E5 55%, #0F766E 100%)',
            boxShadow: isDark
              ? '0 22px 42px rgba(129, 140, 248, 0.28), inset 0 1px 0 rgba(255,255,255,0.4)'
              : '0 16px 32px rgba(79, 70, 229, 0.22), inset 0 1px 0 rgba(255,255,255,0.6)',
          }}
        />
      </div>

      {/* 2. Acid-Lime Orbital Ring — lower right flank (visible in Balanced & Immersive) */}
      <div
        className={`${isLite ? '' : 'bb-ring-orbit'} absolute right-[6%] bottom-[16%] hidden md:block`}
        style={{ width: 120, height: 120, animationDuration: '20s' }}
      >
        <div
          className="h-full w-full rounded-full border-2"
          style={{ borderColor: isDark ? 'rgba(45, 212, 191, 0.5)' : 'rgba(15, 118, 110, 0.35)' }}
        />
      </div>

      {/* 3. Dark Metallic Sphere — left upper flank (visible in Balanced & Immersive) */}
      <div
        className={`${isLite ? '' : 'bb-float-b'} absolute left-[8%] top-[22%] hidden md:block`}
        style={{ width: 52, height: 52, animationDuration: '10s', animationDelay: '-2s' }}
      >
        <div
          className="h-full w-full rounded-full border border-[var(--bb-border-strong)]"
          style={{
            background: isDark
              ? 'radial-gradient(circle at 32% 28%, #3A4B6E 0%, #101522 55%, #05070C 100%)'
              : 'radial-gradient(circle at 32% 28%, #FFFFFF 0%, #CFD8E8 55%, #8A9AB8 100%)',
            boxShadow: '0 18px 34px rgba(0, 0, 0, 0.35)',
          }}
        />
      </div>

      {/* 4. Rotating Wireframe Polyhedron / Hexagon — lower left flank (visible in Balanced & Immersive) */}
      <svg
        width="68"
        height="68"
        viewBox="0 0 68 68"
        className={`${isLite ? '' : 'bb-float-c'} absolute left-[10%] bottom-[18%] hidden md:block opacity-85`}
        style={{ animationDuration: '18s', animationDelay: '-4s' }}
      >
        <polygon
          points="34,4 60,19 60,49 34,64 8,49 8,19"
          fill={isDark ? 'rgba(16, 21, 34, 0.65)' : 'rgba(255, 255, 255, 0.7)'}
          stroke="#0047FF"
          strokeWidth="1.6"
        />
        <polygon
          points="34,14 51,24 51,44 34,54 17,44 17,24"
          fill="none"
          stroke="#38D9FF"
          strokeWidth="1.1"
          strokeDasharray="4 3"
        />
        <circle cx="34" cy="34" r="4" fill="#CCFF00" />
      </svg>

      {/* Immersive-only extra geometric depth objects */}
      {isImmersive && (
        <>
          {/* Rotating Wireframe Cube — mid right */}
          <div
            className="bb-float-b absolute right-[18%] top-[44%] hidden lg:block"
            style={{ width: 42, height: 42, animationDuration: '14s', animationDelay: '-5s' }}
          >
            <div
              className="h-full w-full rounded-[6px] border border-[#38D9FF]/60"
              style={{ transform: 'rotate(24deg)' }}
            />
          </div>

          {/* Interlocking Ionic Violet Ring — upper left */}
          <div
            className="bb-ring-orbit absolute left-[15%] top-[12%] hidden lg:block"
            style={{ width: 96, height: 96, animationDuration: '24s', animationDirection: 'reverse' }}
          >
            <div
              className="h-full w-full rounded-full border"
              style={{ borderColor: isDark ? 'rgba(120, 104, 246, 0.5)' : 'rgba(98, 82, 232, 0.35)' }}
            />
          </div>

          {/* Small Acid-Lime Energy Orb — upper center-right */}
          <div
            className="bb-float-a absolute right-[24%] top-[14%] hidden lg:block"
            style={{ width: 14, height: 14, animationDuration: '7s', animationDelay: '-1s' }}
          >
            <div
              className="h-full w-full rounded-full bg-[#CCFF00]"
              style={{ boxShadow: '0 0 18px rgba(204, 255, 0, 0.55)' }}
            />
          </div>

          {/* Crystalline Diamond — mid left */}
          <div
            className="bb-float-a absolute left-[21%] bottom-[26%] hidden lg:block"
            style={{ width: 22, height: 22, animationDuration: '8s', animationDelay: '-3s' }}
          >
            <div
              className="h-full w-full rotate-45 rounded-[3px] border border-white/30"
              style={{ background: 'linear-gradient(135deg, #38D9FF, #7868F6)' }}
            />
          </div>
        </>
      )}
    </div>
  )
}
