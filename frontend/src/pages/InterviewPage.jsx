import { useState } from 'react'
import { Mic, Volume2, MessageSquare } from 'lucide-react'
import { api } from '../services/api'

export default function InterviewPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId] = useState('J01')
  const [language, setLanguage] = useState('en')
  const [mode, setMode] = useState('avatar_assisted')

  const [session, setSession] = useState(null)
  const [currentTurn, setCurrentTurn] = useState(null)
  const [transcript, setTranscript] = useState([])
  const [answer, setAnswer] = useState('')
  const [report, setReport] = useState(null)
  const [speaking, setSpeaking] = useState(false)
  const [error, setError] = useState(null)

  const speakPrompt = (text) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    utter.onstart = () => setSpeaking(true)
    utter.onend = () => setSpeaking(false)
    window.speechSynthesis.speak(utter)
  }

  const startVoiceInput = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRec) {
      setError('Web Speech Recognition is not supported in this browser; text-first input is always available.')
      return
    }
    const rec = new SpeechRec()
    rec.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    rec.onresult = (evt) => {
      const spoken = evt.results?.[0]?.[0]?.transcript || ''
      setAnswer((prev) => (prev ? `${prev} ${spoken}` : spoken))
    }
    rec.start()
  }

  const handleStart = async () => {
    setError(null)
    setReport(null)
    setTranscript([])
    try {
      const res = await api.startInterview({ learner_id: learnerId, role_id: roleId, language, mode })
      setSession(res.data)
      setCurrentTurn(res.data.current_turn)
      if (mode !== 'text' && res.data.current_turn?.prompt_text) {
        speakPrompt(res.data.current_turn.prompt_text)
      }
    } catch (err) {
      setError(err.message)
    }
  }

  const handleRespond = async (e) => {
    e.preventDefault()
    if (!session || !currentTurn || !answer.trim()) return
    setError(null)
    try {
      const res = await api.respondInterview(session.session_id, { learner_id: learnerId, response_text: answer })
      setTranscript((prev) => [
        ...prev,
        {
          ordinal: currentTurn.ordinal,
          prompt: currentTurn.prompt_text,
          evidence_ref: currentTurn.evidence_ref,
          answer,
          evaluation: res.data.turn_evaluation,
        },
      ])
      setAnswer('')
      if (res.data.complete) {
        setCurrentTurn(null)
        setReport(res.data.report)
      } else {
        setCurrentTurn(res.data.next_turn)
        if (mode !== 'text' && res.data.next_turn?.prompt_text) {
          speakPrompt(res.data.next_turn.prompt_text)
        }
      }
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6">
        <div className="bb-label-caps">Module 3 · Text-First Multilingual AI Interviews</div>
        <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Evidence-Anchored AI Interview</h1>
        <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
          Every prompt cites a real claim or gap from your Proof Graph. Full text-first workflow in English, Kannada, and Hindi — with optional browser voice & Binary Avatar.
        </p>
      </div>

      <div className="bb-dossier-card p-5 grid grid-cols-1 sm:grid-cols-4 gap-4 items-end">
        <label className="text-xs space-y-1">
          <span className="bb-label-caps">Learner</span>
          <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
            {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
        <label className="text-xs space-y-1">
          <span className="bb-label-caps">Language</span>
          <select value={language} onChange={(e) => setLanguage(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
            <option value="en">English (en)</option>
            <option value="kn">ಕನ್ನಡ (kn)</option>
            <option value="hi">हिन्दी (hi)</option>
          </select>
        </label>
        <label className="text-xs space-y-1">
          <span className="bb-label-caps">Mode</span>
          <select value={mode} onChange={(e) => setMode(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
            <option value="text">Text-First</option>
            <option value="voice_optional">Optional Voice</option>
            <option value="avatar_assisted">Optional Voice + Binary Avatar</option>
          </select>
        </label>
        <button type="button" onClick={handleStart} className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">
          Start Interview
        </button>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

      {session && currentTurn && (
        <div className="bb-dossier-card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {mode === 'avatar_assisted' && (
                <div aria-hidden="true" className={`h-12 w-12 rounded-full border-2 flex items-center justify-center ${speaking ? 'border-[var(--bb-lime)] animate-pulse' : 'border-[var(--bb-cobalt)]'}`}>
                  <svg viewBox="0 0 40 40" className="h-8 w-8">
                    <circle cx="20" cy="20" r="16" fill="none" stroke="currentColor" strokeWidth="2" />
                    <circle cx="15" cy="17" r="2" fill="currentColor" />
                    <circle cx="25" cy="17" r="2" fill="currentColor" />
                    <path d={speaking ? 'M14 25 Q20 30 26 25' : 'M15 26 L25 26'} stroke="currentColor" strokeWidth="2" fill="none" />
                  </svg>
                </div>
              )}
              <div>
                <div className="bb-label-caps">Turn {currentTurn.ordinal} of 3 · Ref: {currentTurn.evidence_ref}</div>
                <div className="font-data text-xs text-[var(--bb-ink-muted)]">Session: {session.session_id}</div>
              </div>
            </div>
            {mode !== 'text' && (
              <div className="flex gap-2">
                <button type="button" onClick={() => speakPrompt(currentTurn.prompt_text)} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                  <Volume2 className="h-3.5 w-3.5" aria-hidden="true" /> Read Aloud
                </button>
                <button type="button" onClick={startVoiceInput} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                  <Mic className="h-3.5 w-3.5" aria-hidden="true" /> Dictate
                </button>
              </div>
            )}
          </div>

          <div className="rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 text-sm">
            {currentTurn.prompt_text}
          </div>

          <form onSubmit={handleRespond} className="space-y-3">
            <textarea
              rows={4}
              required
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type your response (or use optional dictation above)..."
              className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 text-sm"
            />
            <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer">
              <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" /> Submit Answer
            </button>
          </form>
        </div>
      )}

      {transcript.length > 0 && (
        <section className="space-y-3">
          <h2 className="font-editorial text-xl font-semibold">Interview Transcript</h2>
          {transcript.map((t) => (
            <div key={t.ordinal} className="bb-dossier-card p-4 text-xs space-y-1">
              <div className="font-data text-[var(--bb-ink-subtle)]">Turn {t.ordinal} · {t.evidence_ref} · Rubric Score {t.evaluation?.score}/4</div>
              <div><strong>Q:</strong> {t.prompt}</div>
              <div><strong>A:</strong> {t.answer}</div>
            </div>
          ))}
        </section>
      )}

      {report && (
        <section className="bb-dossier-card p-6 bg-[var(--bb-surface-attention)] space-y-3">
          <div className="bb-label-caps">Structured Interview Report</div>
          <h2 className="font-editorial text-2xl font-semibold">
            Average Rubric Score: {report.average_rubric_score}/4 · Est. Level {report.estimated_proficiency_level}
          </h2>
          <div className="font-data text-xs">Evidence Receipt Minted: <strong>{report.receipt_id}</strong> · Confidence: {report.confidence}</div>
          {report.strengths?.length > 0 && <div className="text-xs"><strong>Strengths:</strong> {report.strengths.join('; ')}</div>}
          {report.improvement_areas?.length > 0 && <div className="text-xs"><strong>Focus Areas:</strong> {report.improvement_areas.join('; ')}</div>}
        </section>
      )}
    </div>
  )
}
