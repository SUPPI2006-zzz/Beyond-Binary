import { useState } from 'react'
import { X, Send, Sparkles, RotateCcw, Layers } from 'lucide-react'
import { api } from '../services/api'
import { useMotionMode } from '../context/MotionContext'

const CONTEXT_HISTORY_LIMIT = 6
const estimateTokens = (msgs) => Math.round(msgs.reduce((sum, m) => sum + (m.text?.length || 0), 0) / 4)

/**
 * Globally visible Binary AI floating RAG mascot:
 * - Obsidian metallic body
 * - Electric-cobalt outline
 * - Acid-lime animated eyes
 * - Plasma cyan energy ring
 * - Connects strictly to the real /api/chat backend (no hardcoded replies).
 */
export function BinaryMascot() {
  const { mode } = useMotionMode()
  const [open, setOpen] = useState(false)
  const [sessionId, setSessionId] = useState(null)
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [messages, setMessages] = useState([])
  const [error, setError] = useState(null)
  const [showContext, setShowContext] = useState(false)

  const [lastQuery, setLastQuery] = useState('')
  const activeHistoryCount = Math.min(messages.length, CONTEXT_HISTORY_LIMIT)
  const estTokens = estimateTokens(messages.slice(-CONTEXT_HISTORY_LIMIT))
  const contextPct = Math.round((activeHistoryCount / CONTEXT_HISTORY_LIMIT) * 100)

  const handleResetContext = () => {
    setSessionId(null)
    setMessages([])
    setError(null)
    setLastQuery('')
  }

  const sendMessage = async (text) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return
    setLastQuery(trimmed)
    setQuery('')
    setError(null)
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }])
    setLoading(true)

    try {
      let sid = sessionId
      if (!sid) {
        const created = await api.createChatSession({ learner_id: 'L050', language: 'en' })
        sid = created.data?.session_id || created.data?.id
        if (!sid) throw new Error('Could not initialize a chat session.')
        setSessionId(sid)
      }
      const res = await api.sendChatMessage(sid, {
        message: trimmed,
        learner_id: 'L050',
        language: 'en',
      })
      const data = res.data || {}
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: data.answer || data.reply || 'No response returned from the assistant.',
          citations: data.citations || [],
          mode: data.retrieval_mode || data.generation_mode || 'grounded_fallback',
        },
      ])
    } catch (err) {
      if (err?.status === 404) {
        setSessionId(null)
        setError('Chat session was unavailable or the assistant backend needs a restart. Please retry.')
      } else {
        setError(err?.message || 'Unable to reach Binary AI right now. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleSend = (e) => {
    e.preventDefault()
    sendMessage(query)
  }

  return (
    <div className="fixed bottom-16 right-4 lg:bottom-5 lg:right-5 z-40">
      {open && (
        <div
          role="dialog"
          aria-label="Binary AI Career Assistant"
          className="bb-reveal-card mb-3 w-[calc(100vw-2rem)] sm:w-88 rounded-[16px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] shadow-[var(--bb-shadow-depth)] overflow-hidden flex flex-col max-h-[430px]"
        >
          <div className="flex items-center justify-between border-b border-[var(--bb-border)] bg-[var(--bb-bg)] px-4 py-2.5">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[var(--bb-plasma-cyan)]" aria-hidden="true" />
              <span className="font-data text-xs font-semibold text-[var(--bb-ink)]">Binary AI · RAG</span>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => setShowContext((v) => !v)}
                aria-label="Toggle context window details"
                title="Context window"
                className={`rounded-[6px] p-1 cursor-pointer ${showContext ? 'text-[var(--bb-cobalt-text)] bg-[var(--bb-surface-elevated)]' : 'text-[var(--bb-ink-muted)] hover:text-[var(--bb-ink)]'}`}
              >
                <Layers className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={handleResetContext}
                aria-label="Reset chat context"
                title="New chat (clear context)"
                className="rounded-[6px] p-1 text-[var(--bb-ink-muted)] hover:text-[var(--bb-ink)] cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close Binary AI chat"
                className="rounded-[8px] p-1 text-[var(--bb-ink-muted)] hover:text-[var(--bb-ink)] cursor-pointer"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </div>

          {/* Live Context Window Bar */}
          <div className="border-b border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 space-y-1">
            <div className="flex items-center justify-between font-data text-[10px] text-[var(--bb-ink-muted)]">
              <span>Context window: {activeHistoryCount}/{CONTEXT_HISTORY_LIMIT} msgs</span>
              <span>~{estTokens} tok</span>
            </div>
            <div className="h-1 w-full rounded bg-[var(--bb-border)] overflow-hidden">
              <div
                className="h-full bg-[var(--bb-cobalt)] transition-all"
                style={{ width: `${contextPct}%` }}
              />
            </div>
            {showContext && (
              <div className="pt-1 font-data text-[10px] text-[var(--bb-ink-muted)] space-y-0.5">
                <div>Session: {sessionId ? sessionId.slice(0, 12) : 'new (not started)'}</div>
                <div>RAG memory: last {CONTEXT_HISTORY_LIMIT} msgs + top 5 retrieved docs</div>
                <div>Total turns in view: {messages.length}</div>
              </div>
            )}
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-2.5 text-xs">
            {messages.length === 0 && (
              <div className="rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3 text-[var(--bb-ink-muted)] leading-relaxed">
                Ask about skills, job roles, prerequisites, roadmaps, or Ed25519 credential verification. Powered by the live Beyond Binary RAG endpoint.
              </div>
            )}
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`rounded-[12px] p-2.5 leading-relaxed ${
                  m.role === 'user'
                    ? 'ml-6 bg-[var(--bb-cobalt)] text-white'
                    : 'mr-4 border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink)]'
                }`}
              >
                <div>{m.text}</div>
                {m.citations && m.citations.length > 0 && (
                  <div className="mt-2 pt-1.5 border-t border-[var(--bb-border)] flex flex-wrap gap-1">
                    {m.citations.slice(0, 3).map((c, ci) => (
                      <span
                        key={ci}
                        className="rounded-[6px] border border-[var(--bb-plasma-cyan)] px-1.5 py-0.5 font-data text-[10px] text-[var(--bb-ink)]"
                      >
                        [{c.source_id || `S${ci + 1}`}]
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="mr-4 inline-flex items-center gap-2 rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-[11px] text-[var(--bb-ink-muted)]">
                <span className="inline-flex gap-1" aria-hidden="true">
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--bb-plasma-cyan)] animate-bounce" style={{ animationDelay: '0ms' }} />
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--bb-plasma-cyan)] animate-bounce" style={{ animationDelay: '150ms' }} />
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--bb-plasma-cyan)] animate-bounce" style={{ animationDelay: '300ms' }} />
                </span>
                <span>Thinking…</span>
              </div>
            )}
            {error && (
              <div role="alert" className="rounded-[8px] border border-[var(--bb-coral)] p-2.5 text-[var(--bb-coral-ink)] space-y-2">
                <div>{error}</div>
                {lastQuery && (
                  <button
                    type="button"
                    onClick={() => sendMessage(lastQuery)}
                    className="rounded-[6px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1 font-data text-[10px] text-[var(--bb-ink)] cursor-pointer hover:border-[var(--bb-cobalt)]"
                  >
                    Retry question
                  </button>
                )}
              </div>
            )}
          </div>

          <form onSubmit={handleSend} className="border-t border-[var(--bb-border)] p-2.5 flex gap-2 bg-[var(--bb-bg)]">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask Binary AI…"
              className="flex-1 rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs text-[var(--bb-ink)] focus:border-[var(--bb-cobalt)] focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !query.trim()}
              aria-label="Send message to Binary AI"
              className="bb-btn-cobalt inline-flex items-center justify-center px-3 py-1.5 cursor-pointer disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </form>
        </div>
      )}

      {/* Floating Mascot Button */}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-label={open ? 'Close Binary AI assistant' : 'Open Binary AI assistant'}
        className={`relative ml-auto flex h-13 w-13 items-center justify-center rounded-full border-2 border-[var(--bb-cobalt)] bg-[#101522] shadow-[var(--bb-shadow-cobalt)] cursor-pointer transition-transform hover:scale-105 ${
          mode === 'immersive' ? 'bb-mascot-bob' : ''
        }`}
      >
        {/* Cyan Energy Ring */}
        <span
          aria-hidden="true"
          className={`pointer-events-none absolute -inset-1.5 rounded-full border border-[var(--bb-plasma-cyan)] opacity-60 ${
            mode === 'immersive' ? 'bb-energy-ring' : ''
          }`}
        />
        {/* Obsidian Metallic Bot Face with Acid Lime Eyes */}
        <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
          <rect x="4" y="6" width="20" height="16" rx="6" fill="#171E2E" stroke="#0047FF" strokeWidth="1.8" />
          <line x1="14" y1="2" x2="14" y2="6" stroke="#38D9FF" strokeWidth="1.8" strokeLinecap="round" />
          <circle cx="14" cy="2" r="1.5" fill="#CCFF00" />
          <circle cx="10.5" cy="14" r="2.2" fill="#CCFF00" className="bb-mascot-eye" />
          <circle cx="17.5" cy="14" r="2.2" fill="#CCFF00" className="bb-mascot-eye" />
        </svg>
      </button>
    </div>
  )
}
