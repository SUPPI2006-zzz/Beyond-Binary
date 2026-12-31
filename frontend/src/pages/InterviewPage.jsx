import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Mic, Volume2, VolumeX, MessageSquare, Pause, Play, Trash2, History } from 'lucide-react'
import { api } from '../services/api'
import { ArcticTubesBackground } from '../components/arctic/ArcticWebGLBackdrops'

const INTERVIEW_TYPES = [
  ['technical', 'Technical'],
  ['hr', 'HR'],
  ['behavioural', 'Behavioural (STAR)'],
  ['project_defence', 'Project Defence'],
  ['resume_based', 'Resume-Based'],
  ['role_specific', 'Role-Specific'],
  ['scenario_based', 'Scenario-Based'],
  ['campus_placement_mock', 'Campus Placement Mock'],
]

export default function InterviewPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId, setRoleId] = useState('J01')
  const [language, setLanguage] = useState('en')
  const [interviewType, setInterviewType] = useState('technical')
  const [difficulty, setDifficulty] = useState('intermediate')
  const [durationTurns, setDurationTurns] = useState(3)
  const [mode, setMode] = useState('text')
  const [voiceConsent, setVoiceConsent] = useState(false)
  const [muted, setMuted] = useState(false)

  const [session, setSession] = useState(null)
  const [currentTurn, setCurrentTurn] = useState(null)
  const [transcript, setTranscript] = useState([])
  const [answer, setAnswer] = useState('')
  const [report, setReport] = useState(null)
  const [historyData, setHistoryData] = useState(null)
  const [speaking, setSpeaking] = useState(false)
  const [error, setError] = useState(null)

  const loadHistory = async (lid) => {
    try {
      const res = await api.interviewHistory(lid)
      setHistoryData(res.data || null)
    } catch {
      // ignore if empty/unloaded
    }
  }

  useEffect(() => {
    loadHistory(learnerId)
  }, [learnerId])

  const speakPrompt = (text) => {
    if (muted || !voiceConsent || typeof window === 'undefined' || !('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const utter = new SpeechSynthesisUtterance(text)
    utter.lang = language === 'kn' ? 'kn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    utter.onstart = () => setSpeaking(true)
    utter.onend = () => setSpeaking(false)
    window.speechSynthesis.speak(utter)
  }

  const startVoiceInput = () => {
    if (!voiceConsent) {
      setError('Grant explicit optional voice consent above before using microphone dictation.')
      return
    }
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
      const res = await api.startInterview({
        learner_id: learnerId,
        role_id: roleId,
        language,
        mode,
        interview_type: interviewType,
        difficulty,
        duration_turns: durationTurns,
        voice_consent_granted: voiceConsent,
      })
      setSession(res.data)
      setCurrentTurn(res.data.current_turn)
      if (mode !== 'text' && voiceConsent && res.data.current_turn?.prompt_text) {
        speakPrompt(res.data.current_turn.prompt_text)
      }
      await loadHistory(learnerId)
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
        await loadHistory(learnerId)
      } else {
        setCurrentTurn(res.data.next_turn)
        if (mode !== 'text' && voiceConsent && res.data.next_turn?.prompt_text) {
          speakPrompt(res.data.next_turn.prompt_text)
        }
      }
    } catch (err) {
      setError(err.message)
    }
  }

  const handlePause = async () => {
    if (!session) return
    setError(null)
    try {
      await api.pauseInterview(session.session_id, { learner_id: learnerId })
      setSession((prev) => (prev ? { ...prev, status: 'paused' } : prev))
      await loadHistory(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleResume = async (targetSid) => {
    const sid = targetSid || session?.session_id
    if (!sid) return
    setError(null)
    try {
      const res = await api.resumeInterview(sid, { learner_id: learnerId })
      const full = await api.getInterview(sid, learnerId)
      setSession(res.data)
      setCurrentTurn(res.data.current_turn)
      setReport(null)
      setTranscript(
        (full.data.turns || [])
          .filter((t) => t.response_text)
          .map((t) => ({
            ordinal: t.ordinal,
            prompt: t.prompt_text,
            evidence_ref: t.evidence_ref,
            answer: t.response_text,
            evaluation: t.evaluation,
          }))
      )
      await loadHistory(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDeleteSession = async (sid) => {
    setError(null)
    try {
      await api.deleteInterview(sid, learnerId)
      if (session?.session_id === sid) {
        setSession(null)
        setCurrentTurn(null)
        setTranscript([])
        setReport(null)
      }
      await loadHistory(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const effectiveTurns = session?.duration_turns || durationTurns

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-8">
      <ArcticTubesBackground className="p-6">
        <div className="bb-label-caps">Module 3 · Text-First Multilingual AI Interviews · Click Backdrop to Cycle Palette</div>
        <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Evidence-Anchored AI Interview</h1>
        <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
          Text-first multilingual interviews (English, Kannada, Hindi) anchored in your Proof Graph, resume claims, artifacts, and Hybrid RAG context — with optional consent-based voice, Binary Avatar, pause/resume, and explainable reports.
        </p>
      </ArcticTubesBackground>

      {/* Interview Configuration */}
      <div className="bb-dossier-card p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 items-end">
          <label className="text-xs space-y-1">
            <span className="bb-label-caps">Learner</span>
            <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
              {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
            </select>
          </label>
          <label className="text-xs space-y-1">
            <span className="bb-label-caps">Target Role</span>
            <select value={roleId} onChange={(e) => setRoleId(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
              {['J01', 'J02', 'J03', 'J04', 'J05'].map((id) => <option key={id} value={id}>{id}</option>)}
            </select>
          </label>
          <label className="text-xs space-y-1">
            <span className="bb-label-caps">Interview Type</span>
            <select value={interviewType} onChange={(e) => setInterviewType(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
              {INTERVIEW_TYPES.map(([val, lbl]) => <option key={val} value={val}>{lbl}</option>)}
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
            <span className="bb-label-caps">Difficulty</span>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
          <label className="text-xs space-y-1">
            <span className="bb-label-caps">Duration (Turns)</span>
            <select value={durationTurns} onChange={(e) => setDurationTurns(Number(e.target.value))} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
              {[2, 3, 4, 5, 6].map((n) => <option key={n} value={n}>{n} Questions</option>)}
            </select>
          </label>
          <label className="text-xs space-y-1">
            <span className="bb-label-caps">Interaction Mode</span>
            <select value={mode} onChange={(e) => setMode(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-2 font-data text-xs">
              <option value="text">Text-First (Recommended)</option>
              <option value="voice_optional">Optional Voice (Browser Speech)</option>
              <option value="avatar_assisted">Optional Voice + Binary Avatar</option>
            </select>
          </label>
          <button type="button" onClick={handleStart} className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">
            Start Interview
          </button>
        </div>

        <label className="inline-flex items-center gap-2 text-xs text-[var(--bb-ink-muted)]">
          <input type="checkbox" checked={voiceConsent} onChange={(e) => setVoiceConsent(e.target.checked)} />
          Explicit optional voice consent (enables browser Speech-to-Text & audio playback; accents, vocal pitch, and camera are NEVER scored)
        </label>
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
                <div className="bb-label-caps">
                  Turn {currentTurn.ordinal} of {effectiveTurns} · {(session.interview_type || interviewType).replaceAll('_', ' ')} · {session.status?.toUpperCase()}
                </div>
                <div className="font-data text-xs text-[var(--bb-ink-muted)]">Ref: {currentTurn.evidence_ref} · Session: {session.session_id}</div>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {session.status === 'paused' ? (
                <button type="button" onClick={() => handleResume()} className="bb-btn-cobalt px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                  <Play className="h-3.5 w-3.5" aria-hidden="true" /> Resume Session
                </button>
              ) : (
                <button type="button" onClick={handlePause} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                  <Pause className="h-3.5 w-3.5" aria-hidden="true" /> Pause
                </button>
              )}
              {mode !== 'text' && (
                <>
                  <button type="button" onClick={() => setMuted((m) => !m)} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                    {muted ? <VolumeX className="h-3.5 w-3.5" aria-hidden="true" /> : <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />}
                    {muted ? 'Unmute Audio' : 'Mute Audio'}
                  </button>
                  <button type="button" onClick={() => speakPrompt(currentTurn.prompt_text)} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                    Read Aloud
                  </button>
                  <button type="button" onClick={startVoiceInput} className="bb-btn-titanium px-2.5 py-1 text-xs inline-flex items-center gap-1 cursor-pointer">
                    <Mic className="h-3.5 w-3.5" aria-hidden="true" /> Dictate
                  </button>
                </>
              )}
            </div>
          </div>

          {session.inconsistency_notes?.length > 0 && (
            <div className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2.5 text-xs text-[var(--bb-ink-muted)]">
              <strong>Evidence Note:</strong> {session.inconsistency_notes[0].neutral_note}
            </div>
          )}

          <div className="rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 text-sm">
            {currentTurn.prompt_text}
          </div>

          <form onSubmit={handleRespond} className="space-y-3">
            <textarea
              rows={4}
              required
              disabled={session.status === 'paused'}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder={session.status === 'paused' ? 'Session paused — click Resume Session to continue.' : 'Type your response (or use optional voice dictation above)...'}
              className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 text-sm"
            />
            <button type="submit" disabled={session.status === 'paused'} className="bb-btn-cobalt px-4 py-2 text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer disabled:opacity-50">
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
        <section className="bb-dossier-card p-6 bg-[var(--bb-surface-attention)] space-y-4">
          <div className="flex flex-wrap justify-between items-start gap-2">
            <div>
              <div className="bb-label-caps">Explainable Interview Report · {report.interview_readiness?.replaceAll('_', ' ')}</div>
              <h2 className="font-editorial text-2xl font-semibold">
                Overall {report.overall_score_pct ?? Math.round((report.average_rubric_score / 4) * 100)}% ({report.average_rubric_score}/4 · Est. Level {report.estimated_proficiency_level})
              </h2>
              <div className="font-data text-xs mt-1">Evidence Receipt Minted: <strong>{report.receipt_id}</strong> · Confidence: {report.confidence} · Human Reviewed: No (AI + Deterministic Rubric)</div>
            </div>
          </div>

          {report.dimension_scores && (
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs">
              {Object.entries(report.dimension_scores).map(([k, v]) => (
                <div key={k} className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2">
                  <div className="text-[10px] uppercase text-[var(--bb-ink-subtle)]">{k.replaceAll('_', ' ')}</div>
                  <div className="font-data font-semibold text-sm">{v}/4</div>
                </div>
              ))}
            </div>
          )}

          {report.strengths?.length > 0 && <div className="text-xs"><strong>Strengths:</strong> {report.strengths.join('; ')}</div>}
          {report.improvement_areas?.length > 0 && <div className="text-xs"><strong>Improvement Areas:</strong> {report.improvement_areas.join('; ')}</div>}
          {report.recommended_lessons?.length > 0 && (
            <div className="text-xs">
              <strong>Recommended Practice:</strong>{' '}
              {report.recommended_lessons.map((l) => l.title).join(', ')} —{' '}
              <Link to="/journey" className="text-[var(--bb-cobalt-text)] underline">Open Learning Journey</Link>
            </div>
          )}
        </section>
      )}

      {/* Interview History & Measurable Improvement Comparison */}
      {historyData && (
        <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
          <div className="flex flex-wrap justify-between items-center gap-2">
            <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
              <History className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
              Interview History & Measurable Improvement ({historyData.completed_sessions}/{historyData.total_sessions} Completed)
            </h2>
            {historyData.latest_improvement_delta !== null && (
              <span className="font-data text-xs rounded-[4px] border border-[var(--bb-border-strong)] px-2.5 py-1">
                Recent Score Delta: {historyData.latest_improvement_delta >= 0 ? `+${historyData.latest_improvement_delta}` : historyData.latest_improvement_delta}
              </span>
            )}
          </div>

          {historyData.repeated_mistakes?.length > 0 && (
            <div className="bb-dossier-card p-3 text-xs">
              <span className="bb-label-caps">Repeated Focus Areas Across Sessions: </span>
              {historyData.repeated_mistakes.map((m) => `${m.area} (${m.occurrences}x)`).join(' · ')}
            </div>
          )}

          <div className="space-y-2">
            {(historyData.sessions || []).length === 0 ? (
              <p className="text-xs text-[var(--bb-ink-muted)]">No previous interviews recorded for {learnerId} yet.</p>
            ) : (
              historyData.sessions.map((s) => (
                <div key={s.session_id} className="bb-dossier-card p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div>
                    <div className="font-semibold">
                      {s.interview_type?.replaceAll('_', ' ').toUpperCase()} ({s.language.toUpperCase()} · {s.difficulty}) — {s.status.toUpperCase()}
                    </div>
                    <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">
                      {s.session_id} · Turns: {s.turns_count} {s.average_rubric_score !== null ? `· Score: ${s.average_rubric_score}/4` : ''} {s.receipt_id ? `· Receipt: ${s.receipt_id}` : ''}
                    </div>
                  </div>
                  <div className="flex gap-2">
                    {s.status !== 'completed' && (
                      <button type="button" onClick={() => handleResume(s.session_id)} className="bb-btn-cobalt px-2.5 py-1 text-xs cursor-pointer">
                        Resume
                      </button>
                    )}
                    {s.status === 'completed' && s.report && (
                      <button type="button" onClick={() => setReport(s.report)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                        View Report
                      </button>
                    )}
                    <button type="button" onClick={() => handleDeleteSession(s.session_id)} aria-label={`Delete session ${s.session_id}`} className="bb-btn-titanium px-2.5 py-1 text-xs text-[var(--bb-coral-ink)] inline-flex items-center gap-1 cursor-pointer">
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" /> Delete
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>
      )}
    </div>
  )
}
