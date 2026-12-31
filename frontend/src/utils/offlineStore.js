/**
 * IndexedDB + localStorage fallback store for account-scoped offline queue & offline learning packs.
 * Sensitive actions (hiring offers, credential revocation, consent changes, privacy deletion) are blocked from auto-replay.
 */

const DB_NAME = 'beyond_binary_offline_v1'
const DB_VERSION = 1
const QUEUE_LS_KEY = 'bb_offline_queue_v2'
const PACKS_LS_KEY = 'bb_offline_learning_packs_v1'

export const SENSITIVE_OFFLINE_PATHS = [
  '/revoke',
  '/delete-request',
  '/offer',
  '/pipeline',
  '/sharing',
  '/consent',
  '/adjudicate',
  '/disclose-identity',
]

export function isSensitiveOfflineAction(endpoint = '') {
  const low = String(endpoint).toLowerCase()
  return SENSITIVE_OFFLINE_PATHS.some((pat) => low.includes(pat))
}

function stripConfidentialFields(item) {
  if (!item || typeof item !== 'object') return item
  const copy = { ...item }
  delete copy.answer_key
  delete copy.rubric
  delete copy.expected_answer
  delete copy.private_tests
  return copy
}

function openDb() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('IndexedDB unavailable'))
      return
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains('kv')) {
        db.createObjectStore('kv')
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

export async function idbGet(key, fallback = null) {
  try {
    const db = await openDb()
    return await new Promise((resolve) => {
      const tx = db.transaction('kv', 'readonly')
      const req = tx.objectStore('kv').get(key)
      req.onsuccess = () => resolve(req.result ?? fallback)
      req.onerror = () => resolve(fallback)
    })
  } catch {
    try {
      const raw = localStorage.getItem(key)
      return raw ? JSON.parse(raw) : fallback
    } catch {
      return fallback
    }
  }
}

export async function idbSet(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch { /* ignore quota */ }
  try {
    const db = await openDb()
    await new Promise((resolve, reject) => {
      const tx = db.transaction('kv', 'readwrite')
      const req = tx.objectStore('kv').put(value, key)
      req.onsuccess = () => resolve()
      req.onerror = () => reject(req.error)
    })
  } catch { /* fallback already saved to localStorage */ }
}

export function loadQueueSync() {
  try {
    return JSON.parse(localStorage.getItem(QUEUE_LS_KEY) || '[]')
  } catch {
    return []
  }
}

export function saveQueueSync(items) {
  try {
    localStorage.setItem(QUEUE_LS_KEY, JSON.stringify(items))
  } catch { /* ignore */ }
  void idbSet(QUEUE_LS_KEY, items)
}

export function loadOfflinePacksSync(accountId = 'L050') {
  try {
    const all = JSON.parse(localStorage.getItem(PACKS_LS_KEY) || '{}')
    return Array.isArray(all[accountId]) ? all[accountId] : []
  } catch {
    return []
  }
}

export function saveOfflinePacksSync(accountId = 'L050', packs = []) {
  const sanitized = packs.map(stripConfidentialFields)
  try {
    const all = JSON.parse(localStorage.getItem(PACKS_LS_KEY) || '{}')
    all[accountId] = sanitized
    localStorage.setItem(PACKS_LS_KEY, JSON.stringify(all))
    void idbSet(PACKS_LS_KEY, all)
  } catch { /* ignore */ }
  return sanitized
}

export function estimateBytes(obj) {
  try {
    return new Blob([JSON.stringify(obj)]).size
  } catch {
    return JSON.stringify(obj || {}).length
  }
}
