import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { MotionConfig } from 'motion/react'
import { MOTION_MATRIX, MOTION_MODES, detectDefaultMotionMode } from '../animations/config'

const STORAGE_KEY = 'bb_motion_mode'
const MotionContext = createContext(null)

function readPrefersReduced() {
  if (typeof window === 'undefined' || !window.matchMedia) return false
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function getInitialMode() {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY)
    if (MOTION_MODES.includes(saved)) return saved
  } catch {
    // ignore storage errors
  }
  return detectDefaultMotionMode()
}

export function MotionProvider({ children }) {
  const [userOverride, setUserOverride] = useState(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY)
      return MOTION_MODES.includes(saved) ? saved : null
    } catch {
      return null
    }
  })
  const [prefersReduced, setPrefersReduced] = useState(readPrefersReduced)

  useEffect(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    const onChange = (e) => setPrefersReduced(e.matches)
    if (mq.addEventListener) {
      mq.addEventListener('change', onChange)
      return () => mq.removeEventListener('change', onChange)
    }
    mq.addListener(onChange)
    return () => mq.removeListener(onChange)
  }, [])

  // OS prefers-reduced-motion forces Lite unless the user explicitly overrides
  const mode = userOverride || (prefersReduced ? 'lite' : getInitialMode())

  useEffect(() => {
    document.documentElement.dataset.motion = mode
  }, [mode])

  const setMode = useCallback((next) => {
    if (!MOTION_MODES.includes(next)) return
    setUserOverride(next)
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // ignore storage errors
    }
  }, [])

  const resetMode = useCallback(() => {
    setUserOverride(null)
    try {
      window.localStorage.removeItem(STORAGE_KEY)
    } catch {
      // ignore storage errors
    }
  }, [])

  const config = useMemo(() => MOTION_MATRIX[mode], [mode])

  return (
    <MotionContext.Provider value={{ mode, setMode, resetMode, prefersReduced, hasOverride: userOverride !== null, config }}>
      <MotionConfig reducedMotion={mode === 'lite' ? 'always' : 'user'}>
        {children}
      </MotionConfig>
    </MotionContext.Provider>
  )
}

export function useMotionMode() {
  const ctx = useContext(MotionContext)
  if (!ctx) {
    return {
      mode: 'standard',
      setMode: () => {},
      resetMode: () => {},
      prefersReduced: false,
      hasOverride: false,
      config: MOTION_MATRIX.standard,
    }
  }
  return ctx
}
