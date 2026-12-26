import { useEffect, useState } from 'react'
import { Send, RotateCcw } from 'lucide-react'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton, PillIndicator } from '../components/MotionPrimitives'
import { HoldToConfirmButton } from '../components/InteractiveControls'
import { useMotionMode } from '../context/MotionContext'
import { motion, AnimatePresence } from 'motion/react'

const SUGGESTED_BY_MODE = {
  learner: [
    'Explain my Proof Graph and Evidence Receipts.',
    'What skills have I demonstrated and am I eligible for a credential?',
    'Explain my recent interview feedback and mistakes.',
    'Recommend lessons and explain Python mutable defaults with a practice exercise.',
    'How should I plan my weekly study schedule and missing prerequisites?',
    'ಪೈಥಾನ್ ಮತ್ತು SQL ಕೌಶಲ್ಯಗಳು',
  ],
  recruiter: [
    'Summarize authorized candidate evidence, freshness and follow-up interview questions.',
    'Compare candidates on verified skills and missing role competencies.',
  ],
  reviewer: [
    'Summarize reviewer calibration discrepancies, rubric version and open review queue.',
    'Highlight any unverified claims or conflicting proof blockers for review.',
  ],
}

export default function AssistantPage() {
  const { mode, config } = useMotionMode()
  const [statusInfo, setStatusInfo] = useState(null)
  const [language, setLanguage] = useState('en')
  const [copilotMode, setCopilotMode] = useState('learner')
  const [compareLearnerId, setCompareLearnerId] = useState('L030')
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [activeCitation, setActiveCitation] = useState(null)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)
  const [sessions, setSessions] = useState([])

  useEffect(() => {
    api.chatStatus().then((res) => setStatusInfo(res.data)).catch(() => {})
    api.listChatSessions('L050').then((res) => setSessions(res.data || [])).catch(() => {})
  }, [])

  const handleDeleteSession = async (sid) => {
    try {
      await api.deleteChatSession(sid, 'L050')
      setSessions((prev) => prev.filter((s) => s.session_id !== sid))
      if (sessionId === sid) {
        setSessionId(null)
        setMessages([])
      }
    } catch (err) {
      setError(err.message)
    }
  }

  const ensureSession = async () => {
    if (sessionId) return sessionId
    const res = await api.createChatSession({
      learner_id: 'L050',
      title: 'Career Assistant Chat',
      language,
      include_personal_context: true,
    })
    setSessionId(res.data.session_id)
    return res.data.session_id
  }

  const handleSend = async (textToSend) => {
    const msg = (textToSend ?? input).trim()
    if (!msg) return
    setSending(true)
    setError(null)
    try {
      const sid = await ensureSession()
      setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', text: msg, citations: [] }])
      setInput('')
      const res = await api.sendChatMessage(sid, {
        learner_id: 'L050',
        language,
        message: msg,
        copilot_mode: copilotMode,
        compare_learner_id: copilotMode === 'recruiter' ? compareLearnerId : undefined,
      })
      setMessages((prev) => [
        ...prev,
        {
          id: res.data.message_id,
          role: 'assistant',
          text: res.data.answer,
          citations: res.data.citations || [],
          generation_mode: res.data.generation_mode,
          retrieval_mode: res.data.retrieval_mode,
        },
      ])
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  const isLive = statusInfo?.live_ai_generation_status === 'active'

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 md:px-8 space-y-6">
      <div className="border-b border-[var(--bb-border)] pb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Innovation #5 & Section 07 · Binary Evidence Copilot</div>
          <h1 className="font-editorial text-4xl font-semibold mt-1">Career Assistant</h1>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 bg-[var(--bb-surface-elevated)] text-xs">
            {[['learner', 'Learner'], ['recruiter', 'Recruiter'], ['reviewer', 'Reviewer']].map(([mKey, lbl]) => (
              <button
                key={mKey}
                type="button"
                onClick={() => setCopilotMode(mKey)}
                className={`px-2.5 py-1 rounded-[3px] cursor-pointer ${copilotMode === mKey ? 'bg-[var(--bb-cobalt)] text-white font-medium' : 'text-[var(--bb-ink)]'}`}
              >
                {lbl} Copilot
              </button>
            ))}
          </div>
          {copilotMode === 'recruiter' && (
            <select aria-label="Compare candidate" value={compareLearnerId} onChange={(e) => setCompareLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data text-xs">
              {['L030', 'L051', 'L016', 'L001'].map((id) => <option key={id} value={id}>vs {id}</option>)}
            </select>
          )}
          <div className="inline-flex rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 bg-[var(--bb-surface-elevated)]">
            {[['en', 'English'], ['kn', 'ಕನ್ನಡ'], ['hi', 'हिन्दी']].map(([c, lbl]) => (
            <button key={c} type="button" onClick={() => setLanguage(c)} className={`relative px-3 py-1 text-xs cursor-pointer ${language === c ? 'text-white font-medium' : 'text-[var(--bb-ink)]'}`}>
              {language === c && <PillIndicator layoutId="chat-lang-pill" />}
              <span className="relative z-10">{lbl}</span>
            </button>
          ))}
          </div>
        </div>
      </div>

      {/* Honest AI status & Context Window banner */}
      <div className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-3 space-y-2 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <SplitMark
            state={isLive ? 'verified' : 'provisional'}
            showLabel
            label={isLive ? 'Live LLM Active' : 'Grounded Retrieval Fallback (Live API key pending)'}
          />
          <span className="font-data text-[11px] text-[var(--bb-ink-muted)]">
            Retrieval: {statusInfo?.retrieval_mode || 'checking…'}
          </span>
        </div>

        {/* Context Window meter */}
        {(() => {
          const limit = 6
          const used = Math.min(messages.length, limit)
          const estTokens = Math.round(messages.slice(-limit).reduce((s, m) => s + (m.text?.length || 0), 0) / 4)
          const pct = Math.round((used / limit) * 100)
          return (
            <div className="pt-2 border-t border-[var(--bb-border)] space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-2 font-data text-[11px] text-[var(--bb-ink-muted)]">
                <span>
                  Context Window: <strong className="text-[var(--bb-ink)]">{used}/{limit}</strong> recent msgs · ~{estTokens} est. tokens · {messages.length} total in chat
                </span>
                <button
                  type="button"
                  onClick={() => { setSessionId(null); setMessages([]); setActiveCitation(null); setError(null) }}
                  className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-border-strong)] px-2 py-0.5 text-[10px] text-[var(--bb-ink)] cursor-pointer hover:border-[var(--bb-cobalt)]"
                >
                  <RotateCcw className="h-3 w-3" aria-hidden="true" />
                  <span>New Chat</span>
                </button>
              </div>
              <div className="h-1.5 w-full rounded bg-[var(--bb-border)] overflow-hidden">
                <div className="h-full bg-[var(--bb-cobalt)] transition-all" style={{ width: `${pct}%` }} />
              </div>
            </div>
          )
        })()}
      </div>

      {/* Suggested questions */}
      <div className="flex flex-wrap gap-2">
        {(SUGGESTED_BY_MODE[copilotMode] || SUGGESTED_BY_MODE.learner).map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => handleSend(q)}
            className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs cursor-pointer hover:bg-[var(--bb-surface)]"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages + Source-to-Answer Connection */}
      <div className="bb-glass rounded-[4px] p-4 min-h-[260px] space-y-4">
        {messages.length === 0 && (
          <p className="text-sm text-[var(--bb-ink-muted)]">
            Ask a question above. Every answer cites real retrieved documents or authorized learner records.
          </p>
        )}
        {messages.map((m) => (
          <div key={m.id} className={`rounded-[4px] p-3 border ${m.role === 'user' ? 'border-[var(--bb-border)] bg-[var(--bb-bg)] ml-8' : 'border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] mr-4'}`}>
            <div className="bb-label-caps text-[10px] mb-1">
              {m.role === 'user' ? 'You' : `Assistant · ${m.generation_mode || ''}`}
            </div>
            <p className="text-sm leading-relaxed">{m.text}</p>
            {(m.citations || []).length > 0 && (
              <div className="mt-2 pt-2 border-t border-[var(--bb-border)] flex flex-wrap gap-1.5">
                {m.citations.map((c) => {
                  const selected = activeCitation?.source_id === c.source_id && activeCitation?.msgId === m.id
                  return (
                    <button
                      key={`${m.id}-${c.source_id}`}
                      type="button"
                      onClick={() => setActiveCitation(selected ? null : { ...c, msgId: m.id })}
                      className={`font-data text-[11px] px-2 py-0.5 rounded-[4px] border cursor-pointer ${
                        selected
                          ? 'bg-[var(--bb-violet)] text-[var(--bb-violet-ink)] border-[var(--bb-violet)]'
                          : 'border-[var(--bb-border-strong)] bg-[var(--bb-surface)]'
                      }`}
                    >
                      [{c.source_id}]
                    </button>
                  )
                })}
              </div>
            )}
            <AnimatePresence>
              {activeCitation && activeCitation.msgId === m.id && (
                <motion.div
                  initial={mode === 'lite' ? false : { opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={mode === 'lite' ? undefined : { opacity: 0, height: 0 }}
                  transition={{ duration: config.durationFast }}
                  className="mt-2 rounded-[4px] border border-[var(--bb-violet)] bg-[var(--bb-bg)] p-2.5 text-xs font-data"
                >
                  Source Reference: <strong>{activeCitation.source_id}</strong> — {activeCitation.title}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        ))}
      </div>

      {error && <div role="alert" className="text-xs text-[var(--bb-coral-ink)]">{error}</div>}

      <form
        onSubmit={(e) => {
          e.preventDefault()
          handleSend()
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={language === 'kn' ? 'ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಪ್ರಶ್ನೆ ಕೇಳಿ…' : 'Ask about skills, gaps, roadmap, credentials, or jobs…'}
          className="flex-1 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 text-sm"
        />
        <ProgressButton type="submit" state={sending ? 'loading' : 'idle'} loadingLabel="Thinking…">
          <Send className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Send</span>
        </ProgressButton>
      </form>

      {sessions.length > 0 && (
        <section className="border-t border-[var(--bb-border)] pt-4 space-y-1.5">
          <div className="bb-label-caps">Saved Conversations (L050)</div>
          {sessions.slice(0, 5).map((s) => (
            <div key={s.session_id} className="flex items-center justify-between text-xs font-data border-b border-[var(--bb-border)] pb-1">
              <span>{s.title} ({s.session_id})</span>
              <HoldToConfirmButton onConfirm={() => handleDeleteSession(s.session_id)}>
                Hold to delete
              </HoldToConfirmButton>
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
