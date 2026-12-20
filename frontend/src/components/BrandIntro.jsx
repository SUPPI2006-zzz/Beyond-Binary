import { useRef, useState } from 'react'
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'
import { useMotionMode } from '../context/MotionContext'

gsap.registerPlugin(useGSAP)

/**
 * Short (~1.25s) skippable GSAP Timeline logo assembly sequence.
 * Plays once per browser session in Immersive/Balanced modes.
 * Skipped automatically in Lite mode or prefers-reduced-motion.
 */
export function BrandIntro() {
  const { mode } = useMotionMode()
  const overlayRef = useRef(null)
  const [visible, setVisible] = useState(() => {
    if (typeof window === 'undefined') return false
    if (mode === 'lite') return false
    const reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduced) return false
    try {
      return sessionStorage.getItem('bb_intro_seen') !== '1'
    } catch {
      return false
    }
  })

  const finish = () => {
    try {
      sessionStorage.setItem('bb_intro_seen', '1')
    } catch {
      // ignore storage quota errors
    }
    setVisible(false)
  }

  useGSAP(
    () => {
      if (!visible || !overlayRef.current) return
      const tl = gsap.timeline({ onComplete: finish })

      tl.from('.bb-intro-left', { x: -46, opacity: 0, duration: 0.42, ease: 'power3.out' }, 0)
        .from('.bb-intro-right', { x: 46, opacity: 0, duration: 0.42, ease: 'power3.out' }, 0)
        .from('.bb-intro-ring', { scale: 0.6, rotation: -90, opacity: 0, duration: 0.55, ease: 'power2.out' }, 0.08)
        .from('.bb-intro-word', { y: 14, opacity: 0, letterSpacing: '0.24em', duration: 0.42, ease: 'power2.out' }, 0.28)
        .to(overlayRef.current, { opacity: 0, duration: 0.34, ease: 'power2.inOut' }, 0.92)
    },
    { scope: overlayRef, dependencies: [visible] }
  )

  if (!visible) return null

  return (
    <div
      ref={overlayRef}
      aria-label="Beyond Binary brand introduction"
      className="fixed inset-0 z-[100] flex flex-col items-center justify-center bg-[#0F172A] text-[#F8FAFC]"
    >
      <div className="relative flex items-center justify-center">
        {/* Orbital energy ring */}
        <svg
          width="116"
          height="116"
          viewBox="0 0 116 116"
          className="bb-intro-ring"
          aria-hidden="true"
        >
          <circle cx="58" cy="58" r="50" fill="none" stroke="#818CF8" strokeWidth="1.5" strokeDasharray="10 8" />
          <circle cx="58" cy="58" r="42" fill="none" stroke="#2DD4BF" strokeWidth="1" strokeOpacity="0.65" />
          {/* Two halves of SplitMark logo converging */}
          <path className="bb-intro-left" d="M58 34 A 24 24 0 0 0 58 82 Z" fill="#818CF8" />
          <path className="bb-intro-right" d="M58 34 A 24 24 0 0 1 58 82 Z" fill="#2DD4BF" />
          <line x1="58" y1="30" x2="58" y2="86" stroke="#0F172A" strokeWidth="2.5" />
        </svg>
      </div>

      <div className="bb-intro-word mt-4 font-mono text-sm font-semibold uppercase tracking-[0.16em] text-[#F8FAFC]">
        Beyond <span className="text-[#2DD4BF]">Binary</span>
      </div>

      <button
        type="button"
        onClick={finish}
        className="absolute bottom-8 rounded-[8px] border border-[#242E42] bg-[#101522] px-4 py-1.5 font-mono text-[11px] text-[#96A2B8] hover:text-white cursor-pointer"
      >
        Skip Intro
      </button>
    </div>
  )
}
