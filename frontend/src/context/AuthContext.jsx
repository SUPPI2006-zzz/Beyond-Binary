import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { apiRequest, setAuthToken } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [session, setSession] = useState(null)
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(isSupabaseConfigured)

  const syncServerProfile = useCallback(async (activeSession) => {
    const token = activeSession?.access_token || null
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

  useEffect(() => {
    if (!isSupabaseConfigured || !supabase) {
      setLoading(false)
      return undefined
    }
    let active = true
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
  }, [syncServerProfile])

  const signOut = useCallback(async () => {
    setAuthToken(null)
    setSession(null)
    setProfile(null)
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
        isAuthenticated: Boolean(session?.access_token),
        isConfigured: isSupabaseConfigured,
        loading,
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
