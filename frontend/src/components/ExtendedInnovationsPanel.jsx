import { useState } from 'react'
import { api } from '../services/api'

const TOOLS = [
  { id: 'digital_twin', label: 'Skill Digital Twin' },
  { id: 'path_optimizer', label: 'Career Path Optimizer' },
  { id: 'transfer_map', label: 'Skill Transfer Map' },
  { id: 'mistake_library', label: 'Mistake Library' },
  { id: 'confidence_proof', label: 'Confidence-Aware Proof' },
  { id: 'explain_ranking', label: 'Explain My Ranking' },
  { id: 'freshness_forecast', label: 'Freshness Forecast (30/60/90d)' },
  { id: 'resolve_conflicts', label: 'Conflict Resolver' },
  { id: 'fairness_lab', label: 'Fairness Evaluation Lab' },
]

export function ExtendedInnovationsPanel({ learnerId = 'L050', targetRoleId = 'J01' }) {
  const [activeTool, setActiveTool] = useState('')
  const [output, setOutput] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const runTool = async (id) => {
    setActiveTool(id)
    setLoading(true)
    setError(null)
    try {
      let res
      if (id === 'digital_twin') res = await api.digitalTwin(learnerId)
      else if (id === 'path_optimizer') res = await api.careerPathOptimizer({ learner_id: learnerId, target_role_id: targetRoleId })
      else if (id === 'transfer_map') res = await api.skillTransferMap(learnerId)
      else if (id === 'mistake_library') res = await api.mistakeLibrary(learnerId)
      else if (id === 'confidence_proof') res = await api.confidenceProof(learnerId)
      else if (id === 'explain_ranking') res = await api.explainRanking(learnerId, targetRoleId)
      else if (id === 'freshness_forecast') res = await api.freshnessForecast(learnerId)
      else if (id === 'resolve_conflicts') res = await api.resolveProofConflicts(learnerId)
      else res = await api.fairnessEvalLab()
      setOutput(res.data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="bb-dossier-card p-5 space-y-4">
      <div>
        <div className="bb-label-caps">Phase 6.5C · Extended Intelligence & Fairness Suite</div>
        <h2 className="font-editorial text-2xl font-semibold">Digital Twin, Transfer Map, Confidence & Fairness Lab</h2>
      </div>
      <div className="flex flex-wrap gap-2">
        {TOOLS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => void runTool(t.id)}
            className={`px-3 py-1.5 text-xs rounded cursor-pointer ${activeTool === t.id ? 'bb-btn-cobalt' : 'bb-btn-titanium'}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {loading && <div className="font-data text-xs text-[var(--bb-ink-muted)]">Computing intelligence view…</div>}
      {error && <div role="alert" className="text-xs text-[var(--bb-coral)]">{error}</div>}
      {output && !loading && (
        <pre className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3 font-data text-[11px] max-h-64 overflow-auto">
          {JSON.stringify(output, null, 2)}
        </pre>
      )}
    </section>
  )
}
