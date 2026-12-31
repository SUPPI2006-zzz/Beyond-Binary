import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Code2, RotateCcw, ShieldCheck, CalendarClock, History, Sparkles } from 'lucide-react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton, PillIndicator } from '../components/MotionPrimitives'
import { useMotionMode } from '../context/MotionContext'
import { useLowBandwidth } from '../context/LowBandwidthContext'
import { motion } from 'motion/react'

const SIMULATION_DOMAINS = [
  ['', 'All Domains (TF-IDF Ranked)'],
  ['software_development', 'Software Development (Debug API)'],
  ['data_science', 'Data Science (Dataset Cleaning)'],
  ['cybersecurity', 'Cybersecurity (Log Incident Training)'],
  ['finance', 'Finance (Ledger Reconciliation)'],
  ['electronics', 'Electronics (Circuit Fault Diagnostics)'],
  ['healthcare', 'Healthcare (Non-Clinical Triage Data)'],
  ['law', 'Law (Sample Contract Clauses)'],
  ['ui_ux', 'UI/UX (Usability & WCAG Audit)'],
  ['project_management', 'Project Management (Critical Path)'],
]

export default function AssessmentPage() {
  const { mode, config } = useMotionMode()
  const { isOnline, lowBandwidth, enqueueOfflineAction } = useLowBandwidth()
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId, setRoleId] = useState('J01')
  const [assessMode, setAssessMode] = useState('quick')
  const [language, setLanguage] = useState('en')
  const [variantSeed, setVariantSeed] = useState('bb-2026-v1')
  const [domainFilter, setDomainFilter] = useState('')
  const [fontScale, setFontScale] = useState('base')

  const [accProfile, setAccProfile] = useState(null)
  const [schedulePreview, setSchedulePreview] = useState(null)
  const [attemptHistory, setAttemptHistory] = useState([])

  const [session, setSession] = useState(null)
  const [challenge, setChallenge] = useState(null)
  const [responseText, setResponseText] = useState('')
  const [selectedOptions, setSelectedOptions] = useState([])
  const [history, setHistory] = useState([])
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)

  // Multi-language Coding Playground state
  const [codingCatalog, setCodingCatalog] = useState({ languages: {}, problems: [] })
  const [codeLang, setCodeLang] = useState('python')
  const [selectedProbId, setSelectedProbId] = useState('PROB-PY-EVEN')
  const [codeText, setCodeText] = useState('')
  const [astPreview, setAstPreview] = useState(null)

  // Privacy-aware opt-in integrity & appeals state
  const [integrityConsent, setIntegrityConsent] = useState(false)
  const [integrityNotice, setIntegrityNotice] = useState(null)
  const [flags, setFlags] = useState([])
  const [appeals, setAppeals] = useState([])
  const [appealReason, setAppealReason] = useState('')
  const [appealMsg, setAppealMsg] = useState(null)

  useEffect(() => {
    let active = true
    api.codingProblems()
      .then((res) => {
        if (!active) return
        const data = res.data || { languages: {}, problems: [] }
        setCodingCatalog(data)
        const first = (data.problems || [])[0]
        if (first) {
          setSelectedProbId(first.problem_id)
          setCodeLang(first.language)
          const saved = window.localStorage?.getItem(`bb_code_autosave_${first.problem_id}`)
          setCodeText(saved || first.starter_code || '')
        }
      })
      .catch(() => {})
    return () => { active = false }
  }, [])

  useEffect(() => {
    let active = true
    Promise.all([
      api.getAccessibility(learnerId).catch(() => ({ data: null })),
      api.assessmentHistory(learnerId).catch(() => ({ data: [] })),
      api.listAppeals(learnerId).catch(() => ({ data: [] })),
    ]).then(([accRes, histRes, appRes]) => {
      if (!active) return
      if (accRes?.data) setAccProfile(accRes.data)
      setAttemptHistory(Array.isArray(histRes?.data) ? histRes.data : [])
      setAppeals(Array.isArray(appRes?.data) ? appRes.data : [])
    })
    return () => { active = false }
  }, [learnerId])

  // Consent-gated passive visibility monitor (never alters proficiency scores)
  useEffect(() => {
    if (!integrityConsent || !session || session.status !== 'active') return
    const onVis = () => {
      if (document.visibilityState === 'hidden') {
        api.logIntegrityEvent({
          learner_id: learnerId,
          session_id: session.session_id,
          event_type: 'focus_loss',
          consent_granted: true,
          details: { source: 'page_visibility', low_bandwidth: lowBandwidth },
        })
          .then(() => setIntegrityNotice('Focus event logged transparently (no score penalty).'))
          .catch(() => {})
      }
    }
    document.addEventListener('visibilitychange', onVis)
    return () => document.removeEventListener('visibilitychange', onVis)
  }, [integrityConsent, session, learnerId, lowBandwidth])

  // Local autosave for active coding playground
  useEffect(() => {
    if (!selectedProbId || !codeText) return
    try {
      window.localStorage?.setItem(`bb_code_autosave_${selectedProbId}`, codeText)
    } catch {
      // Ignore storage quota issues
    }
  }, [selectedProbId, codeText])

  const activeProblem = (codingCatalog.problems || []).find((p) => p.problem_id === selectedProbId) || null
  const fontSizeClass = fontScale === 'lg' ? 'text-base' : fontScale === 'md' ? 'text-sm' : 'text-xs'

  const handleSelectProblem = (probId) => {
    setSelectedProbId(probId)
    const prob = (codingCatalog.problems || []).find((p) => p.problem_id === probId)
    if (prob) {
      setCodeLang(prob.language)
      const saved = window.localStorage?.getItem(`bb_code_autosave_${prob.problem_id}`)
      setCodeText(saved || prob.starter_code || '')
      setAstPreview(null)
    }
  }

  const handleResetCode = () => {
    if (!activeProblem) return
    setCodeText(activeProblem.starter_code || '')
    setAstPreview(null)
  }

  const handlePreviewSchedule = async () => {
    setError(null)
    try {
      const res = await api.schedulePreview({ learner_id: learnerId, role_id: roleId, time_budget_minutes: 25 })
      setSchedulePreview(res.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleStart = async () => {
    setStatus('loading')
    setError(null)
    try {
      const res = await api.startAssessment({
        learner_id: learnerId,
        role_id: roleId,
        mode: assessMode,
        language,
        variant_seed: variantSeed.trim() || undefined,
        domain: assessMode === 'role_simulation' && domainFilter ? domainFilter : undefined,
      })
      setSession(res.data)
      setChallenge(res.data.next_challenge)
      setHistory([])
      setResponseText('')
      setSelectedOptions([])
      if (res.data.schedule_preview) setSchedulePreview(res.data.schedule_preview)
      if (res.data.accessibility_profile) setAccProfile(res.data.accessibility_profile)
      setStatus('idle')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }

  const handleSaveDraft = async () => {
    if (!session || !challenge) return
    if (!isOnline) {
      enqueueOfflineAction({ type: 'assessment_draft', sessionId: session.session_id, itemId: challenge.item_id, response: responseText })
      setError('Offline: draft queued locally for sync.')
      return
    }
    try {
      await api.submitAssessment(session.session_id, {
        learner_id: learnerId,
        item_id: challenge.item_id,
        response: responseText,
        save_draft: true,
      })
      setIntegrityNotice('Draft saved on server.')
    } catch (err) {
      setError(err.message)
    }
  }

  const handlePlaygroundAstCheck = async () => {
    if (!codeText.trim()) return
    setError(null)
    try {
      const res = await api.staticCodingAnalysis({
        code: codeText,
        language: codeLang,
        problem_id: selectedProbId,
      })
      setAstPreview(res.data?.analysis || null)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleAnswerAstCheck = async () => {
    if (!responseText.trim()) return
    try {
      const res = await api.staticCodingAnalysis({ code: responseText, language: codeLang })
      setAstPreview(res.data?.analysis || null)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleToggleOption = (key, isMulti) => {
    if (!isMulti) {
      setSelectedOptions([key])
      setResponseText(key)
      return
    }
    setSelectedOptions((prev) => {
      const next = prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key].sort()
      setResponseText(next.join(', '))
      return next
    })
  }

  const handleLoadFlags = async () => {
    try {
      const [fl, ap] = await Promise.all([api.listIntegrityFlags(learnerId), api.listAppeals(learnerId)])
      setFlags(fl.data || [])
      setAppeals(ap.data || [])
    } catch (err) {
      setError(err.message)
    }
  }

  const handleAppeal = async (flagId) => {
    if (!appealReason.trim()) return
    try {
      const res = await api.submitAppeal({ learner_id: learnerId, flag_id: flagId, reason: appealReason })
      setAppealMsg(`Appeal ${res.data.appeal_id} submitted for human review.`)
      setAppealReason('')
      await handleLoadFlags()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!session || !challenge || !responseText.trim()) return
    setStatus('loading')
    setError(null)
    try {
      const res = await api.submitAssessment(session.session_id, {
        learner_id: learnerId,
        item_id: challenge.item_id,
        language,
        response: responseText,
      })
      const entry = {
        ordinal: challenge.ordinal,
        item_id: challenge.item_id,
        skill_id: challenge.skill_id,
        difficulty: challenge.difficulty,
        receipt_id: res.data.receipt_id,
        confidence_interval: res.data.confidence_interval,
        evaluation: res.data.evaluation,
        adaptation: res.data.adaptation,
        skillProfile: res.data.skill_profile_update,
      }
      setHistory((prev) => [...prev, entry])
      setResponseText('')
      setSelectedOptions([])
      if (res.data.complete || !res.data.next_challenge) {
        setChallenge(null)
        setSession((prev) => ({ ...prev, status: 'completed' }))
        api.assessmentHistory(learnerId).then((r) => setAttemptHistory(r.data || [])).catch(() => {})
      } else {
        setChallenge(res.data.next_challenge)
      }
      setStatus('idle')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Section 03 · Adaptive Multilingual Engine & Integrity</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Adaptive Assessment</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            Prerequisite-aware adaptive evaluations, reproducible variants, 9 real-world domain simulations, multi-language static coding checks, and consent-based integrity appeals.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 font-data text-[11px]">
          <Link to="/proof-graph" className="rounded-[4px] border border-[var(--bb-border)] px-2.5 py-1 text-[var(--bb-cobalt-text)] no-underline hover:bg-[var(--bb-surface)]">Proof Graph →</Link>
          <Link to="/passport" className="rounded-[4px] border border-[var(--bb-border)] px-2.5 py-1 text-[var(--bb-cobalt-text)] no-underline hover:bg-[var(--bb-surface)]">Passport →</Link>
          <Link to="/privacy" className="rounded-[4px] border border-[var(--bb-border)] px-2.5 py-1 text-[var(--bb-cobalt-text)] no-underline hover:bg-[var(--bb-surface)]">Accommodations →</Link>
        </div>
      </div>

      {/* Accessibility Bar (non-punitive) */}
      <div className="rounded-[6px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[var(--bb-emerald-ink)]" aria-hidden="true" />
          <span className="font-semibold">Accessibility Engine:</span>
          <span className="font-data text-[11px] text-[var(--bb-ink-muted)]">
            Timer {accProfile?.time_multiplier ?? 1.0}x · {accProfile?.screen_reader_mode ? 'Screen-Reader Chunks On' : 'Standard Layout'} · {lowBandwidth ? 'Low-Bandwidth Text Mode' : 'Full Mode'}
          </span>
        </div>
        <div className="flex items-center gap-2 font-data text-[11px]">
          <span>Text Size:</span>
          {[['sm', 'S'], ['md', 'M'], ['lg', 'L']].map(([k, lbl]) => (
            <button
              key={k}
              type="button"
              onClick={() => setFontScale(k)}
              aria-label={`Font size ${lbl}`}
              className={`px-2 py-0.5 rounded border cursor-pointer ${fontScale === k ? 'border-[var(--bb-cobalt)] bg-[var(--bb-surface-elevated)] font-semibold' : 'border-[var(--bb-border)]'}`}
            >
              {lbl}
            </button>
          ))}
        </div>
      </div>

      {/* Controls */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end border-b border-[var(--bb-border)] pb-6">
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Learner</span>
          <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['L050', 'L030', 'L016', 'L002', 'L005'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Target Role</span>
          <select value={roleId} onChange={(e) => setRoleId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['J01', 'J02', 'J03', 'J04', 'J05', 'J06', 'J07', 'J08'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Variant Seed</span>
          <input aria-label="Variant seed" value={variantSeed} onChange={(e) => setVariantSeed(e.target.value)} placeholder="optional seed" className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs" />
        </label>
        <div>
          <span className="bb-label-caps block mb-1">Language</span>
          <div className="inline-flex rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 bg-[var(--bb-surface-elevated)]">
            {[['en', 'EN'], ['kn', 'ಕನ್ನಡ'], ['hi', 'हिन्दी']].map(([code, lbl]) => (
              <button
                key={code}
                type="button"
                onClick={() => setLanguage(code)}
                className={`relative px-2.5 py-1 text-xs font-medium cursor-pointer ${
                  language === code ? 'text-white' : 'text-[var(--bb-ink)]'
                }`}
              >
                {language === code && <PillIndicator layoutId="assess-lang-pill" />}
                <span className="relative z-10">{lbl}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="flex gap-2">
          <ProgressButton state={status === 'loading' && !challenge ? 'loading' : 'idle'} onClick={handleStart} className="w-full">
            Start {assessMode.replaceAll('_', ' ')}
          </ProgressButton>
        </div>
      </div>

      {/* Mode pills & Domain Simulation Selector */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="bb-label-caps mr-1">Mode:</span>
          {['quick', 'standard', 'deep', 'targeted_reassessment', 'role_simulation', 'coding_round'].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setAssessMode(m)}
              className={`relative px-3 py-1 rounded-[4px] font-data cursor-pointer border border-[var(--bb-border)] ${
                assessMode === m ? 'text-white' : 'text-[var(--bb-ink)]'
              }`}
            >
              {assessMode === m && <PillIndicator layoutId="assess-mode-pill" />}
              <span className="relative z-10 uppercase">{m.replaceAll('_', ' ')}</span>
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {assessMode === 'role_simulation' && (
            <select aria-label="Simulation domain" value={domainFilter} onChange={(e) => setDomainFilter(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data text-xs">
              {SIMULATION_DOMAINS.map(([val, lbl]) => <option key={val} value={val}>{lbl}</option>)}
            </select>
          )}
          <button type="button" onClick={handlePreviewSchedule} className="bb-btn-titanium inline-flex items-center gap-1 px-2.5 py-1.5 text-xs cursor-pointer">
            <CalendarClock className="h-3.5 w-3.5" aria-hidden="true" /> Preview Greedy Schedule
          </button>
        </div>
      </div>

      {schedulePreview && (
        <div className="rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 text-xs space-y-1.5">
          <div className="bb-label-caps">
            Prerequisite-Aware Greedy Schedule ({schedulePreview.scheduled_minutes} / {schedulePreview.time_budget_minutes} min)
          </div>
          <div className="flex flex-wrap gap-2 font-data text-[11px]">
            {(schedulePreview.items || []).map((it) => (
              <span key={`${it.skill_id}-${it.challenge_id}`} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-0.5">
                #{it.prerequisite_order_rank} {it.skill_id} · {it.challenge_id} ({it.estimated_minutes}m)
              </span>
            ))}
          </div>
        </div>
      )}

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}
      {integrityNotice && <div className="rounded-[4px] border border-[var(--bb-cobalt)] bg-[var(--bb-surface)] p-2.5 font-data text-xs">{integrityNotice}</div>}

      {/* Adaptive Difficulty Path */}
      {history.length > 0 && (
        <section aria-label="Adaptive difficulty progression" className="border border-[var(--bb-border)] rounded-[4px] bg-[var(--bb-surface)] p-4">
          <div className="bb-label-caps mb-3">Adaptive Difficulty Path</div>
          <div className="flex flex-wrap items-center gap-2">
            {history.map((h) => (
              <motion.div
                key={h.item_id}
                initial={mode === 'lite' ? false : { opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: config.durationBase }}
                className="border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] rounded-[4px] px-3 py-2 text-xs"
              >
                <div className="font-data font-semibold">#{h.ordinal} {h.skill_id} · Score {h.evaluation.score}/4 ({h.evaluation.overall_score_pct ?? h.evaluation.score * 25}%)</div>
                <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">diff {h.difficulty} → next {h.adaptation.new_target_difficulty}</div>
                <div className="text-[11px] text-[var(--bb-ink-muted)] mt-0.5">{h.adaptation.reason.replaceAll('_', ' ')}</div>
              </motion.div>
            ))}
          </div>
        </section>
      )}

      {/* Active Challenge */}
      {challenge && (
        <form onSubmit={handleSubmit} className="bb-dossier-card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--bb-border)] pb-3">
            <span className="font-data text-xs">
              Challenge #{challenge.ordinal} · {challenge.item_id} · {challenge.skill_id} · {challenge.question_format || challenge.challenge_type}
              {challenge.domain ? ` · ${challenge.domain}` : ''}
              {challenge.variant_applied ? ` · Variant: ${challenge.variant_seed}` : ''}
            </span>
            <span className="font-data text-xs px-2 py-0.5 border border-[var(--bb-border-strong)] bg-[var(--bb-surface)]">
              Tier: {challenge.difficulty_tier} ({challenge.difficulty}) · ~{challenge.adjusted_estimated_minutes || challenge.estimated_minutes}m
            </span>
          </div>
          <pre className={`whitespace-pre-wrap font-sans leading-relaxed text-[var(--bb-ink)] ${fontSizeClass}`}>
            {challenge.prompt}
          </pre>

          {challenge.accessibility_applied?.screen_reader_steps && (
            <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 text-xs space-y-1">
              <div className="bb-label-caps">Screen-Reader Step Breakdown</div>
              <ol className="list-decimal list-inside space-y-0.5">
                {challenge.accessibility_applied.screen_reader_steps.map((st, idx) => <li key={idx}>{st}</li>)}
              </ol>
            </div>
          )}

          {Array.isArray(challenge.options) && challenge.options.length > 0 && (
            <fieldset className="space-y-1.5 rounded border border-[var(--bb-border)] p-3">
              <legend className="bb-label-caps px-1">
                {challenge.challenge_type === 'msq' ? 'Select all matching options' : 'Select one option'}
              </legend>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {challenge.options.map((opt) => {
                  const isMulti = challenge.challenge_type === 'msq'
                  const checked = selectedOptions.includes(opt.key)
                  return (
                    <label key={opt.key} className="flex items-center gap-2 rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 text-xs cursor-pointer">
                      <input
                        type={isMulti ? 'checkbox' : 'radio'}
                        name="objective-opt"
                        checked={checked}
                        onChange={() => handleToggleOption(opt.key, isMulti)}
                      />
                      <span className="font-data font-semibold">{opt.key})</span>
                      <span>{opt.text}</span>
                    </label>
                  )
                })}
              </div>
            </fieldset>
          )}

          {Array.isArray(challenge.parsons_blocks) && challenge.parsons_blocks.length > 0 && (
            <fieldset className="space-y-2 rounded border border-[var(--bb-border)] p-3">
              <legend className="bb-label-caps px-1">
                Order the code / logic blocks (Parsons Ordering)
              </legend>
              {(() => {
                const currentOrder = responseText
                  .split(',')
                  .map((s) => s.trim())
                  .filter(Boolean)
                const blockMap = Object.fromEntries(challenge.parsons_blocks.map((b) => [b.id, b]))
                const orderedIds =
                  currentOrder.length === challenge.parsons_blocks.length &&
                  currentOrder.every((id) => blockMap[id])
                    ? currentOrder
                    : challenge.parsons_blocks.map((b) => b.id)

                const moveBlock = (idx, dir) => {
                  const next = [...orderedIds]
                  const swapIdx = idx + dir
                  if (swapIdx < 0 || swapIdx >= next.length) return
                  ;[next[idx], next[swapIdx]] = [next[swapIdx], next[idx]]
                  setResponseText(next.join(','))
                }

                return (
                  <div className="space-y-1.5">
                    {orderedIds.map((id, idx) => {
                      const blk = blockMap[id]
                      return (
                        <div
                          key={id}
                          className="flex items-center justify-between gap-2 rounded border border-[var(--bb-border)] bg-[var(--bb-bg-muted)] px-2.5 py-1.5 text-xs"
                        >
                          <div className="font-data text-[var(--bb-ink)]">
                            <span className="mr-2 font-semibold text-[var(--bb-accent)]">{blk.id}</span>
                            {blk.label || blk.code || blk.text}
                          </div>
                          <div className="flex items-center gap-1 shrink-0">
                            <button
                              type="button"
                              aria-label={`Move ${blk.id} up`}
                              disabled={idx === 0}
                              onClick={() => moveBlock(idx, -1)}
                              className="rounded border border-[var(--bb-border)] px-1.5 py-0.5 text-[11px] disabled:opacity-40"
                            >
                              Up
                            </button>
                            <button
                              type="button"
                              aria-label={`Move ${blk.id} down`}
                              disabled={idx === orderedIds.length - 1}
                              onClick={() => moveBlock(idx, 1)}
                              className="rounded border border-[var(--bb-border)] px-1.5 py-0.5 text-[11px] disabled:opacity-40"
                            >
                              Down
                            </button>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )
              })()}
            </fieldset>
          )}

          {(challenge.challenge_type === 'numerical_slider' || challenge.question_format === 'numerical_slider') && (
            <div className="space-y-1.5 rounded border border-[var(--bb-border)] p-3">
              <label htmlFor={`slider-${challenge.id}`} className="flex items-center justify-between text-xs font-semibold text-[var(--bb-ink-muted)]">
                <span>Numerical Estimate Slider</span>
                <span className="font-data text-[var(--bb-accent)]">{responseText || String(challenge.slider_min ?? 0)}</span>
              </label>
              <input
                id={`slider-${challenge.id}`}
                type="range"
                min={challenge.slider_min ?? 0}
                max={challenge.slider_max ?? 100}
                step={challenge.slider_step ?? 1}
                value={responseText || String(challenge.slider_min ?? 0)}
                onChange={(e) => setResponseText(e.target.value)}
                className="w-full accent-[var(--bb-accent)]"
              />
            </div>
          )}

          <div className="text-[11px] font-data text-[var(--bb-ink-subtle)]">
            Selected because: {challenge.selection_reason.replaceAll('_', ' ')}
          </div>
          <textarea
            value={responseText}
            onChange={(e) => setResponseText(e.target.value)}
            rows={5}
            aria-label="Assessment response"
            placeholder={
              language === 'hi'
                ? 'अपना उत्तर हिन्दी या अंग्रेज़ी में लिखें…'
                : language === 'kn'
                  ? 'ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಬರೆಯಿರಿ…'
                  : 'Write your explanation, debugging steps, numeric value, or solution…'
            }
            className={`w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] p-3 ${fontSizeClass}`}
          />
          <div className="flex flex-wrap items-center gap-3">
            <ProgressButton type="submit" state={status === 'loading' ? 'loading' : 'idle'} loadingLabel="Evaluating…">
              Submit answer
            </ProgressButton>
            <button
              type="button"
              onClick={handleSaveDraft}
              className="rounded-[4px] border border-[var(--bb-border-strong)] px-3 py-2 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]"
            >
              Save draft
            </button>
            <button
              type="button"
              onClick={handleAnswerAstCheck}
              className="rounded-[4px] border border-[var(--bb-border-strong)] px-3 py-2 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]"
            >
              Static AST Check
            </button>
          </div>
        </form>
      )}

      {/* Latest Explainable Evaluation Report */}
      {history.length > 0 && (
        <div className="border-t border-[var(--bb-border)] pt-4 space-y-2">
          <div className="bb-label-caps">Latest Explainable Evaluation Report</div>
          {(() => {
            const last = history[history.length - 1]
            const ev = last.evaluation
            const isProv = ev.review_status !== 'evaluated'
            const isLowScore = Number(ev.score) <= 2
            const authSignal = ev.authenticity_signal || 'not_assessed'
            const authLabel =
              authSignal === 'likely_ai_generated'
                ? 'Likely AI-Generated Style'
                : authSignal === 'mixed_uncertain'
                  ? 'Mixed / Uncertain Style'
                  : authSignal === 'likely_human'
                    ? 'Likely Human-Written'
                    : authSignal === 'too_short'
                      ? 'Too Short to Check Style'
                      : 'Style Signal Not Assessed'
            const authColor =
              authSignal === 'likely_ai_generated'
                ? 'border-[var(--bb-coral)] text-[var(--bb-coral-ink)]'
                : authSignal === 'mixed_uncertain'
                  ? 'border-[var(--bb-amber)] text-[var(--bb-amber)]'
                  : 'border-[var(--bb-emerald)] text-[var(--bb-emerald-ink)]'
            return (
              <div className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <SplitMark
                    state={isProv ? 'provisional' : 'confirmed'}
                    showLabel
                    label={ev.grading_source === 'deterministic_exact' ? 'Deterministic Exact' : (isProv ? 'AI Heuristic Fallback' : 'AI-Assisted Evaluated')}
                  />
                  <span className="font-data text-xs">
                    Source: {ev.grading_source || ev.evaluation_method} · Lang: {(ev.feedback_language || language).toUpperCase()} · Score: {ev.score}/4 ({ev.overall_score_pct ?? ev.score * 25}%)
                  </span>
                </div>

                {ev.weighted_rubric && (
                  <div className="grid grid-cols-3 gap-2 font-data text-[11px] rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2">
                    <div>Correctness: {ev.weighted_rubric.components?.correctness}%</div>
                    <div>Problem Solving: {ev.weighted_rubric.components?.problem_solving}%</div>
                    <div>Explanation: {ev.weighted_rubric.components?.explanation}%</div>
                  </div>
                )}

                {authSignal !== 'not_assessed' && (
                  <div className={`rounded-[6px] border px-3 py-2 text-xs space-y-1 bg-[var(--bb-bg)] ${authColor}`}>
                    <div className="flex flex-wrap items-center justify-between gap-2 font-data font-semibold">
                      <span>Text Signal: {authLabel}</span>
                      {typeof ev.ai_likelihood_score === 'number' && authSignal !== 'too_short' && (
                        <span>AI-style likelihood: {Math.round(ev.ai_likelihood_score * 100)}%</span>
                      )}
                    </div>
                    <div className="text-[10px] text-[var(--bb-ink-subtle)]">
                      {ev.authenticity_note || 'Writing-style signal only — never used alone to penalize or reject a learner.'}
                    </div>
                  </div>
                )}

                <p className="text-sm text-[var(--bb-ink)]">{ev.explanation}</p>

                {isLowScore && (ev.low_score_reason || (ev.missing_understanding || []).length > 0) && (
                  <div className="rounded-[6px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 space-y-1.5 text-xs">
                    <div className="font-data font-semibold text-[var(--bb-coral-ink)] uppercase">
                      Missing Evidence & Low-Score Reason ({ev.score}/4)
                    </div>
                    {ev.low_score_reason && <p className="text-[var(--bb-ink)]">{ev.low_score_reason}</p>}
                  </div>
                )}

                {(ev.supporting_evidence || ev.strengths || []).length > 0 && (
                  <div className="text-xs text-[var(--bb-emerald-ink)]">
                    <span className="font-data font-semibold uppercase">Supporting Evidence: </span>
                    {(ev.supporting_evidence || ev.strengths).join(' · ')}
                  </div>
                )}
                {(ev.improvement_recommendations || []).length > 0 && (
                  <div className="text-xs text-[var(--bb-ink-muted)]">
                    <span className="font-data font-semibold uppercase">Recommendations: </span>
                    {ev.improvement_recommendations.join(' · ')}
                  </div>
                )}
                {last.receipt_id && (
                  <div className="font-data text-[11px] text-[var(--bb-ink-muted)] border-t border-[var(--bb-border)] pt-2">
                    Evidence Receipt: <strong>{last.receipt_id}</strong> · Confidence Interval: [{last.confidence_interval?.low}, {last.confidence_interval?.high}]
                  </div>
                )}
              </div>
            )
          })()}
        </div>
      )}

      {/* Multi-Language Technical Coding Playground */}
      <section className="border-t border-[var(--bb-border)] pt-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="bb-label-caps inline-flex items-center gap-1"><Code2 className="h-3.5 w-3.5" aria-hidden="true" /> Technical Coding Playground</div>
            <h2 className="font-editorial text-2xl font-semibold">Static Code, SQL & Complexity Inspector</h2>
          </div>
          <span className="font-data text-[10px] px-2 py-1 rounded border border-[var(--bb-amber)] bg-[var(--bb-surface-attention)]">
            Static AST / SQL / Lexical Checks Only · Host Runtime Sandbox Disabled
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <label className="flex flex-col gap-1">
            <span className="bb-label-caps">Problem</span>
            <select value={selectedProbId} onChange={(e) => handleSelectProblem(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data">
              {(codingCatalog.problems || []).map((p) => (
                <option key={p.problem_id} value={p.problem_id}>{p.title} ({p.language})</option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1">
            <span className="bb-label-caps">Language</span>
            <select value={codeLang} onChange={(e) => setCodeLang(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data">
              {Object.entries(codingCatalog.languages || { python: { label: 'Python 3' }, sql: { label: 'SQL' } }).map(([k, info]) => (
                <option key={k} value={k}>{info.label || k}</option>
              ))}
            </select>
          </label>
          <div className="flex items-end gap-2">
            <button type="button" onClick={handlePlaygroundAstCheck} className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">
              Run Static Check
            </button>
            <button type="button" onClick={handleResetCode} className="bb-btn-titanium inline-flex items-center gap-1 px-2.5 py-1.5 text-xs cursor-pointer">
              <RotateCcw className="h-3 w-3" aria-hidden="true" /> Reset
            </button>
          </div>
        </div>

        {activeProblem && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div className="bb-dossier-card p-3 space-y-1">
              <div className="font-semibold">{activeProblem.title} ({activeProblem.skill_id})</div>
              <p className="text-[var(--bb-ink-muted)]">{activeProblem.description}</p>
            </div>
            <div className="bb-dossier-card p-3 font-data space-y-1">
              <div><strong>Sample Input:</strong> {activeProblem.sample_input}</div>
              <div><strong>Expected Output:</strong> {activeProblem.sample_output}</div>
            </div>
          </div>
        )}

        <textarea
          rows={7}
          aria-label="Coding playground editor"
          value={codeText}
          onChange={(e) => setCodeText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Tab' && !e.shiftKey) {
              const target = e.target
              const start = target.selectionStart
              const end = target.selectionEnd
              e.preventDefault()
              const nextVal = `${codeText.slice(0, start)}  ${codeText.slice(end)}`
              setCodeText(nextVal)
              window.requestAnimationFrame(() => {
                target.selectionStart = target.selectionEnd = start + 2
              })
            }
          }}
          className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 font-data text-xs leading-relaxed"
        />

        {astPreview && (
          <div className="bb-dossier-card p-4 space-y-2 text-xs">
            <div className="flex flex-wrap justify-between items-center gap-2 border-b border-[var(--bb-border)] pb-1.5">
              <span className="font-data font-semibold uppercase">
                {astPreview.language} · {astPreview.execution_mode} · Syntax {astPreview.syntax_valid ? 'Valid' : 'Error'}
              </span>
              {astPreview.estimated_complexity && (
                <span className="font-data text-[var(--bb-cobalt-text)] inline-flex items-center gap-1">
                  <Sparkles className="h-3 w-3" aria-hidden="true" /> Complexity: {astPreview.estimated_complexity}
                </span>
              )}
            </div>
            {astPreview.honest_notice && <p className="text-[11px] text-[var(--bb-ink-muted)]">{astPreview.honest_notice}</p>}
            {(astPreview.simulated_test_checks || []).length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 font-data text-[11px]">
                {astPreview.simulated_test_checks.map((tc) => (
                  <div key={tc.check} className={`rounded border px-2 py-1 ${tc.passed ? 'border-[var(--bb-emerald)]' : 'border-[var(--bb-coral)]'}`}>
                    <div>{tc.passed ? 'PASS' : 'CHECK'} · {tc.check} (Simulated Static)</div>
                    <div className="text-[var(--bb-ink-muted)]">{tc.detail}</div>
                  </div>
                ))}
              </div>
            )}
            {(astPreview.warnings || []).length > 0 && (
              <ul className="list-disc list-inside text-[var(--bb-amber-ink)]">
                {astPreview.warnings.map((w, idx) => <li key={idx}>{w}</li>)}
              </ul>
            )}
          </div>
        )}
      </section>

      {/* Assessment Attempt History */}
      {attemptHistory.length > 0 && (
        <section className="border-t border-[var(--bb-border)] pt-6 space-y-2">
          <div className="bb-label-caps inline-flex items-center gap-1"><History className="h-3.5 w-3.5" aria-hidden="true" /> Assessment Attempt History ({attemptHistory.length})</div>
          <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)] text-xs font-data">
            {attemptHistory.slice(0, 6).map((ah) => (
              <div key={ah.session_id} className="py-2 flex flex-wrap justify-between gap-2">
                <span>{ah.session_id} · {ah.mode} · {ah.language} ({ah.target_role_id || ah.target_skill_id || 'general'})</span>
                <span>{ah.status}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Privacy-Aware Integrity & Appeals */}
      <section className="border-t border-[var(--bb-border)] pt-6 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="bb-label-caps">Integrity Consent, Retention (90d) & Learner Appeals</div>
            <label className="mt-1 inline-flex items-center gap-2 text-xs cursor-pointer">
              <input type="checkbox" checked={integrityConsent} onChange={(e) => setIntegrityConsent(e.target.checked)} />
              <span>Opt-in to session focus telemetry (tab switching or accessibility tools never reduce proficiency scores)</span>
            </label>
          </div>
          <button type="button" onClick={handleLoadFlags} className="bb-btn-titanium px-3 py-1 text-xs cursor-pointer">
            Check Integrity Flags & Appeals
          </button>
        </div>
        {appealMsg && <div className="rounded border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-2.5 text-xs">{appealMsg}</div>}
        {flags.map((f) => (
          <div key={f.flag_id} className="bb-dossier-card p-3 text-xs space-y-2">
            <div className="font-data">{f.flag_id} · {f.flag_type} · Status: {f.review_status}</div>
            <div className="flex gap-2">
              <input value={appealReason} onChange={(e) => setAppealReason(e.target.value)} placeholder="Submit appeal explanation..." className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1" />
              <button type="button" onClick={() => handleAppeal(f.flag_id)} className="bb-btn-cobalt px-3 py-1 cursor-pointer">Submit Appeal</button>
            </div>
          </div>
        ))}
        {appeals.length > 0 && (
          <div className="text-xs font-data space-y-1">
            <div className="bb-label-caps">Submitted Appeals ({appeals.length})</div>
            {appeals.slice(0, 4).map((a) => (
              <div key={a.appeal_id} className="rounded border border-[var(--bb-border)] px-2.5 py-1.5 flex justify-between gap-2">
                <span>{a.appeal_id} · {a.flag_id} · {a.reason}</span>
                <span>{a.status}</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
