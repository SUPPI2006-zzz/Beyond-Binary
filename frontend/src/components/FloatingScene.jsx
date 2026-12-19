import { useMotionMode } from '../context/MotionContext'

/**
 * Original opaque floating 3D decorative scene for the Beyond Binary hero.
 * Uses Midnight Black metallic cubes, Electric Cobalt glossy prisms,
 * Silver orbital rings, selective Acid Lime spheres & geometric fragments.
 *
 * Strictly pointer-events: none and placed beneath functional UI.
 * NO frosted glass or Liquid Glass objects.
 */
export function FloatingScene() {
  const { mode } = useMotionMode()

  if (mode === 'lite') return null

  const isImmersive = mode === 'immersive'

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden select-none"
    >
      {/* Ambient Aurora Breathing Glow — Cobalt & restrained Acid Lime */}
      <div
        className={`absolute -top-24 -left-24 h-96 w-96 rounded-full ${isImmersive ? 'bb-scene-aurora' : 'opacity-45'}`}
        style={{
          background: 'radial-gradient(circle, rgba(0, 71, 255, 0.28) 0%, rgba(0, 71, 255, 0) 70%)',
        }}
      />
      <div
        className={`absolute -bottom-28 right-8 h-80 w-80 rounded-full ${isImmersive ? 'bb-scene-aurora' : 'opacity-35'}`}
        style={{
          background: 'radial-gradient(circle, rgba(204, 255, 0, 0.14) 0%, rgba(204, 255, 0, 0) 70%)',
          animationDelay: '-5s',
        }}
      />

      {/* Perspective Grid Floor (Immersive only) */}
      {isImmersive && (
        <div className="bb-scene-grid absolute inset-x-0 bottom-0 h-56 opacity-60" />
      )}

      {/* Opaque 3D Floating Objects (Immersive only) */}
      {isImmersive && (
        <>
          {/* 1. Glossy Electric Cobalt Cube — top right */}
          <div
            className="bb-float-a absolute right-[6%] top-[10%] hidden md:block"
            style={{ width: 54, height: 54, animationDuration: '13s' }}
          >
            <div
              className="h-full w-full rounded-[6px] border border-white/25"
              style={{
                background: 'linear-gradient(135deg, #2E6BFF 0%, #0047FF 52%, #002380 100%)',
                boxShadow: '0 18px 34px rgba(0, 71, 255, 0.35), inset 0 1px 0 rgba(255,255,255,0.45)',
              }}
            />
          </div>

          {/* 2. Midnight Black Metallic Prism — mid left */}
          <div
            className="bb-float-b absolute left-[3%] bottom-[14%] hidden lg:block"
            style={{ width: 46, height: 46, animationDuration: '16s', animationDelay: '-3s' }}
          >
            <div
              className="h-full w-full rotate-45 rounded-[4px] border border-[var(--bb-border-strong)]"
              style={{
                background: 'linear-gradient(145deg, #2B2B2B 0%, #141414 55%, #050505 100%)',
                boxShadow: '0 14px 28px rgba(0,0,0,0.5), inset 0 1px 0 rgba(217,217,217,0.35)',
              }}
            />
          </div>

          {/* 3. Silver Orbital Ring — wrapping upper right */}
          <div
            className="bb-ring-orbit absolute right-[2%] top-[36%] hidden xl:block"
            style={{ width: 150, height: 150 }}
          >
            <div
              className="h-full w-full rounded-full border-2"
              style={{ borderColor: 'rgba(217, 217, 217, 0.42)' }}
            />
          </div>

          {/* 4. Selective Acid Lime Sphere — crisp focal accent */}
          <div
            className="bb-float-c absolute right-[14%] bottom-[12%] hidden md:block"
            style={{ width: 22, height: 22, animationDuration: '11s', animationDelay: '-2s' }}
          >
            <div
              className="h-full w-full rounded-full"
              style={{
                background: 'radial-gradient(circle at 30% 30%, #E6FF70 0%, #CCFF00 52%, #729100 100%)',
                boxShadow: '0 0 18px rgba(204, 255, 0, 0.35)',
              }}
            />
          </div>

          {/* 5. Hexagonal Metallic Badge — top center-right */}
          <svg
            width="42"
            height="42"
            viewBox="0 0 42 42"
            className="bb-float-b absolute left-[46%] top-[6%] hidden md:block opacity-75"
            style={{ animationDuration: '17s', animationDelay: '-6s' }}
          >
            <polygon
              points="21,2 38,11.5 38,30.5 21,40 4,30.5 4,11.5"
              fill="#1A1A1A"
              stroke="#0047FF"
              strokeWidth="2"
            />
            <polygon
              points="21,10 31,15.5 31,26.5 21,32 11,26.5 11,15.5"
              fill="none"
              stroke="#CCFF00"
              strokeWidth="1.2"
            />
          </svg>

          {/* 6. Sparse Twinkling Stars */}
          {[
            { top: '14%', left: '18%', delay: '0s', color: '#D9D9D9' },
            { top: '28%', left: '42%', delay: '1.4s', color: '#CCFF00' },
            { top: '18%', right: '26%', delay: '2.1s', color: '#0047FF' },
            { bottom: '24%', left: '28%', delay: '0.8s', color: '#D9D9D9' },
            { bottom: '30%', right: '32%', delay: '2.9s', color: '#CCFF00' },
          ].map((s, idx) => (
            <span
              key={idx}
              className="bb-twinkle absolute h-1.5 w-1.5 rounded-full"
              style={{
                top: s.top,
                left: s.left,
                right: s.right,
                bottom: s.bottom,
                backgroundColor: s.color,
                animationDelay: s.delay,
              }}
            />
          ))}
        </>
      )}
    </div>
  )
}
