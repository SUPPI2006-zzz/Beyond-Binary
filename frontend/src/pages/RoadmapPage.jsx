import { useState } from 'react'
import { Check, RefreshCw, ExternalLink } from 'lucide-react'
import { api } from '../services/api'
import { ProgressButton, PillIndicator } from '../components/MotionPrimitives'
import { useMotionMode } from '../context/MotionContext'
import { motion } from 'motion/react'

export default function RoadmapPage() {
  const { mode, config } = useMotionMode()
  const [learnerId, setLearnerId] = useState('L030')
  const [roleId, setRoleId] = useState('J01')
  const [weeklyHours, setWeeklyHours] = useState(4)
  const [language, setLanguage] = useState('en')
  const [roadmap, setRoadmap] = useState(null)
  const [state, setState] = useState('idle')
  const [error, setError] = useState(null)

  const handleGenerate = async () => {
    setState('loading')
    setError(null)
    try {
      const res = await api.roadmapGenerate({
        learner_id: learnerId,
        role_id: roleId,
        weekly_hours: Number(weeklyHours),
        language,
      })
      setRoadmap(res.data)
      setState('idle')
    } catch (err) {
      setError(err.message)
      setState('error')
    }
  }

  const handleToggleComplete = async (act) => {
    if (!roadmap) return
    try {
      await api.roadmapProgress(roadmap.roadmap_id, {
        learner_id: learnerId,
        activity_id: act.activity_id,
        status: 'completed',
      })
      setRoadmap((prev) => ({
        ...prev,
        weeks: prev.weeks.map((w) => ({
          ...w,
          activities: w.activities.map((a) =>
            a.activity_id === act.activity_id ? { ...a, status: 'completed' } : a,
          ),
        })),
      }))
    } catch (err) {
      setError(err.message)
    }
  }

  const handleRecalculate = async () => {
    if (!roadmap) return
    setState('loading')
    try {
      const res = await api.roadmapRecalculate(roadmap.roadmap_id, {
        learner_id: learnerId,
        weekly_hours: Number(weeklyHours),
        language,
      })
      setRoadmap(res.data)
      setState('idle')
    } catch (err) {
      setError(err.message)
      setState('error')
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6">
        <div className="bb-label-caps">Section 04 · Prerequisite-Aware Planner</div>
        <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Learning Roadmap</h1>
        <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
          Generated using Kahn&apos;s topological sort, priority-queue skill ordering, and greedy weekly time-budget scheduling. Organizer resources are clearly labeled fictional demos.
        </p>
      </div>

      {/* Controls */}
      <div className="grid grid-cols-1 sm:grid-cols-5 gap-4 items-end border-b border-[var(--bb-border)] pb-6">
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Learner</span>
          <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['L030', 'L050', 'L016', 'L001', 'L002'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Role</span>
          <select value={roleId} onChange={(e) => setRoleId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['J01', 'J02', 'J03', 'J04', 'J05', 'J06', 'J07', 'J08'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Hours / week</span>
          <input
            type="number"
            min={1}
            max={60}
            value={weeklyHours}
            onChange={(e) => setWeeklyHours(e.target.value)}
            className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs"
          />
        </label>
        <div>
          <span className="bb-label-caps block mb-1">Language</span>
          <div className="inline-flex rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 bg-[var(--bb-surface-elevated)]">
            {[['en', 'EN'], ['kn', 'KN'], ['hi', 'HI']].map(([c, lbl]) => (
              <button key={c} type="button" onClick={() => setLanguage(c)} className={`relative px-3 py-1 text-xs cursor-pointer ${language === c ? 'text-white font-medium' : 'text-[var(--bb-ink)]'}`}>
                {language === c && <PillIndicator layoutId="rm-lang-pill" />}
                <span className="relative z-10 font-data">{lbl}</span>
              </button>
            ))}
          </div>
        </div>
        <ProgressButton state={state === 'loading' ? 'loading' : 'idle'} onClick={handleGenerate}>
          Generate roadmap
        </ProgressButton>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

      {roadmap && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--bb-border)] pb-4">
            <div className="font-data text-xs space-x-3">
              <span><strong>ID:</strong> {roadmap.roadmap_id}</span>
              <span><strong>v{roadmap.version}</strong></span>
              <span><strong>{roadmap.total_weeks}</strong> weeks</span>
              <span><strong>{roadmap.total_estimated_minutes}</strong> mins total</span>
            </div>
            <button
              type="button"
              onClick={handleRecalculate}
              className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-border-strong)] px-3 py-1.5 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Recalculate remaining</span>
            </button>
          </div>

          {/* Prerequisite sequence strip */}
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <span className="bb-label-caps mr-2">Ordered Sequence:</span>
            {(roadmap.ordered_skills || []).map((sid, idx) => (
              <span key={sid} className="inline-flex items-center gap-1 font-data px-2 py-0.5 border border-[var(--bb-border-strong)] bg-[var(--bb-surface)]">
                {idx > 0 && <span className="text-[var(--bb-ink-subtle)]">→</span>}
                {sid}
              </span>
            ))}
          </div>

          {/* Week-by-week timeline */}
          <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
            {(roadmap.weeks || []).map((w) => (
              <motion.section
                key={`w-${roadmap.version}-${w.week}`}
                layout={mode !== 'lite'}
                initial={mode === 'lite' ? false : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: config.durationBase }}
                className="py-5 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-editorial text-2xl font-semibold">
                    Week {String(w.week).padStart(2, '0')}
                  </h2>
                  <span className="font-data text-xs text-[var(--bb-ink-muted)]">
                    {w.estimated_minutes} / {roadmap.weekly_budget_minutes} mins
                  </span>
                </div>
                <div className="space-y-2">
                  {(w.activities || []).map((act) => {
                    const done = act.status === 'completed'
                    return (
                      <div
                        key={act.activity_id}
                        className={`rounded-[4px] border p-3 ${done ? 'border-[var(--bb-emerald)] bg-[var(--bb-surface)]' : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)]'}`}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <div className="text-sm font-medium">{act.title}</div>
                            <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
                              {act.activity_id} · {act.estimated_minutes} mins
                            </div>
                          </div>
                          <button
                            type="button"
                            disabled={done}
                            onClick={() => handleToggleComplete(act)}
                            className={`inline-flex items-center gap-1 rounded-[4px] px-2.5 py-1 text-xs font-medium cursor-pointer border ${done ? 'border-[var(--bb-emerald)] text-[var(--bb-emerald-ink)] cursor-default' : 'border-[var(--bb-border-strong)] hover:bg-[var(--bb-surface)]'}`}
                          >
                            <Check className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>{done ? 'Completed' : 'Mark complete'}</span>
                          </button>
                        </div>
                        {(act.resources || []).length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-2 text-[11px]">
                            {act.resources.map((r) => (
                              <span key={r.id} className="inline-flex items-center gap-1 border border-[var(--bb-border)] px-2 py-0.5 bg-[var(--bb-bg)]">
                                <span>{r.title} ({r.language})</span>
                                {r.is_fictional_demo ? (
                                  <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">[Demo]</span>
                                ) : r.url ? (
                                  <a href={r.url} target="_blank" rel="noreferrer" className="text-[var(--bb-violet)] inline-flex items-center">
                                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                                  </a>
                                ) : null}
                              </span>
                            ))}
                          </div>
                        )}
                        {act.fallback_activity && (
                          <div className="mt-2 text-xs text-[var(--bb-ink-muted)]">{act.fallback_activity}</div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </motion.section>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
