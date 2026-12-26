import { createContext, useCallback, useContext, useEffect, useState } from 'react'

const LowBandwidthContext = createContext(null)
const QUEUE_KEY = 'bb_offline_queue_v2'

export function LowBandwidthProvider({ children }) {
  const [lowBandwidth, setLowBandwidth] = useState(() => {
    try {
      return localStorage.getItem('bb_low_bandwidth') === 'true'
    } catch {
      return false
    }
  })
  const [isOnline, setIsOnline] = useState(() => (typeof navigator !== 'undefined' ? navigator.onLine : true))
  const [offlineQueue, setOfflineQueue] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(QUEUE_KEY) || '[]')
    } catch {
      return []
    }
  })
  const [dyslexiaMode, setDyslexiaMode] = useState(() => {
    try {
      return localStorage.getItem('bb_dyslexia_mode') === 'true'
    } catch {
      return false
    }
  })
  const [highContrast, setHighContrast] = useState(() => {
    try {
      return localStorage.getItem('bb_high_contrast') === 'true'
    } catch {
      return false
    }
  })

  useEffect(() => {
    document.documentElement.dataset.lowBandwidth = lowBandwidth ? 'true' : 'false'
    try {
      localStorage.setItem('bb_low_bandwidth', String(lowBandwidth))
    } catch { /* ignore */ }
  }, [lowBandwidth])

  useEffect(() => {
    document.documentElement.dataset.dyslexia = dyslexiaMode ? 'true' : 'false'
    try {
      localStorage.setItem('bb_dyslexia_mode', String(dyslexiaMode))
    } catch { /* ignore */ }
  }, [dyslexiaMode])

  useEffect(() => {
    document.documentElement.dataset.contrast = highContrast ? 'high' : 'normal'
    try {
      localStorage.setItem('bb_high_contrast', String(highContrast))
    } catch { /* ignore */ }
  }, [highContrast])

  useEffect(() => {
    const onOnline = () => setIsOnline(true)
    const onOffline = () => setIsOnline(false)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
    }
  }, [])

  const enqueueOfflineAction = useCallback((action) => {
    setOfflineQueue((prev) => {
      const next = [...prev, { ...action, queuedAt: new Date().toISOString(), id: `OQ-${Date.now()}` }]
      try {
        localStorage.setItem(QUEUE_KEY, JSON.stringify(next))
      } catch { /* ignore */ }
      return next
    })
  }, [])

  const clearOfflineQueue = useCallback(() => {
    setOfflineQueue([])
    try {
      localStorage.removeItem(QUEUE_KEY)
    } catch { /* ignore */ }
  }, [])

  return (
    <LowBandwidthContext.Provider
      value={{
        lowBandwidth,
        setLowBandwidth,
        toggleLowBandwidth: () => setLowBandwidth((v) => !v),
        isOnline,
        offlineQueue,
        enqueueOfflineAction,
        clearOfflineQueue,
        dyslexiaMode,
        setDyslexiaMode,
        highContrast,
        setHighContrast,
      }}
    >
      {children}
    </LowBandwidthContext.Provider>
  )
}

export function useLowBandwidth() {
  const ctx = useContext(LowBandwidthContext)
  return ctx || {
    lowBandwidth: false,
    setLowBandwidth: () => {},
    toggleLowBandwidth: () => {},
    isOnline: true,
    offlineQueue: [],
    enqueueOfflineAction: () => {},
    clearOfflineQueue: () => {},
    dyslexiaMode: false,
    setDyslexiaMode: () => {},
    highContrast: false,
    setHighContrast: () => {},
  }
}
