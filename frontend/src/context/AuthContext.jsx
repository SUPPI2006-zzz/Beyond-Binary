import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { isNeonAuthConfigured, neonAuthClient } from '../lib/neonAuth'
import { apiRequest, setAuthToken } from '../services/api'

const AuthContext = createContext(null)
const NEON_SESSION_STORAGE_KEY = 'bb_neon_session'
const ACCOUNT_ROLES_STORAGE_KEY = 'bb_account_roles'

function normalizeRole(rawRole) {
  const val = String(rawRole || '').trim().toLowerCase()
  if (val === 'recruiter') return 'recruiter'
  if (val === 'admin' || val === 'ceo') return val
  if (val === 'learner' || val === 'student' || val === 'beginner') return 'learner'
  return null
}

function readStoredAccountRole(email) {
  if (!email) return null
  try {
    const raw = window.localStorage.getItem(ACCOUNT_ROLES_STORAGE_KEY)
    if (!raw) return null
    const map = JSON.parse(raw)
    return normalizeRole(map?.[email.trim().toLowerCase()])
  } catch {
    return null
  }
}

function writeStoredAccountRole(email, role) {
  const normalized = normalizeRole(role)
  if (!email || !normalized) return
  try {
    const raw = window.localStorage.getItem(ACCOUNT_ROLES_STORAGE_KEY)
    const map = raw ? JSON.parse(raw) : {}
    map[email.trim().toLowerCase()] = normalized
    window.localStorage.setItem(ACCOUNT_ROLES_STORAGE_KEY, JSON.stringify(map))
  } catch {
    // ignore storage errors
  }
}

function readStoredNeonSession() {
  try {
    const raw = window.localStorage.getItem(NEON_SESSION_STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (parsed?.user?.email || parsed?.user?.id) return parsed
  } catch {
    // ignore storage errors
  }
  return null
}

function writeStoredNeonSession(normalized) {
  try {
    if (normalized?.user) {
      window.localStorage.setItem(NEON_SESSION_STORAGE_KEY, JSON.stringify(normalized))
    } else {
      window.localStorage.removeItem(NEON_SESSION_STORAGE_KEY)
    }
  } catch {
    // ignore storage errors
  }
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null)
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(isNeonAuthConfigured || isSupabaseConfigured)

  const syncServerProfile = useCallback(async (activeSession) => {
    const token = activeSession?.access_token || activeSession?.token || null
    setAuthToken(token)
    if (!token) {
      setProfile(null)
      return
    }
    try {
      const res = await apiRequest('/auth/me')
      setProfile(res.data)
    } catch {
      setProfile(null)
    }
  }, [])

  const applyNeonSession = useCallback((data, explicitRole = null) => {
    if (!data?.user) return null
    const token = data.session?.token || data.token || null
    const email = data.user?.email || ''
    const resolvedRole =
      normalizeRole(explicitRole) ||
      normalizeRole(data.user?.role) ||
      normalizeRole(data.user?.account_type) ||
      normalizeRole(data.user?.user_metadata?.requested_account_type) ||
      readStoredAccountRole(email) ||
      'learner'
    if (email && resolvedRole) {
      writeStoredAccountRole(email, resolvedRole)
    }
    const normalized = {
      user: { ...data.user, role: resolvedRole },
      role: resolvedRole,
      token,
      access_token: token,
      provider: 'neon',
    }
    setAuthToken(token)
    setSession(normalized)
    writeStoredNeonSession(normalized)
    return normalized
  }, [])

  const refreshNeonSession = useCallback(async () => {
    if (!isNeonAuthConfigured || !neonAuthClient) return null
    try {
      const res = await neonAuthClient.getSession()
      const data = res?.data || null
      if (data?.user) {
        return applyNeonSession(data)
      }
      const stored = readStoredNeonSession()
      if (stored?.user) {
        const storedRole = normalizeRole(stored.role || stored.user?.role) || readStoredAccountRole(stored.user?.email) || 'learner'
        const hydrated = { ...stored, role: storedRole, user: { ...stored.user, role: storedRole } }
        setAuthToken(hydrated.token || null)
        setSession(hydrated)
        return hydrated
      }
      setSession(null)
      writeStoredNeonSession(null)
      return null
    } catch {
      const stored = readStoredNeonSession()
      if (stored?.user) {
        const storedRole = normalizeRole(stored.role || stored.user?.role) || readStoredAccountRole(stored.user?.email) || 'learner'
        const hydrated = { ...stored, role: storedRole, user: { ...stored.user, role: storedRole } }
        setAuthToken(hydrated.token || null)
        setSession(hydrated)
        return hydrated
      }
      setSession(null)
      return null
    }
  }, [applyNeonSession])

  useEffect(() => {
    let active = true
    if (isNeonAuthConfigured && neonAuthClient) {
      refreshNeonSession().finally(() => {
        if (active) setLoading(false)
      })
      return () => { active = false }
    }

    if (!isSupabaseConfigured || !supabase) {
      setLoading(false)
      return undefined
    }
    supabase.auth.getSession().then(({ data }) => {
      if (!active) return
      const s = data?.session || null
      setSession(s)
      syncServerProfile(s).finally(() => {
        if (active) setLoading(false)
      })
    })
    const { data: sub } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession)
      syncServerProfile(nextSession)
    })
    return () => {
      active = false
      sub?.subscription?.unsubscribe()
    }
  }, [refreshNeonSession, syncServerProfile])

  const signOut = useCallback(async () => {
    setAuthToken(null)
    setSession(null)
    setProfile(null)
    writeStoredNeonSession(null)
    if (isNeonAuthConfigured && neonAuthClient) {
      try {
        await neonAuthClient.signOut()
      } catch {
        // ignore signOut errors
      }
    }
    if (isSupabaseConfigured && supabase) {
      await supabase.auth.signOut()
    }
  }, [])

  const effectiveRole =
    normalizeRole(profile?.role) ||
    normalizeRole(session?.role) ||
    normalizeRole(session?.user?.role) ||
    normalizeRole(session?.user?.user_metadata?.requested_account_type) ||
    (session?.user ? readStoredAccountRole(session.user.email) || 'learner' : null)

  return (
    <AuthContext.Provider
      value={{
        session,
        user: session?.user || null,
        profile,
        role: effectiveRole,
        isAuthenticated: Boolean(session?.user || session?.access_token),
        isConfigured: isNeonAuthConfigured || isSupabaseConfigured,
        authProvider: isNeonAuthConfigured ? 'neon' : isSupabaseConfigured ? 'supabase' : 'demo',
        loading,
        applyNeonSession,
        refreshSession: refreshNeonSession,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
