import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import {
  estimateBytes,
  idbGet,
  isSensitiveOfflineAction,
  loadOfflinePacksSync,
  loadQueueSync,
  saveOfflinePacksSync,
  saveQueueSync,
} from '../utils/offlineStore'

const LowBandwidthContext = createContext(null)
const QUEUE_KEY = 'bb_offline_queue_v2'

function detectInitialMode() {
  try {
    const savedMode = localStorage.getItem('bb_experience_mode')
    if (savedMode === 'full' || savedMode === 'balanced' || savedMode === 'lite') return savedMode
    if (localStorage.getItem('bb_low_bandwidth') === 'true') return 'lite'
    const conn = typeof navigator !== 'undefined' ? (navigator.connection || navigator.mozConnection || navigator.webkitConnection) : null
    if (conn?.saveData || conn?.effectiveType === '2g' || conn?.effectiveType === 'slow-2g') return 'lite'
    if (conn?.effectiveType === '3g') return 'balanced'
  } catch { /* ignore */ }
  return 'full'
}

export function LowBandwidthProvider({ children, activeAccountId = 'L050' }) {
  const [experienceMode, setExperienceMode] = useState(detectInitialMode)
  const lowBandwidth = experienceMode === 'lite'
  const setLowBandwidth = useCallback((valOrFn) => {
    setExperienceMode((prev) => {
      const nextBool = typeof valOrFn === 'function' ? valOrFn(prev === 'lite') : Boolean(valOrFn)
      return nextBool ? 'lite' : 'full'
    })
  }, [])

  const [isOnline, setIsOnline] = useState(() => (typeof navigator !== 'undefined' ? navigator.onLine : true))
  const [offlineQueue, setOfflineQueue] = useState(loadQueueSync)
  const [offlinePacks, setOfflinePacks] = useState(() => loadOfflinePacksSync(activeAccountId))
  const [lastSyncAt, setLastSyncAt] = useState(() => {
    try { return localStorage.getItem('bb_last_sync_at') || null } catch { return null }
  })
  const [syncingQueue, setSyncingQueue] = useState(false)
  const [swUpdateAvailable, setSwUpdateAvailable] = useState(false)
  const [installPromptEvent, setInstallPromptEvent] = useState(null)

  const [dyslexiaMode, setDyslexiaMode] = useState(() => {
    try { return localStorage.getItem('bb_dyslexia_mode') === 'true' } catch { return false }
  })
  const [highContrast, setHighContrast] = useState(() => {
    try { return localStorage.getItem('bb_high_contrast') === 'true' } catch { return false }
  })

  const queueRef = useRef(offlineQueue)
  queueRef.current = offlineQueue

  useEffect(() => {
    void idbGet(QUEUE_KEY, null).then((persisted) => {
      if (Array.isArray(persisted) && persisted.length > 0 && queueRef.current.length === 0) {
        setOfflineQueue(persisted)
      }
    })
  }, [])

  useEffect(() => {
    setOfflinePacks(loadOfflinePacksSync(activeAccountId))
  }, [activeAccountId])

  useEffect(() => {
    document.documentElement.dataset.experienceMode = experienceMode
    document.documentElement.dataset.lowBandwidth = lowBandwidth ? 'true' : 'false'
    try {
      localStorage.setItem('bb_experience_mode', experienceMode)
      localStorage.setItem('bb_low_bandwidth', String(lowBandwidth))
    } catch { /* ignore */ }
  }, [experienceMode, lowBandwidth])

  useEffect(() => {
    document.documentElement.dataset.dyslexia = dyslexiaMode ? 'true' : 'false'
    try { localStorage.setItem('bb_dyslexia_mode', String(dyslexiaMode)) } catch { /* ignore */ }
  }, [dyslexiaMode])

  useEffect(() => {
    document.documentElement.dataset.contrast = highContrast ? 'high' : 'normal'
    try { localStorage.setItem('bb_high_contrast', String(highContrast)) } catch { /* ignore */ }
  }, [highContrast])

  useEffect(() => {
    const onBeforeInstall = (e) => {
      e.preventDefault()
      setInstallPromptEvent(e)
    }
    window.addEventListener('beforeinstallprompt', onBeforeInstall)
    return () => window.removeEventListener('beforeinstallprompt', onBeforeInstall)
  }, [])

  useEffect(() => {
    if (typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return
    navigator.serviceWorker.getRegistration?.().then((reg) => {
      if (!reg) return
      if (reg.waiting) setSwUpdateAvailable(true)
      reg.addEventListener('updatefound', () => {
        const nw = reg.installing
        nw?.addEventListener('statechange', () => {
          if (nw.state === 'installed' && navigator.serviceWorker.controller) {
            setSwUpdateAvailable(true)
          }
        })
      })
    }).catch(() => {})
  }, [])

  const applySwUpdate = useCallback(() => {
    navigator.serviceWorker?.getRegistration?.().then((reg) => {
      reg?.waiting?.postMessage({ type: 'SKIP_WAITING' })
      setSwUpdateAvailable(false)
    }).catch(() => {})
  }, [])

  const promptInstallPwa = useCallback(async () => {
    if (!installPromptEvent) return { outcome: 'unavailable' }
    installPromptEvent.prompt()
    const choice = await installPromptEvent.userChoice
    setInstallPromptEvent(null)
    return choice
  }, [installPromptEvent])

  const enqueueOfflineAction = useCallback((action) => {
    const endpoint = String(action?.endpoint || '')
    if (isSensitiveOfflineAction(endpoint)) {
      return { queued: false, blocked: true, reason: 'Sensitive actions (hiring, consent, revocation, deletion) require live confirmation and cannot be queued offline.' }
    }
    const accountId = action?.accountId || activeAccountId
    const idempotencyKey = action?.idempotencyKey || `IDEMP-${accountId}-${endpoint}-${Date.now()}`
    let duplicate = false
    setOfflineQueue((prev) => {
      if (prev.some((item) => item.idempotencyKey === idempotencyKey && item.accountId === accountId)) {
        duplicate = true
        return prev
      }
      const next = [
        ...prev,
        {
          ...action,
          accountId,
          idempotencyKey,
          status: 'pending',
          attempts: 0,
          nextRetryAt: 0,
          lastError: null,
          queuedAt: new Date().toISOString(),
          id: `OQ-${Date.now()}-${Math.random().toString(16).slice(2, 6)}`,
        },
      ]
      saveQueueSync(next)
      return next
    })
    return { queued: !duplicate, duplicate, idempotencyKey }
  }, [activeAccountId])

  const replayOfflineQueue = useCallback(async (executor, { force = false } = {}) => {
    const items = queueRef.current
    if (!items.length || syncingQueue) return { replayed: 0, failed: 0, conflicts: 0 }
    const runFn = executor || (async (item) => {
      const resp = await fetch(`/api${item.endpoint}`, {
        method: item.method || 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Idempotency-Key': item.idempotencyKey || item.id,
        },
        body: item.body ? JSON.stringify(item.body) : undefined,
      })
      if (!resp.ok) {
        const err = new Error(`HTTP ${resp.status}`)
        err.status = resp.status
        throw err
      }
      return resp.json().catch(() => ({}))
    })

    setSyncingQueue(true)
    const now = Date.now()
    let replayed = 0
    let failed = 0
    let conflicts = 0
    const remaining = []

    for (const item of items) {
      if (item.accountId && item.accountId !== activeAccountId) {
        remaining.push(item)
        continue
      }
      if (isSensitiveOfflineAction(item.endpoint)) {
        remaining.push({ ...item, status: 'blocked', lastError: 'Sensitive operation blocked from auto-replay.' })
        continue
      }
      if (!force && item.nextRetryAt && now < item.nextRetryAt) {
        remaining.push(item)
        continue
      }
      try {
        await runFn(item)
        replayed += 1
      } catch (err) {
        const status = err?.status
        const attempts = (item.attempts || 0) + 1
        if (status === 409 || status === 403) {
          conflicts += 1
          remaining.push({
            ...item,
            status: 'conflict',
            attempts,
            lastError: err.message || 'Server permission or state conflict detected.',
          })
        } else {
          failed += 1
          const backoffMs = Math.min(30000, 1000 * (2 ** Math.min(attempts, 5)))
          remaining.push({
            ...item,
            status: 'failed',
            attempts,
            nextRetryAt: now + backoffMs,
            lastError: err?.message || 'Network replay failed.',
          })
        }
      }
    }

    setOfflineQueue(remaining)
    saveQueueSync(remaining)
    const ts = new Date().toISOString()
    setLastSyncAt(ts)
    try { localStorage.setItem('bb_last_sync_at', ts) } catch { /* ignore */ }
    setSyncingQueue(false)
    return { replayed, failed, conflicts }
  }, [activeAccountId, syncingQueue])

  useEffect(() => {
    const onOnline = () => {
      setIsOnline(true)
      void replayOfflineQueue()
    }
    const onOffline = () => setIsOnline(false)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
    }
  }, [replayOfflineQueue])

  const removeQueueItem = useCallback((id) => {
    setOfflineQueue((prev) => {
      const next = prev.filter((item) => item.id !== id)
      saveQueueSync(next)
      return next
    })
  }, [])

  const clearOfflineQueue = useCallback(() => {
    setOfflineQueue((prev) => {
      const next = prev.filter((item) => item.accountId && item.accountId !== activeAccountId)
      saveQueueSync(next)
      return next
    })
  }, [activeAccountId])

  const saveOfflinePack = useCallback((pack) => {
    setOfflinePacks((prev) => {
      const filtered = prev.filter((p) => p.id !== pack.id)
      const next = saveOfflinePacksSync(activeAccountId, [
        ...filtered,
        { ...pack, savedAt: new Date().toISOString(), bytes: estimateBytes(pack) },
      ])
      return next
    })
  }, [activeAccountId])

  const removeOfflinePack = useCallback((packId) => {
    setOfflinePacks((prev) => saveOfflinePacksSync(activeAccountId, prev.filter((p) => p.id !== packId)))
  }, [activeAccountId])

  const accountQueue = offlineQueue.filter((item) => !item.accountId || item.accountId === activeAccountId)
  const offlineStorageBytes = estimateBytes(offlinePacks) + estimateBytes(accountQueue)

  return (
    <LowBandwidthContext.Provider
      value={{
        experienceMode,
        setExperienceMode,
        lowBandwidth,
        setLowBandwidth,
        toggleLowBandwidth: () => setExperienceMode((m) => (m === 'lite' ? 'full' : m === 'full' ? 'balanced' : 'lite')),
        isOnline,
        offlineQueue: accountQueue,
        enqueueOfflineAction,
        replayOfflineQueue,
        removeQueueItem,
        clearOfflineQueue,
        syncingQueue,
        lastSyncAt,
        offlinePacks,
        saveOfflinePack,
        removeOfflinePack,
        offlineStorageBytes,
        swUpdateAvailable,
        applySwUpdate,
        canInstallPwa: Boolean(installPromptEvent),
        promptInstallPwa,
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
  if (!ctx) {
    return {
      experienceMode: 'full',
      setExperienceMode: () => {},
      lowBandwidth: false,
      setLowBandwidth: () => {},
      toggleLowBandwidth: () => {},
      isOnline: true,
      offlineQueue: [],
      enqueueOfflineAction: () => ({ queued: false }),
      replayOfflineQueue: async () => ({ replayed: 0, failed: 0, conflicts: 0 }),
      removeQueueItem: () => {},
      clearOfflineQueue: () => {},
      syncingQueue: false,
      lastSyncAt: null,
      offlinePacks: [],
      saveOfflinePack: () => {},
      removeOfflinePack: () => {},
      offlineStorageBytes: 0,
      swUpdateAvailable: false,
      applySwUpdate: () => {},
      canInstallPwa: false,
      promptInstallPwa: async () => ({ outcome: 'unavailable' }),
      dyslexiaMode: false,
      setDyslexiaMode: () => {},
      highContrast: false,
      setHighContrast: () => {},
    }
  }
  return ctx
}
