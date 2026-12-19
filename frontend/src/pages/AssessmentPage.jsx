import { useState } from 'react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton, PillIndicator } from '../components/MotionPrimitives'
import { useMotionMode } from '../context/MotionContext'
import { motion } from 'motion/react'

export default function AssessmentPage() {
  const { mode, config } = useMotionMode()
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId, setRoleId] = useState('J01')
  const [assessMode, setAssessMode] = useState('quick')
  const [language, setLanguage] = useState('en')

  const [session, setSession] = useState(null)
  const [challenge, setChallenge] = useState(null)
  const [responseText, setResponseText] = useState('')
  const [history, setHistory] = useState([])
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)

  const handleStart = async () => {
    setStatus('loading')
    setError(null)
    try {
      const res = await api.startAssessment({
        learner_id: learnerId,
        role_id: roleId,
        mode: assessMode,
        language,
      })
      setSession(res.data)
      setChallenge(res.data.next_challenge)
      setHistory([])
      setResponseText('')
      setStatus('idle')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }

  const handleSaveDraft = async () => {
    if (!session || !challenge) return
    try {
      await api.submitAssessment(session.session_id, {
        learner_id: learnerId,
        item_id: challenge.item_id,
        response: responseText,
        save_draft: true,
      })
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
        evaluation: res.data.evaluation,
        adaptation: res.data.adaptation,
        skillProfile: res.data.skill_profile_update,
      }
      setHistory((prev) => [...prev, entry])
      setResponseText('')
      if (res.data.complete || !res.data.next_challenge) {
        setChallenge(null)
        setSession((prev) => ({ ...prev, status: 'completed' }))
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
    <div className="mx-auto max-w-5xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6">
        <div className="bb-label-caps">Section 03 · Adaptive Multilingual Engine</div>
        <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Adaptive Assessment</h1>
        <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
          Practical code understanding, debugging, case-based reasoning, and design challenges in English and Kannada. Code is evaluated statically—never executed on the server.
        </p>
      </div>

      {/* Controls */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 items-end border-b border-[var(--bb-border)] pb-6">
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
        <div>
          <span className="bb-label-caps block mb-1">Language</span>
          <div className="inline-flex rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 bg-[var(--bb-surface-elevated)]">
            {[['en', 'English'], ['kn', 'ಕನ್ನಡ']].map(([code, lbl]) => (
              <button
                key={code}
                type="button"
                onClick={() => setLanguage(code)}
                className={`relative px-3 py-1 text-xs font-medium cursor-pointer ${
                  language === code ? 'text-white' : 'text-[var(--bb-ink)]'
                }`}
              >
                {language === code && <PillIndicator layoutId="assess-lang-pill" />}
                <span className="relative z-10">{lbl}</span>
              </button>
            ))}
          </div>
        </div>
        <div>
          <ProgressButton state={status === 'loading' && !challenge ? 'loading' : 'idle'} onClick={handleStart} className="w-full">
            Start {assessMode} ({assessMode === 'quick' ? 5 : assessMode === 'standard' ? 10 : 15})
          </ProgressButton>
        </div>
      </div>

      {/* Mode pills */}
      <div className="flex items-center gap-2 text-xs">
        <span className="bb-label-caps mr-2">Length:</span>
        {['quick', 'standard', 'deep'].map((m) => (
          <button
            key={m}
            type="button"
            onClick={() => setAssessMode(m)}
            className={`relative px-3 py-1 rounded-[4px] font-data cursor-pointer border border-[var(--bb-border)] ${
              assessMode === m ? 'text-white' : 'text-[var(--bb-ink)]'
            }`}
          >
            {assessMode === m && <PillIndicator layoutId="assess-mode-pill" />}
            <span className="relative z-10 uppercase">{m}</span>
          </button>
        ))}
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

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
                <div className="font-data font-semibold">#{h.ordinal} {h.skill_id} · Score {h.evaluation.score}/4</div>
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
              Challenge #{challenge.ordinal} · {challenge.item_id} · {challenge.skill_id} · {challenge.challenge_type}
            </span>
            <span className="font-data text-xs px-2 py-0.5 border border-[var(--bb-border-strong)] bg-[var(--bb-surface)]">
              Tier: {challenge.difficulty_tier} ({challenge.difficulty})
            </span>
          </div>
          <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-[var(--bb-ink)]">
            {challenge.prompt}
          </pre>
          <div className="text-[11px] font-data text-[var(--bb-ink-subtle)]">
            Selected because: {challenge.selection_reason.replaceAll('_', ' ')}
          </div>
          <textarea
            value={responseText}
            onChange={(e) => setResponseText(e.target.value)}
            rows={5}
            placeholder={language === 'kn' ? 'ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಬರೆಯಿರಿ…' : 'Write your explanation, debugging steps, or solution…'}
            className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] p-3 text-sm"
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
          </div>
        </form>
      )}

      {/* Latest Feedback */}
      {history.length > 0 && (
        <div className="border-t border-[var(--bb-border)] pt-4 space-y-2">
          <div className="bb-label-caps">Latest Evaluation Feedback</div>
          {(() => {
            const last = history[history.length - 1]
            const isProv = last.evaluation.review_status !== 'evaluated'
            return (
              <div className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <SplitMark
                    state={isProv ? 'provisional' : 'confirmed'}
                    showLabel
                    label={isProv ? 'Provisional fallback' : 'Confirmed evaluation'}
                  />
                  <span className="font-data text-xs">
                    Method: {last.evaluation.evaluation_method} · Score: {last.evaluation.score}/4
                  </span>
                </div>
                <p className="text-sm text-[var(--bb-ink)]">{last.evaluation.explanation}</p>
              </div>
            )
          })()}
        </div>
      )}
    </div>
  )
}
