import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { isNeonAuthConfigured, neonAuthClient } from '../lib/neonAuth'
import { apiRequest, setAuthToken } from '../services/api'

const AuthContext = createContext(null)
const NEON_SESSION_STORAGE_KEY = 'bb_neon_session'

function normalizeRole(rawRole) {
  const val = String(rawRole || '').trim().toLowerCase()
  if (val === 'recruiter') return 'recruiter'
  if (val === 'admin' || val === 'ceo') return val
  if (val === 'learner' || val === 'student' || val === 'beginner') return 'learner'
  return null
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
      // Never persist client-editable authorization roles in localStorage
      const safeSession = {
        user: { id: normalized.user.id, email: normalized.user.email, name: normalized.user.name },
        token: normalized.token || null,
        access_token: normalized.access_token || normalized.token || null,
        provider: 'neon',
      }
      window.localStorage.setItem(NEON_SESSION_STORAGE_KEY, JSON.stringify(safeSession))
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
  const [roleLoading, setRoleLoading] = useState(false)

  const syncServerProfile = useCallback(async (activeSession) => {
    const token = activeSession?.access_token || activeSession?.token || null
    setAuthToken(token)
    if (!token) {
      setProfile(null)
      setRoleLoading(false)
      return null
    }
    setRoleLoading(true)
    try {
      const res = await apiRequest('/auth/me')
      setProfile(res.data || null)
      return res.data || null
    } catch {
      setProfile(null)
      return null
    } finally {
      setRoleLoading(false)
    }
  }, [])

  const applyNeonSession = useCallback((data) => {
    if (!data?.user) return null
    const token = data.session?.token || data.token || null
    const normalized = {
      user: { id: data.user.id, email: data.user.email, name: data.user.name },
      token,
      access_token: token,
      provider: 'neon',
    }
    setAuthToken(token)
    setSession(normalized)
    writeStoredNeonSession(normalized)
    syncServerProfile(normalized)
    return normalized
  }, [syncServerProfile])

  const refreshNeonSession = useCallback(async () => {
    if (!isNeonAuthConfigured || !neonAuthClient) return null
    try {
      const res = await neonAuthClient.getSession()
      const data = res?.data || null
      if (data?.user) {
        return applyNeonSession(data)
      }
      const stored = readStoredNeonSession()
      if (stored?.user && (stored.token || stored.access_token)) {
        setAuthToken(stored.token || stored.access_token)
        setSession(stored)
        await syncServerProfile(stored)
        return stored
      }
      setSession(null)
      setProfile(null)
      writeStoredNeonSession(null)
      return null
    } catch {
      const stored = readStoredNeonSession()
      if (stored?.user && (stored.token || stored.access_token)) {
        setAuthToken(stored.token || stored.access_token)
        setSession(stored)
        await syncServerProfile(stored)
        return stored
      }
      setSession(null)
      setProfile(null)
      return null
    }
  }, [applyNeonSession, syncServerProfile])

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
    setRoleLoading(false)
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

  // Strictly trust server-managed /api/auth/me role — never user_metadata or localStorage
  const effectiveRole = normalizeRole(profile?.role)

  return (
    <AuthContext.Provider
      value={{
        session,
        user: session?.user || null,
        profile,
        role: effectiveRole,
        learnerId: profile?.learner_id || null,
        recruiterId: profile?.recruiter_id || null,
        orgId: profile?.org_id || null,
        officerId: profile?.officer_id || null,
        isAuthenticated: Boolean(session?.user || session?.access_token),
        isConfigured: isNeonAuthConfigured || isSupabaseConfigured,
        authProvider: isNeonAuthConfigured ? 'neon' : isSupabaseConfigured ? 'supabase' : 'demo',
        loading,
        roleLoading,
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

