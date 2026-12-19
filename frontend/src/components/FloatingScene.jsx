import { useMotionMode } from '../context/MotionContext'

/**
 * Floating metallic 3D objects, rotating violet/cobalt rings, and restrained
 * acid-lime energy pulses for Electric Midnight Immersive Mode.
 * Strictly pointer-events: none and placed beneath functional UI.
 */
export function FloatingScene() {
  const { mode } = useMotionMode()
  if (mode === 'lite') return null

  const isImmersive = mode === 'immersive'

  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden select-none">
      {/* Cobalt & Ionic Violet atmospheric radial diffusion */}
      <div
        className={`absolute -top-24 -left-24 h-96 w-96 rounded-full ${isImmersive ? 'bb-scene-aurora' : 'opacity-45'}`}
        style={{ background: 'radial-gradient(circle, rgba(0, 71, 255, 0.30) 0%, rgba(0, 71, 255, 0) 70%)' }}
      />
      <div
        className={`absolute -bottom-24 right-4 h-80 w-80 rounded-full ${isImmersive ? 'bb-scene-aurora' : 'opacity-35'}`}
        style={{ background: 'radial-gradient(circle, rgba(120, 104, 246, 0.22) 0%, rgba(120, 104, 246, 0) 70%)', animationDelay: '-5s' }}
      />

      {isImmersive && <div className="bb-scene-grid absolute inset-x-0 bottom-0 h-56 opacity-60" />}

      {isImmersive && (
        <>
          {/* Glossy Electric Cobalt Cube */}
          <div className="bb-float-a absolute right-[6%] top-[10%] hidden md:block" style={{ width: 52, height: 52, animationDuration: '13s' }}>
            <div
              className="h-full w-full rounded-[10px] border border-white/25"
              style={{
                background: 'linear-gradient(135deg, #38D9FF 0%, #0047FF 52%, #101522 100%)',
                boxShadow: '0 18px 34px rgba(0, 71, 255, 0.36), inset 0 1px 0 rgba(255,255,255,0.45)',
              }}
            />
          </div>

          {/* Obsidian Metallic Prism */}
          <div className="bb-float-b absolute left-[3%] bottom-[14%] hidden lg:block" style={{ width: 46, height: 46, animationDuration: '16s', animationDelay: '-3s' }}>
            <div
              className="h-full w-full rotate-45 rounded-[8px] border border-[var(--bb-border-strong)]"
              style={{
                background: 'linear-gradient(145deg, #242E42 0%, #101522 55%, #0B0B0B 100%)',
                boxShadow: '0 14px 28px rgba(0,0,0,0.55), inset 0 1px 0 rgba(232,237,245,0.28)',
              }}
            />
          </div>

          {/* Ionic Violet Orbital Ring */}
          <div className="bb-ring-orbit absolute right-[2%] top-[36%] hidden xl:block" style={{ width: 152, height: 152 }}>
            <div className="h-full w-full rounded-full border-2" style={{ borderColor: 'rgba(120, 104, 246, 0.48)' }} />
          </div>

          {/* Acid Lime Energy Pulse Sphere */}
          <div className="bb-float-c absolute right-[14%] bottom-[12%] hidden md:block" style={{ width: 22, height: 22, animationDuration: '11s', animationDelay: '-2s' }}>
            <div
              className="h-full w-full rounded-full"
              style={{
                background: 'radial-gradient(circle at 30% 30%, #E6FF70 0%, #CCFF00 52%, #5C7800 100%)',
                boxShadow: '0 0 20px rgba(204, 255, 0, 0.4)',
              }}
            />
          </div>

          {/* Hexagonal Titanium & Plasma Cyan Node */}
          <svg
            width="42"
            height="42"
            viewBox="0 0 42 42"
            className="bb-float-b absolute left-[46%] top-[6%] hidden md:block opacity-80"
            style={{ animationDuration: '17s', animationDelay: '-6s' }}
          >
            <polygon points="21,2 38,11.5 38,30.5 21,40 4,30.5 4,11.5" fill="#101522" stroke="#0047FF" strokeWidth="2" />
            <polygon points="21,10 31,15.5 31,26.5 21,32 11,26.5 11,15.5" fill="none" stroke="#38D9FF" strokeWidth="1.2" />
          </svg>

          {/* Twinkling particles */}
          {[
            { top: '14%', left: '18%', delay: '0s', color: '#38D9FF' },
            { top: '28%', left: '42%', delay: '1.4s', color: '#CCFF00' },
            { top: '18%', right: '26%', delay: '2.1s', color: '#7868F6' },
            { bottom: '24%', left: '28%', delay: '0.8s', color: '#E8EDF5' },
            { bottom: '30%', right: '32%', delay: '2.9s', color: '#CCFF00' },
          ].map((s, idx) => (
            <span
              key={idx}
              className="bb-twinkle absolute h-1.5 w-1.5 rounded-full"
              style={{
                top: s.top, left: s.left, right: s.right, bottom: s.bottom,
                backgroundColor: s.color, animationDelay: s.delay,
              }}
            />
          ))}
        </>
      )}
    </div>
  )
}
