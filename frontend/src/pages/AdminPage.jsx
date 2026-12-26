import { useEffect, useState } from 'react'
import { api, apiRequest } from '../services/api'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { SplitMark } from '../components/SplitMark'

export default function AdminPage() {
  const [overview, setOverview] = useState(null)
  const [users, setUsers] = useState([])
  const [activity, setActivity] = useState([])
  const [auditLogs, setAuditLogs] = useState([])
  const [monitoring, setMonitoring] = useState(null)
  const [appeals, setAppeals] = useState([])
  const [calibration, setCalibration] = useState(null)
  const [calProbeId, setCalProbeId] = useState('')
  const [calScore, setCalScore] = useState(3)
  const [calNotes, setCalNotes] = useState('')
  const [adjRationale, setAdjRationale] = useState('')
  const [calMsg, setCalMsg] = useState(null)
  const [calErr, setCalErr] = useState(null)
  const [authError, setAuthError] = useState(null)

  const refreshCalibration = () =>
    api.reviewerCalibration()
      .then((c) => {
        const d = c.data || null
        setCalibration(d)
        if (d?.available_anchor_probes?.[0] && !calProbeId) {
          setCalProbeId(d.available_anchor_probes[0].probe_id)
        }
      })
      .catch(() => {})

  useEffect(() => {
    let active = true
    api.monitoringMetrics().then((m) => active && setMonitoring(m.data)).catch(() => {})
    api.listAppeals().then((a) => active && setAppeals(a.data || [])).catch(() => {})
    api.reviewerCalibration().then((c) => {
      if (!active) return
      setCalibration(c.data || null)
      if (c.data?.available_anchor_probes?.[0]) {
        setCalProbeId(c.data.available_anchor_probes[0].probe_id)
      }
    }).catch(() => {})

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

  const handleSubmitCalibration = async (e) => {
    e.preventDefault()
    if (!calProbeId) return
    setCalErr(null)
    setCalMsg(null)
    try {
      const res = await api.submitCalibration({
        reviewer_id: 'REV-ADMIN',
        probe_id: calProbeId,
        reviewer_score: Number(calScore),
        notes: calNotes,
      })
      setCalMsg(`Recorded calibration ${res.data.recorded.calibration_id} (deviation ${res.data.recorded.deviation}).`)
      setCalNotes('')
      await refreshCalibration()
    } catch (err) {
      setCalErr(err.message)
    }
  }

  const handleAdjudicate = async (probeId) => {
    if (!adjRationale.trim()) return
    setCalErr(null)
    setCalMsg(null)
    try {
      const res = await api.adjudicateCalibration({
        probe_id: probeId,
        final_score: Number(calScore),
        rationale: adjRationale,
      })
      setCalMsg(`Adjudication ${res.data.adjudication_id} finalized for ${probeId}.`)
      setAdjRationale('')
      await refreshCalibration()
    } catch (err) {
      setCalErr(err.message)
    }
  }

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

      {monitoring && (
        <section className="space-y-2 border-t border-[var(--bb-border)] pt-6">
          <h2 className="font-editorial text-2xl font-semibold">Runtime Monitoring Probe (Measured In-Process)</h2>
          <div className="font-data text-xs text-[var(--bb-ink-muted)]">
            Uptime: {monitoring.uptime_seconds}s · DB Probe: {monitoring.db_probe_latency_ms}ms · Receipts: {monitoring.live_counts?.evidence_receipts} · Interviews: {monitoring.live_counts?.interviews} · Campus Drives: {monitoring.live_counts?.campus_drives}
          </div>
        </section>
      )}

      {/* Reviewer Calibration & Adjudication System */}
      <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="bb-label-caps">Innovation #7 · RBAC-Protected Calibration & Discrepancy Adjudication</div>
            <h2 className="font-editorial text-2xl font-semibold">Reviewer Calibration Dashboard</h2>
          </div>
          {calibration && (
            <span className="font-data text-xs px-2.5 py-1 rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)]">
              Rubric: {calibration.active_rubric_version || 'bb-cal-rubric-v2.0'} · Agreement: {calibration.inter_rater_agreement_pct ?? 100}% · Records: {calibration.total_calibrations || 0} · Queue: {calibration.review_assignment_queue?.length || 0}
            </span>
          )}
        </div>

        {calErr && <div role="alert" className="rounded border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-2.5 text-xs">{calErr}</div>}
        {calMsg && <div className="rounded border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-2.5 font-data text-xs">{calMsg}</div>}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleSubmitCalibration} className="bb-dossier-card p-4 space-y-3 text-xs">
            <div className="bb-label-caps">Anchor Probe Evaluation</div>
            <select aria-label="Anchor probe" value={calProbeId} onChange={(e) => setCalProbeId(e.target.value)} className="w-full rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data">
              {(calibration?.available_anchor_probes || []).map((p) => (
                <option key={p.probe_id} value={p.probe_id}>{p.probe_id} ({p.probe_set})</option>
              ))}
            </select>
            {calProbeId && (() => {
              const p = (calibration?.available_anchor_probes || []).find((x) => x.probe_id === calProbeId)
              return p ? (
                <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2.5 space-y-1 text-[11px]">
                  <div className="font-semibold">Candidate Anchor Response:</div>
                  <p className="text-[var(--bb-ink-muted)]">{p.answer_text}</p>
                  <div className="font-data text-[var(--bb-cobalt-text)]">{p.reference_response}</div>
                </div>
              ) : null
            })()}
            <div className="grid grid-cols-2 gap-2 items-center">
              <label className="flex flex-col gap-1">
                <span className="bb-label-caps">Score (0..4)</span>
                <input type="number" min={0} max={4} value={calScore} onChange={(e) => setCalScore(e.target.value)} className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
              </label>
              <label className="flex flex-col gap-1">
                <span className="bb-label-caps">Notes</span>
                <input value={calNotes} onChange={(e) => setCalNotes(e.target.value)} placeholder="Rubric observation..." className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5" />
              </label>
            </div>
            <button type="submit" className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">Record Calibration Score</button>
          </form>

          <div className="bb-dossier-card p-4 space-y-3 text-xs">
            <div className="bb-label-caps">Standardized 0–4 Rubric & Reviewer Agreement</div>
            <div className="space-y-1">
              {Object.entries(calibration?.standardized_rubric || {}).map(([lvl, desc]) => (
                <div key={lvl} className="font-data text-[11px]"><strong className="mr-1.5">{lvl}:</strong>{desc}</div>
              ))}
            </div>
            {(calibration?.reviewers || []).length > 0 && (
              <div className="divide-y divide-[var(--bb-border)] border-t border-[var(--bb-border)] pt-2">
                {calibration.reviewers.map((rv) => (
                  <div key={rv.reviewer_id} className="py-1.5 flex justify-between font-data">
                    <span>{rv.reviewer_id} ({rv.probes_evaluated} probes)</span>
                    <span>MAE {rv.mean_absolute_error} · Reliability {rv.reliability_score}% · {rv.calibration_status}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {(calibration?.discrepancies || []).length > 0 && (
          <div className="bb-dossier-card p-4 space-y-2 text-xs">
            <div className="bb-label-caps">Score Discrepancies & Human Adjudication Queue</div>
            {calibration.discrepancies.map((d) => (
              <div key={d.probe_id} className="border-t border-[var(--bb-border)] pt-2 space-y-1.5">
                <div className="font-data font-semibold">{d.probe_id} · Spread {d.score_spread} · Status: {d.status}</div>
                {d.adjudication ? (
                  <div className="text-[var(--bb-emerald-ink)]">Adjudicated ({d.adjudication.final_score}/4): {d.adjudication.rationale}</div>
                ) : (
                  <div className="flex gap-2">
                    <input value={adjRationale} onChange={(e) => setAdjRationale(e.target.value)} placeholder="Adjudication rationale..." className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1" />
                    <button type="button" onClick={() => handleAdjudicate(d.probe_id)} className="bb-btn-titanium px-3 py-1 cursor-pointer">Adjudicate Final Score</button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="space-y-2 border-t border-[var(--bb-border)] pt-6">
        <h2 className="font-editorial text-2xl font-semibold">Human Review & Integrity Appeals ({appeals.length})</h2>
        {appeals.length === 0 ? (
          <p className="text-xs text-[var(--bb-ink-muted)]">No integrity appeals submitted.</p>
        ) : (
          <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)] text-xs">
            {appeals.map((a) => (
              <div key={a.appeal_id} className="py-2.5 flex flex-wrap justify-between items-center gap-2">
                <div>
                  <span className="font-data font-semibold">{a.appeal_id} · {a.learner_id} · {a.status}</span>
                  <div className="text-[var(--bb-ink-muted)]">{a.reason}</div>
                </div>
                {a.status === 'pending_review' && (
                  <button
                    type="button"
                    onClick={() => api.resolveAppeal(a.appeal_id, { status: 'upheld_cleared', reviewer_id: 'REV-ADMIN', resolution_note: 'Cleared on human review.' }).then(() => api.listAppeals().then((r) => setAppeals(r.data || [])))}
                    className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer"
                  >
                    Clear Appeal
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
