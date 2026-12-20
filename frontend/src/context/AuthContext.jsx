import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { isNeonAuthConfigured, neonAuthClient } from '../lib/neonAuth'
import { apiRequest, setAuthToken } from '../services/api'

const AuthContext = createContext(null)
const NEON_SESSION_STORAGE_KEY = 'bb_neon_session'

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

  const applyNeonSession = useCallback((data) => {
    if (!data?.user) return null
    const token = data.session?.token || data.token || null
    const normalized = {
      user: data.user,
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
        setAuthToken(stored.token || null)
        setSession(stored)
        return stored
      }
      setSession(null)
      writeStoredNeonSession(null)
      return null
    } catch {
      const stored = readStoredNeonSession()
      if (stored?.user) {
        setAuthToken(stored.token || null)
        setSession(stored)
        return stored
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

  return (
    <AuthContext.Provider
      value={{
        session,
        user: session?.user || null,
        profile,
        role: profile?.role || null,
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
