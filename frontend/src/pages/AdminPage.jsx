import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { SplitMark } from '../components/SplitMark'

export default function AdminPage() {
  const [overview, setOverview] = useState(null)
  const [users, setUsers] = useState([])
  const [activity, setActivity] = useState([])
  const [auditLogs, setAuditLogs] = useState([])
  const [authError, setAuthError] = useState(null)

  useEffect(() => {
    let active = true
    async function load() {
      let headers = {}
      if (isSupabaseConfigured && supabase) {
        const { data } = await supabase.auth.getSession()
        if (data?.session?.access_token) {
          headers = { Authorization: `Bearer ${data.session.access_token}` }
        }
      }
      try {
        const [ov, us, ac, au] = await Promise.all([
          apiRequest('/admin/overview', { headers }),
          apiRequest('/admin/users', { headers }),
          apiRequest('/admin/activity', { headers }),
          apiRequest('/admin/audit-logs', { headers }),
        ])
        if (!active) return
        setOverview(ov.data)
        setUsers(us.data || [])
        setActivity(ac.data || [])
        setAuditLogs(au.data || [])
      } catch (err) {
        if (active) setAuthError(err.message)
      }
    }
    load()
    const timer = window.setInterval(load, 30000) // periodic protected polling
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [])

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">CEO Control Panel · MFA (aal2) Enforced</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Administration & Audit</h1>
        </div>
        <SplitMark
          state={authError ? 'invalid' : 'verified'}
          showLabel
          label={authError ? 'Protected (Admin aal2 required)' : 'Authorized Admin Session'}
        />
      </div>

      {authError ? (
        <div className="bb-dossier-card p-6 space-y-2 bg-[var(--bb-surface-attention)]">
          <div className="font-editorial text-xl font-semibold">Administrator Access Denied</div>
          <p className="text-sm text-[var(--bb-ink)]">{authError}</p>
          <p className="text-xs text-[var(--bb-ink-muted)] font-data">
            This endpoint requires a verified Supabase JWT with server-managed role=admin and MFA assurance level aal2.
          </p>
        </div>
      ) : overview && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-[var(--bb-border)] border-y border-[var(--bb-border)] py-4">
            <div className="px-3 py-2"><div className="bb-label-caps">Real Accounts</div><div className="font-data text-3xl font-semibold">{overview.accounts.total_real_accounts}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Verified</div><div className="font-data text-3xl font-semibold">{overview.accounts.verified_accounts}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">DAU (24h) / MAU (30d)</div><div className="font-data text-3xl font-semibold">{overview.accounts.daily_active_users_24h} / {overview.accounts.monthly_active_users_30d}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Issued Credentials</div><div className="font-data text-3xl font-semibold">{overview.platform_activity.credentials_issued}</div></div>
          </div>

          <section className="space-y-2">
            <h2 className="font-editorial text-2xl font-semibold">Registered Accounts ({users.length})</h2>
            <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)] text-xs font-data">
              {users.map((u) => (
                <div key={u.user_id} className="py-2 flex flex-wrap justify-between gap-2">
                  <span>{u.email} ({u.role})</span>
                  <span>{u.status} · {u.email_verified ? 'verified' : 'unverified'}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <h2 className="font-editorial text-2xl font-semibold">Recent Auth Activity (Polling 30s)</h2>
              <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)] text-xs font-data">
                {activity.slice(0, 10).map((a) => (
                  <div key={a.id} className="py-1.5 flex justify-between gap-2">
                    <span>{a.event_type}</span>
                    <span>{a.outcome}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="space-y-2">
              <h2 className="font-editorial text-2xl font-semibold">Immutable Admin Audit Logs</h2>
              <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)] text-xs font-data">
                {auditLogs.slice(0, 10).map((l) => (
                  <div key={l.id} className="py-1.5 flex justify-between gap-2">
                    <span>{l.action} → {l.target_id || '—'}</span>
                    <span>{l.outcome}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
