import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  GitBranch,
  ShieldCheck,
  Clock,
  Sliders,
  CheckCircle2,
  AlertTriangle,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Download,
  Scale,
} from 'lucide-react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ExtendedInnovationsPanel } from '../components/ExtendedInnovationsPanel'
import { ExplodedProofAssembly } from '../components/arctic/ArcticArtifacts'

export default function ProofGraphPage() {
  const navigate = useNavigate()
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId, setRoleId] = useState('J01')
  const [roles, setRoles] = useState([])
  const [graphData, setGraphData] = useState(null)
  const [receipts, setReceipts] = useState([])
  const [verifiedMap, setVerifiedMap] = useState({})

  // Proof Graph interactive exploration & accessibility alternative
  const [nodeTypeFilter, setNodeTypeFilter] = useState('all')
  const [proofStateFilter, setProofStateFilter] = useState('all')
  const [graphSearch, setGraphSearch] = useState('')
  const [viewMode, setViewMode] = useState('graph') // graph | table
  const [zoom, setZoom] = useState(1)
  const [panX, setPanX] = useState(0)
  const [selectedNodeId, setSelectedNodeId] = useState('')

  // Simulator 2.0
  const [simLevels, setSimLevels] = useState({ S01: 3, S05: 3 })
  const [weeklyHours, setWeeklyHours] = useState(8)
  const [simStrategy, setSimStrategy] = useState('balanced_weekly')
  const [simResult, setSimResult] = useState(null)

  // Evidence Receipt 2.0 Compare + Feedback
  const [compareIds, setCompareIds] = useState([])
  const [compareResult, setCompareResult] = useState(null)
  const [feedbackComment, setFeedbackComment] = useState('')
  const [feedbackState, setFeedbackState] = useState('note')
  const [activeFeedbackRcp, setActiveFeedbackRcp] = useState(null)

  const [error, setError] = useState(null)

  const reloadGraphAndReceipts = (lid, rid) => {
    setError(null)
    return Promise.all([api.proofGraph(lid, rid), api.evidenceReceipts(lid)])
      .then(([pgRes, rcpRes]) => {
        setGraphData(pgRes.data)
        setReceipts(rcpRes.data || [])
        if (pgRes.data?.nodes?.length && !pgRes.data.nodes.some((n) => n.id === selectedNodeId)) {
          const firstSkill = pgRes.data.nodes.find((n) => n.node_type === 'skill') || pgRes.data.nodes[0]
          setSelectedNodeId(firstSkill?.id || '')
        }
      })
      .catch((err) => setError(err.message))
  }

  useEffect(() => {
    api.roles().then((r) => setRoles(r.data || [])).catch(() => {})
  }, [])

  useEffect(() => {
    let active = true
    setError(null)
    Promise.all([api.proofGraph(learnerId, roleId), api.evidenceReceipts(learnerId)])
      .then(([pgRes, rcpRes]) => {
        if (!active) return
        setGraphData(pgRes.data)
        setReceipts(rcpRes.data || [])
        const firstSkill = pgRes.data?.nodes?.find((n) => n.node_type === 'skill') || pgRes.data?.nodes?.[0]
        if (firstSkill) setSelectedNodeId(firstSkill.id)
      })
      .catch((err) => active && setError(err.message))
    return () => { active = false }
  }, [learnerId, roleId])

  const filteredNodes = useMemo(() => {
    const q = graphSearch.trim().toLowerCase()
    return (graphData?.nodes || []).filter((n) => {
      if (nodeTypeFilter !== 'all' && n.node_type !== nodeTypeFilter) return false
      if (proofStateFilter !== 'all' && n.proof_state !== proofStateFilter) return false
      if (q && !`${n.label || ''} ${n.skill_id || ''} ${n.id}`.toLowerCase().includes(q)) return false
      return true
    })
  }, [graphData, nodeTypeFilter, proofStateFilter, graphSearch])

  const nodePositions = useMemo(() => {
    const laneX = { learner: 60, claim: 190, artifact: 320, assessment: 320, interview: 320, receipt: 470, skill: 630, credential: 790, role: 920 }
    const counters = {}
    const pos = {}
    filteredNodes.forEach((n) => {
      const t = n.node_type || 'skill'
      const idx = counters[t] || 0
      counters[t] = idx + 1
      pos[n.id] = { x: laneX[t] ?? 500, y: 42 + idx * 54 }
    })
    return pos
  }, [filteredNodes])

  const selectedNode = useMemo(
    () => (graphData?.nodes || []).find((n) => n.id === selectedNodeId) || null,
    [graphData, selectedNodeId]
  )

  const handleVerifyReceipt = async (receiptId) => {
    try {
      const res = await api.verifyReceipt(receiptId)
      setVerifiedMap((prev) => ({ ...prev, [receiptId]: res.data }))
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDownloadReceipt = (rc) => {
    const blob = new Blob([JSON.stringify(rc, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `evidence-receipt-${rc.receipt_id}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleCompareReceipts = async () => {
    if (compareIds.length < 2) return
    setError(null)
    try {
      const res = await api.compareReceipts(learnerId, compareIds)
      setCompareResult(res.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSubmitReceiptFeedback = async (e) => {
    e.preventDefault()
    if (!activeFeedbackRcp || !feedbackComment.trim()) return
    setError(null)
    try {
      await api.receiptFeedback(activeFeedbackRcp, {
        actor_id: learnerId,
        review_state: feedbackState,
        comment: feedbackComment,
      })
      setActiveFeedbackRcp(null)
      setFeedbackComment('')
      await reloadGraphAndReceipts(learnerId, roleId)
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
        strategy: simStrategy,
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

  const skillNodes = filteredNodes.filter((n) => n.node_type === 'skill')

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-10">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Beyond Binary 2.0 · Core Innovation Graph</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Proof Graph & Readiness Simulator</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            Traces every claim, GitHub/portfolio/certificate artifact, assessment, interview, SHA-256 Evidence Receipt, prerequisite DAG, and Ed25519 credential into explainable role readiness.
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
          <div className="grid grid-cols-2 md:grid-cols-6 divide-y md:divide-y-0 md:divide-x divide-[var(--bb-border)] border-y border-[var(--bb-border)] py-4">
            <div className="px-3 py-2"><div className="bb-label-caps">Focus Skills</div><div className="font-data text-2xl font-semibold">{graphData.summary.total_focus_skills}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Verified Skills</div><div className="font-data text-2xl font-semibold text-[var(--bb-lime-ink)]">{graphData.summary.verified_skills_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Unverified Claims</div><div className="font-data text-2xl font-semibold text-[var(--bb-amber)]">{graphData.summary.unverified_claims_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Evidence Receipts</div><div className="font-data text-2xl font-semibold">{graphData.summary.receipts_count}</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Overall Freshness</div><div className="font-data text-2xl font-semibold">{Math.round((graphData.summary.overall_freshness || 1) * 100)}%</div></div>
            <div className="px-3 py-2"><div className="bb-label-caps">Conflicts / Gaps</div><div className="font-data text-2xl font-semibold">{graphData.summary.conflicts_count || 0}</div></div>
          </div>

          {/* Interactive Proof Graph 2.0 Explorer */}
          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
                <GitBranch className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
                Topological Proof DAG ({(graphData.topological_unlock_order || []).join(' → ')})
              </h2>
              <div className="flex flex-wrap gap-1.5 text-xs">
                <button type="button" onClick={() => setViewMode(viewMode === 'graph' ? 'table' : 'graph')} className="bb-btn-titanium px-2.5 py-1 cursor-pointer">
                  {viewMode === 'graph' ? 'Accessible Table View' : 'Interactive Graph View'}
                </button>
                <button type="button" aria-label="Zoom in graph" onClick={() => setZoom((z) => Math.min(1.6, Number((z + 0.15).toFixed(2))))} className="bb-btn-titanium p-1.5 cursor-pointer"><ZoomIn className="h-3.5 w-3.5" /></button>
                <button type="button" aria-label="Zoom out graph" onClick={() => setZoom((z) => Math.max(0.7, Number((z - 0.15).toFixed(2))))} className="bb-btn-titanium p-1.5 cursor-pointer"><ZoomOut className="h-3.5 w-3.5" /></button>
                <button type="button" aria-label="Reset graph zoom" onClick={() => { setZoom(1); setPanX(0) }} className="bb-btn-titanium p-1.5 cursor-pointer"><RotateCcw className="h-3.5 w-3.5" /></button>
              </div>
            </div>

            {/* Graph Filter Bar */}
            <div className="bb-dossier-card p-3 grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs">
              <label className="space-y-1">
                <span className="bb-label-caps">Node Type</span>
                <select value={nodeTypeFilter} onChange={(e) => setNodeTypeFilter(e.target.value)} className="w-full rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data">
                  {['all', 'skill', 'claim', 'artifact', 'assessment', 'interview', 'receipt', 'credential', 'role'].map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
              </label>
              <label className="space-y-1">
                <span className="bb-label-caps">Verification State</span>
                <select value={proofStateFilter} onChange={(e) => setProofStateFilter(e.target.value)} className="w-full rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data">
                  {['all', 'credentialed', 'evidenced', 'corroborated_claim', 'unverified_claim', 'missing_required'].map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </label>
              <label className="space-y-1 sm:col-span-2">
                <span className="bb-label-caps">Search & Highlight Nodes</span>
                <input value={graphSearch} onChange={(e) => setGraphSearch(e.target.value)} placeholder="Filter skill ID, receipt, artifact, claim..." className="w-full rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1 text-xs" />
              </label>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              <div className="lg:col-span-2 bb-dossier-card p-3 overflow-x-auto">
                {viewMode === 'graph' ? (
                  <div className="space-y-2">
                    <div className="flex gap-2 text-[11px] font-data text-[var(--bb-ink-muted)]">
                      <button type="button" onClick={() => setPanX((p) => p - 40)} className="underline cursor-pointer">Pan Left</button>
                      <button type="button" onClick={() => setPanX((p) => p + 40)} className="underline cursor-pointer">Pan Right</button>
                      <span>Zoom: {Math.round(zoom * 100)}% · Nodes: {filteredNodes.length}</span>
                    </div>
                    <svg role="img" aria-label="Beyond Binary Proof Graph Network" viewBox={`${panX} 0 1020 380`} className="w-full h-80 border border-[var(--bb-border)] rounded bg-[var(--bb-surface)]">
                      <g transform={`scale(${zoom})`}>
                        {(graphData.edges || []).map((e, idx) => {
                          const p1 = nodePositions[e.source]
                          const p2 = nodePositions[e.target]
                          if (!p1 || !p2) return null
                          const highlighted = selectedNodeId && (e.source === selectedNodeId || e.target === selectedNodeId)
                          return (
                            <line
                              key={idx}
                              x1={p1.x + 55}
                              y1={p1.y + 14}
                              x2={p2.x}
                              y2={p2.y + 14}
                              stroke={highlighted ? 'var(--bb-cobalt)' : 'var(--bb-border-strong)'}
                              strokeWidth={highlighted ? 2.2 : 1}
                              opacity={highlighted ? 1 : 0.55}
                            />
                          )
                        })}
                        {filteredNodes.map((n) => {
                          const p = nodePositions[n.id]
                          if (!p) return null
                          const isSel = selectedNodeId === n.id
                          return (
                            <g
                              key={n.id}
                              tabIndex={0}
                              role="button"
                              aria-label={`Select node ${n.label}`}
                              onClick={() => setSelectedNodeId(n.id)}
                              onKeyDown={(ev) => (ev.key === 'Enter' || ev.key === ' ') && setSelectedNodeId(n.id)}
                              className="cursor-pointer focus:outline-none"
                            >
                              <rect
                                x={p.x}
                                y={p.y}
                                width="122"
                                height="28"
                                rx="4"
                                fill={isSel ? 'var(--bb-cobalt)' : 'var(--bb-surface-elevated)'}
                                stroke={isSel ? 'var(--bb-cobalt)' : 'var(--bb-border-strong)'}
                                strokeWidth={isSel ? 2 : 1}
                              />
                              <text x={p.x + 6} y={p.y + 17} fontSize="10" fill={isSel ? '#ffffff' : 'currentColor'}>
                                {String(n.label || n.id).slice(0, 18)}
                              </text>
                            </g>
                          )
                        })}
                      </g>
                    </svg>
                  </div>
                ) : (
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-[var(--bb-border)] font-data text-[10px] uppercase">
                        <th className="py-1.5 px-2">Node</th>
                        <th className="py-1.5 px-2">Type</th>
                        <th className="py-1.5 px-2">Status</th>
                        <th className="py-1.5 px-2">Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredNodes.map((n) => (
                        <tr key={n.id} className="border-b border-[var(--bb-border)]">
                          <td className="py-1.5 px-2 font-medium">{n.label}</td>
                          <td className="py-1.5 px-2 font-data">{n.node_type}</td>
                          <td className="py-1.5 px-2 font-data">{n.proof_state || n.status || 'linked'}</td>
                          <td className="py-1.5 px-2">
                            <button type="button" onClick={() => setSelectedNodeId(n.id)} className="text-[var(--bb-cobalt-text)] underline cursor-pointer">
                              Inspect
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>

              {/* Selected Node Evidence Inspector */}
              <div aria-live="polite" className="bb-dossier-card p-4 space-y-2 text-xs">
                <div className="bb-label-caps">Selected Node Provenance Inspector</div>
                {selectedNode ? (
                  <div className="space-y-2">
                    <div className="font-editorial text-lg font-semibold">{selectedNode.label}</div>
                    <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">
                      ID: {selectedNode.id} · Type: {selectedNode.node_type}
                    </div>
                    {selectedNode.level_explanation && (
                      <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2">
                        <strong>Why Assigned:</strong> {selectedNode.level_explanation}
                      </div>
                    )}
                    {selectedNode.skill_id && graphData.provenance_paths?.[selectedNode.skill_id] && (
                      <div className="font-data text-[10px]">
                        <strong>DFS Provenance Chain:</strong><br />
                        {graphData.provenance_paths[selectedNode.skill_id].join(' → ')}
                      </div>
                    )}
                    {graphData.neighborhoods?.[selectedNode.id] && (
                      <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">
                        <strong>BFS 2-Hop Connected Nodes ({graphData.neighborhoods[selectedNode.id].length}):</strong>{' '}
                        {graphData.neighborhoods[selectedNode.id].slice(0, 6).map((x) => x.node_id).join(', ')}
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-[var(--bb-ink-muted)]">Select any node on the graph or table to trace provenance.</p>
                )}
              </div>
            </div>

            {/* Skill Cards Strip */}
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
                    <div className="text-xs text-[var(--bb-amber-ink)]">Prereq blockers: {node.missing_prerequisites.join(', ')}</div>
                  )}
                </div>
              ))}
            </div>

            {(graphData.blockers?.length > 0 || graphData.duplicate_or_conflicting_claims?.length > 0) && (
              <div className="bb-dossier-card p-4 bg-[var(--bb-surface-elevated)] space-y-2">
                <div className="bb-label-caps inline-flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 text-[var(--bb-amber)]" aria-hidden="true" />
                  DFS Prerequisite Blockers & Duplicate/Conflicting Claim Alerts
                </div>
                <ul className="space-y-1 text-xs">
                  {(graphData.blockers || []).map((b) => (
                    <li key={b.skill_id}><strong>{b.skill_name} ({b.skill_id})</strong>: {b.reasons.join(' ')}</li>
                  ))}
                  {(graphData.duplicate_or_conflicting_claims || []).map((c, idx) => (
                    <li key={idx} className="text-[var(--bb-amber-ink)]">{c.kind}: {c.reason}</li>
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
            <p className="text-xs text-[var(--bb-ink-muted)]">
              Tracks 6 lifecycle states (`fresh`, `aging`, `stale`, `expired_credential`, `revoked_credential`, `unverified_claim`) with category-specific half-lives. Age triggers reassessment reminders without altering earned scores.
            </p>
            {(graphData.freshness_queue || []).length === 0 ? (
              <p className="text-sm text-[var(--bb-ink-muted)]">No verified skill records yet for {learnerId}. Complete an assessment to populate freshness decay tracking.</p>
            ) : (
              <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
                {graphData.freshness_queue.map((f) => (
                  <div key={f.skill_id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-medium">{f.skill_name} ({f.skill_id}) — Level {f.estimated_level}</div>
                      <div className="font-data text-xs text-[var(--bb-ink-muted)]">
                        Freshness: {Math.round(f.freshness_score * 100)}% · Status: {f.status} · Policy: {f.policy_label || `${f.half_life_days}d`} · Next due: {f.days_until_reassessment_due ?? 'N/A'}d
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

          {/* Career Readiness Simulator 2.0 */}
          <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <Sliders className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
              Career Readiness Simulator (Non-Mutating What-If)
            </h2>
            <div className="bb-dossier-card p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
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
                <label className="text-xs space-y-1">
                  <span className="bb-label-caps">Learning Strategy</span>
                  <select value={simStrategy} onChange={(e) => setSimStrategy(e.target.value)} className="w-full rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data text-xs">
                    <option value="balanced_weekly">Balanced Prerequisite</option>
                    <option value="essential_first">Essential Gaps First</option>
                    <option value="intensive_fast_track">Intensive Fast Track</option>
                  </select>
                </label>
              </div>
              <button type="button" onClick={handleSimulate} className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">
                Run What-If Readiness Simulation
              </button>

              {simResult && (
                <div className="space-y-4 pt-3 border-t border-[var(--bb-border)]">
                  <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3 font-data text-xs space-y-1">
                    <div>
                      <strong>Actual Verified Readiness ({roleId}): {simResult.data_separation?.actual_verified_readiness_pct}%</strong> vs{' '}
                      <strong>Hypothetical Simulated Readiness: {simResult.data_separation?.hypothetical_simulated_readiness_pct}%</strong> · Est. {simResult.estimated_weeks_to_target_role}w ({simResult.estimated_total_hours}h)
                    </div>
                    <div className="text-[11px] text-[var(--bb-ink-muted)]">{simResult.outcome_claim_notice}</div>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
                    {simResult.role_comparisons.slice(0, 4).map((rc) => (
                      <div key={rc.role_id} className="rounded-[6px] border border-[var(--bb-border)] p-3 bg-[var(--bb-surface-elevated)]">
                        <div className="text-xs font-semibold">{rc.role_title}</div>
                        <div className="font-data text-xs mt-1">
                          Actual {rc.baseline_readiness_pct}% → Sim <strong>{rc.simulated_readiness_pct}%</strong>
                          <span className="text-[var(--bb-lime-ink)] ml-1">(+{rc.delta_pct}%)</span>
                        </div>
                        <div className="font-data text-[10px] text-[var(--bb-ink-subtle)] mt-1">
                          Essential gaps: {rc.essential_gaps?.length || 0} · Optional: {rc.optional_gaps?.length || 0}
                        </div>
                      </div>
                    ))}
                  </div>
                  {simResult.strategy_comparison?.length > 0 && (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
                      {simResult.strategy_comparison.map((sc) => (
                        <div key={sc.strategy} className="rounded border border-[var(--bb-border)] p-2.5">
                          <div className="font-semibold">{sc.label} (~{sc.estimated_weeks}w @ {sc.weekly_hours}h/wk)</div>
                          <div className="text-[11px] text-[var(--bb-ink-muted)]">{sc.focus}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </section>

          {/* Evidence Receipts 2.0 Ledger & Comparison */}
          <section className="space-y-3 border-t border-[var(--bb-border)] pt-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-[var(--bb-lime-ink)]" aria-hidden="true" />
                SHA-256 Evidence Receipts ({receipts.length})
              </h2>
              {compareIds.length >= 2 && (
                <button type="button" onClick={handleCompareReceipts} className="bb-btn-cobalt px-3 py-1.5 text-xs inline-flex items-center gap-1 cursor-pointer">
                  <Scale className="h-3.5 w-3.5" aria-hidden="true" /> Compare Selected ({compareIds.length})
                </button>
              )}
            </div>

            {compareResult && (
              <div className="bb-dossier-card p-3 text-xs font-data space-y-1 bg-[var(--bb-surface-attention)]">
                <div><strong>Receipt Comparison:</strong> Level delta {compareResult.comparison.proficiency_delta} · Confidence delta {compareResult.comparison.confidence_delta} · Both Integrity Valid: {String(compareResult.comparison.both_integrity_valid)}</div>
              </div>
            )}

            {receipts.length === 0 ? (
              <p className="text-sm text-[var(--bb-ink-muted)]">No Evidence Receipts yet for {learnerId}.</p>
            ) : (
              <div className="space-y-3">
                {receipts.map((rc) => (
                  <div key={rc.receipt_id} className="bb-dossier-card p-4 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="space-y-1">
                        <label className="inline-flex items-center gap-2 font-data text-xs font-semibold">
                          <input
                            type="checkbox"
                            checked={compareIds.includes(rc.receipt_id)}
                            onChange={(e) => setCompareIds((prev) => e.target.checked ? [...prev, rc.receipt_id].slice(-2) : prev.filter((x) => x !== rc.receipt_id))}
                          />
                          {rc.receipt_id} · {rc.source_type} · {rc.skill_id || 'General'} · Level {rc.proficiency_level} · Review: {rc.human_review_status || 'not_reviewed'}
                        </label>
                        <div className="text-xs text-[var(--bb-ink-muted)]">{rc.explanation}</div>
                        <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
                          Hash: {rc.evidence_hash.slice(0, 24)}… · Source: {rc.evaluation_source} · 95% CI: [{rc.confidence_interval?.low}, {rc.confidence_interval?.high}]
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        {verifiedMap[rc.receipt_id] && (
                          <span className={`font-data text-xs ${verifiedMap[rc.receipt_id].integrity_valid ? 'text-[var(--bb-lime-ink)]' : 'text-[var(--bb-crimson)]'}`}>
                            {verifiedMap[rc.receipt_id].integrity_valid ? 'TAMPER-FREE' : 'MISMATCH'}
                          </span>
                        )}
                        <button type="button" onClick={() => handleVerifyReceipt(rc.receipt_id)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                          Verify Receipt Hash
                        </button>
                        <button type="button" onClick={() => handleDownloadReceipt(rc)} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                          <Download className="h-3 w-3" /> JSON
                        </button>
                        <button type="button" onClick={() => setActiveFeedbackRcp(rc.receipt_id)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                          Feedback / Dispute
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {activeFeedbackRcp && (
              <form onSubmit={handleSubmitReceiptFeedback} className="bb-dossier-card p-4 space-y-2 text-xs bg-[var(--bb-surface-elevated)]">
                <div className="bb-label-caps">Immutable Receipt Feedback for {activeFeedbackRcp}</div>
                <div className="flex flex-wrap gap-2">
                  <select value={feedbackState} onChange={(e) => setFeedbackState(e.target.value)} className="rounded border border-[var(--bb-border)] px-2 py-1 font-data">
                    <option value="note">Feedback Note</option>
                    <option value="disputed">Dispute Evidence</option>
                  </select>
                  <input value={feedbackComment} onChange={(e) => setFeedbackComment(e.target.value)} placeholder="Explain concern or note..." className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1" required />
                  <button type="submit" className="bb-btn-cobalt px-3 py-1 cursor-pointer">Submit</button>
                  <button type="button" onClick={() => setActiveFeedbackRcp(null)} className="bb-btn-titanium px-3 py-1 cursor-pointer">Cancel</button>
                </div>
              </form>
            )}
          </section>
        </>
      )}

      <ExplodedProofAssembly />
      <ExtendedInnovationsPanel learnerId={learnerId} targetRoleId={roleId} />
    </div>
  )
}
