import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { GitBranch, ShieldCheck, Clock, Sliders, CheckCircle2, AlertTriangle } from 'lucide-react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'

export default function ProofGraphPage() {
  const navigate = useNavigate()
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId, setRoleId] = useState('J01')
  const [roles, setRoles] = useState([])
  const [graphData, setGraphData] = useState(null)
  const [receipts, setReceipts] = useState([])
  const [verifiedMap, setVerifiedMap] = useState({})
  const [simLevels, setSimLevels] = useState({ S01: 3, S05: 3 })
  const [weeklyHours, setWeeklyHours] = useState(8)
  const [simResult, setSimResult] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.roles().then((r) => setRoles(r.data || [])).catch(() => {})
  }, [])

  useEffect(() => {
    let active = true
    setError(null)
    Promise.all([
      api.proofGraph(learnerId, roleId),
      api.evidenceReceipts(learnerId),
    ])
      .then(([pgRes, rcpRes]) => {
        if (!active) return
        setGraphData(pgRes.data)
        setReceipts(rcpRes.data || [])
      })
      .catch((err) => active && setError(err.message))
    return () => { active = false }
  }, [learnerId, roleId])

  const handleVerifyReceipt = async (receiptId) => {
    try {
      const res = await api.verifyReceipt(receiptId)
      setVerifiedMap((prev) => ({ ...prev, [receiptId]: res.data }))
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSimulate = async () => {
    try {
      const res = await api.readinessSimulator({
        learner_id: learnerId,
        hypothetical_skill_levels: simLevels,
        target_role_id: roleId,
        weekly_hours: weeklyHours,
      })
      setSimResult(res.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleTargetedReassess = async (skillId) => {
    try {
      const res = await api.reassessStale({ learner_id: learnerId, skill_id: skillId, language: 'en' })
      if (res.data?.session_id) navigate('/assessment')
    } catch (err) {
      setError(err.message)
    }
  }

  const skillNodes = (graphData?.nodes || []).filter((n) => n.node_type === 'skill')

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-10">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Beyond Binary 2.0 · Core Innovation Graph</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Proof Graph & Readiness Simulator</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            Traces every claim, GitHub/portfolio artifact, SHA-256 Evidence Receipt, prerequisite DAG, and Ed25519 credential into explainable role readiness.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <label className="flex flex-col gap-1 text-xs">
            <span className="bb-label-caps">Learner</span>
            <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
              {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-xs">
            <span className="bb-label-caps">Target Role</span>
            <select value={roleId} onChange={(e) => setRoleId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
              {roles.map((r) => <option key={r.id} value={r.id}>{r.id} — {r.title}</option>)}
            </select>
          </label>
        </div>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

      {graphData && (
        <>
          {/* Summary Strip */}
          <div className="grid grid-cols-2 md:grid-cols-5 divide-y md:divide-y-0 md:divide-x divide-[var(--bb-border)] border-y border-[var(--bb-border)] py-4">
            <div className="px-3 py-2"><div className="bb-label-caps">Focus Skills</div><div className="font-data text-3xl font-semibold">{graphData.summary.total_focus_skills}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Verified Skills</div><div className="font-data text-3xl font-semibold text-[var(--bb-lime-ink)]">{graphData.summary.verified_skills_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Unverified Claims</div><div className="font-data text-3xl font-semibold text-[var(--bb-amber)]">{graphData.summary.unverified_claims_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Evidence Receipts</div><div className="font-data text-3xl font-semibold">{graphData.summary.receipts_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Overall Freshness</div><div className="font-data text-3xl font-semibold">{Math.round((graphData.summary.overall_freshness || 1) * 100)}%</div></div>
          </div>

          {/* Proof Graph DAG Nodes & Topological Unlock Sequence */}
          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
                <GitBranch className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
                Topological Proof DAG ({graphData.topological_unlock_order.join(' → ')})
              </h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {skillNodes.map((node) => (
                <div key={node.id} className="bb-dossier-card p-4 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="font-data text-xs text-[var(--bb-ink-subtle)]">{node.skill_id} · {node.category}</span>
                      <h3 className="font-editorial text-lg font-semibold">{node.label}</h3>
                    </div>
                    <SplitMark
                      state={node.proof_state === 'credentialed' || node.proof_state === 'evidenced' ? 'confirmed' : node.proof_state === 'unverified_claim' ? 'provisional' : 'unverified'}
                      showLabel
                      label={node.proof_state.replaceAll('_', ' ')}
                      size={14}
                    />
                  </div>
                  <div className="font-data text-xs flex flex-wrap gap-3 text-[var(--bb-ink-muted)]">
                    <span>Level: {node.confirmed_level}{node.required_level ? ` / Req ${node.required_level}` : ''}</span>
                    <span>Receipts: {node.receipt_count}</span>
                    <span>Artifacts: {node.corroboration_count}</span>
                    <span>Creds: {node.active_credential_count}</span>
                  </div>
                  {node.missing_prerequisites?.length > 0 && (
                    <div className="text-xs text-[var(--bb-amber-ink)]">
                      Prereq blockers: {node.missing_prerequisites.join(', ')}
                    </div>
                  )}
                </div>
              ))}
            </div>

            {graphData.blockers?.length > 0 && (
              <div className="bb-dossier-card p-4 bg-[var(--bb-surface-elevated)] space-y-2">
                <div className="bb-label-caps inline-flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 text-[var(--bb-amber)]" aria-hidden="true" />
                  DFS Prerequisite & Evidence Blockers
                </div>
                <ul className="space-y-1 text-xs">
                  {graphData.blockers.map((b) => (
                    <li key={b.skill_id}>
                      <strong>{b.skill_name} ({b.skill_id})</strong>: {b.reasons.join(' ')}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {/* Proof Freshness Priority Queue */}
          <section className="space-y-3 border-t border-[var(--bb-border)] pt-6">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <Clock className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
              Proof Freshness Engine (Min-Heap Priority Queue)
            </h2>
            {(graphData.freshness_queue || []).length === 0 ? (
              <p className="text-sm text-[var(--bb-ink-muted)]">No verified skill records yet for {learnerId}. Complete an assessment to populate freshness decay tracking.</p>
            ) : (
              <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
                {graphData.freshness_queue.map((f) => (
                  <div key={f.skill_id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-medium">{f.skill_name} ({f.skill_id}) — Level {f.estimated_level}</div>
                      <div className="font-data text-xs text-[var(--bb-ink-muted)]">
                        Freshness: {Math.round(f.freshness_score * 100)}% · Status: {f.status} · Age: {f.days_since_verified}d (half-life {f.half_life_days}d)
                      </div>
                    </div>
                    {f.needs_reassessment ? (
                      <button type="button" onClick={() => handleTargetedReassess(f.skill_id)} className="bb-btn-cobalt px-3 py-1.5 text-xs font-medium cursor-pointer">
                        Targeted 3-Item Re-Assessment
                      </button>
                    ) : (
                      <span className="font-data text-xs text-[var(--bb-lime-ink)] inline-flex items-center gap-1">
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" /> Fresh
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Career Readiness Simulator */}
          <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <Sliders className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
              Career Readiness Simulator (Non-Mutating What-If)
            </h2>
            <div className="bb-dossier-card p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <label className="text-xs space-y-1">
                  <span className="bb-label-caps">Simulated Python (S01) Level: {simLevels.S01}</span>
                  <input type="range" min="0" max="4" value={simLevels.S01} onChange={(e) => setSimLevels((p) => ({ ...p, S01: Number(e.target.value) }))} className="w-full" />
                </label>
                <label className="text-xs space-y-1">
                  <span className="bb-label-caps">Simulated SQL (S05) Level: {simLevels.S05}</span>
                  <input type="range" min="0" max="4" value={simLevels.S05} onChange={(e) => setSimLevels((p) => ({ ...p, S05: Number(e.target.value) }))} className="w-full" />
                </label>
                <label className="text-xs space-y-1">
                  <span className="bb-label-caps">Weekly Study Budget: {weeklyHours} hrs/wk</span>
                  <input type="range" min="2" max="30" value={weeklyHours} onChange={(e) => setWeeklyHours(Number(e.target.value))} className="w-full" />
                </label>
              </div>
              <button type="button" onClick={handleSimulate} className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">
                Run What-If Readiness Simulation
              </button>

              {simResult && (
                <div className="space-y-3 pt-2 border-t border-[var(--bb-border)]">
                  <div className="font-data text-xs text-[var(--bb-ink-muted)]">
                    Simulation only (DB unchanged) · Est. weeks to target role ({roleId}): <strong>{simResult.estimated_weeks_to_target_role}</strong>
                    {simResult.newly_unlocked_roles?.length > 0 && ` · Newly unlocked: ${simResult.newly_unlocked_roles.join(', ')}`}
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
                    {simResult.role_comparisons.slice(0, 4).map((rc) => (
                      <div key={rc.role_id} className="rounded-[6px] border border-[var(--bb-border)] p-3 bg-[var(--bb-surface-elevated)]">
                        <div className="text-xs font-semibold">{rc.role_title}</div>
                        <div className="font-data text-xs mt-1">
                          {rc.baseline_readiness_pct}% → <strong>{rc.simulated_readiness_pct}%</strong>
                          <span className="text-[var(--bb-lime-ink)] ml-1">(+{rc.delta_pct}%)</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </section>

          {/* Evidence Receipts Ledger */}
          <section className="space-y-3 border-t border-[var(--bb-border)] pt-6">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-[var(--bb-lime-ink)]" aria-hidden="true" />
              SHA-256 Evidence Receipts ({receipts.length})
            </h2>
            {receipts.length === 0 ? (
              <p className="text-sm text-[var(--bb-ink-muted)]">No Evidence Receipts yet for {learnerId}.</p>
            ) : (
              <div className="space-y-3">
                {receipts.map((rc) => (
                  <div key={rc.receipt_id} className="bb-dossier-card p-4 flex flex-wrap items-center justify-between gap-3">
                    <div className="space-y-1">
                      <div className="font-data text-xs font-semibold">
                        {rc.receipt_id} · {rc.source_type} · {rc.skill_id || 'General'} · Level {rc.proficiency_level}
                      </div>
                      <div className="text-xs text-[var(--bb-ink-muted)]">{rc.explanation}</div>
                      <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
                        Hash: {rc.evidence_hash.slice(0, 24)}… · 95% CI: [{rc.confidence_interval?.low}, {rc.confidence_interval?.high}]
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {verifiedMap[rc.receipt_id] && (
                        <span className={`font-data text-xs ${verifiedMap[rc.receipt_id].integrity_valid ? 'text-[var(--bb-lime-ink)]' : 'text-[var(--bb-crimson)]'}`}>
                          {verifiedMap[rc.receipt_id].integrity_valid ? 'TAMPER-FREE' : 'MISMATCH'}
                        </span>
                      )}
                      <button type="button" onClick={() => handleVerifyReceipt(rc.receipt_id)} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">
                        Verify Receipt Hash
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}
