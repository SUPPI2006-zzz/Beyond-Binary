import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { isNeonAuthConfigured, neonAuthClient } from '../lib/neonAuth'
import { apiRequest, setAuthToken } from '../services/api'

const AuthContext = createContext(null)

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

  const refreshNeonSession = useCallback(async () => {
    if (!isNeonAuthConfigured || !neonAuthClient) return null
    try {
      const res = await neonAuthClient.getSession()
      const data = res?.data || null
      if (data?.user) {
        const normalized = {
          user: data.user,
          token: data.session?.token || null,
          access_token: data.session?.token || null,
          provider: 'neon',
        }
        setSession(normalized)
        return normalized
      }
      setSession(null)
      return null
    } catch {
      setSession(null)
      return null
    }
  }, [])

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
