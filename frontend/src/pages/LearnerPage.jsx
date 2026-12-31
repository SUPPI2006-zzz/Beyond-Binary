import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Upload, ArrowRight, FileText } from 'lucide-react'
import { api } from '../services/api'
import { EvidenceConstellation } from '../components/EvidenceConstellation'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton, SegmentedMeter, SkeletonSwap } from '../components/MotionPrimitives'
import { SquashToggle, HoldToConfirmButton } from '../components/InteractiveControls'
import { useMotionMode } from '../context/MotionContext'
import { motion } from 'motion/react'
import { StackingCardsDeck } from '../components/arctic/ArcticScrollStages'

const SAMPLE_RESUME = `Summary
Junior Python developer focused on clean backend APIs and SQL databases.

Skills
Python, SQL, Git, Debugging, Data structures

Projects
- Built a student attendance API using Flask and SQLite, reducing manual tracking time by 35%.
- Wrote 12 pytest checks for endpoint validation.

Education
B.E. Computer Science, Local Engineering College`

export default function LearnerPage() {
  const { mode, config } = useMotionMode()
  const [learnerId, setLearnerId] = useState('L050')
  const [roleId, setRoleId] = useState('J01')
  const [roles, setRoles] = useState([])
  const [skillsData, setSkillsData] = useState(null)
  const [gapData, setGapData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [resumeText, setResumeText] = useState(SAMPLE_RESUME)
  const [resumeFile, setResumeFile] = useState(null)
  const [ocrCaps, setOcrCaps] = useState(null)
  const [ocrFallbackText, setOcrFallbackText] = useState('')
  const [needsOcrRetry, setNeedsOcrRetry] = useState(false)
  const [manualCorrectionMode, setManualCorrectionMode] = useState(false)
  const [atsResult, setAtsResult] = useState(null)
  const [atsState, setAtsState] = useState('idle')
  const [atsError, setAtsError] = useState(null)

  const [jobMatches, setJobMatches] = useState([])
  const [applications, setApplications] = useState([])
  const [inbox, setInbox] = useState(null)
  const [inboxMsgMap, setInboxMsgMap] = useState({})
  const [resumeHistory, setResumeHistory] = useState([])
  const [sharingMsg, setSharingMsg] = useState(null)
  const [discoverable, setDiscoverable] = useState(true)
  const [blindReview, setBlindReview] = useState(false)

  useEffect(() => {
    api.roles()
      .then((res) => setRoles(res.data || []))
      .catch(() => {})
    api.ocrCapabilities()
      .then((res) => setOcrCaps(res.data || null))
      .catch(() => {})
  }, [])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)
    Promise.all([
      api.learnerSkills(learnerId),
      api.skillGapAnalyze({ learner_id: learnerId, role_id: roleId }),
      api.learnerJobMatches(learnerId),
      api.learnerApplications(learnerId),
      api.learnerResumes(learnerId),
      api.learnerRecruitmentInbox(learnerId).catch(() => ({ data: null })),
    ])
      .then(([skRes, gapRes, jmRes, appRes, rhRes, ibRes]) => {
        if (!active) return
        setSkillsData(skRes.data)
        setGapData(gapRes.data)
        setJobMatches(jmRes.data?.job_matches || [])
        setApplications(appRes.data || [])
        setResumeHistory(rhRes.data || [])
        setInbox(ibRes?.data || null)
      })
      .catch((err) => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [learnerId, roleId])

  const refreshInbox = async () => {
    const [appRes, ibRes] = await Promise.all([
      api.learnerApplications(learnerId),
      api.learnerRecruitmentInbox(learnerId).catch(() => ({ data: null })),
    ])
    setApplications(appRes.data || [])
    setInbox(ibRes?.data || null)
  }

  const handleApplyJob = async (jobId) => {
    try {
      await api.applyJob(jobId, { learner_id: learnerId, cover_note: 'Applied via Learner Dossier' })
      await refreshInbox()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleWithdrawApp = async (appId) => {
    try {
      await api.updateApplication(appId, { learner_id: learnerId, status: 'withdrawn' })
      await refreshInbox()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleConfirmSchedule = async (schedId) => {
    try {
      await api.updateSchedule(schedId, { status: 'confirmed' })
      await refreshInbox()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleRespondOffer = async (offerId, nextStatus) => {
    try {
      await api.respondOffer(offerId, { learner_id: learnerId, status: nextStatus })
      await refreshInbox()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleReplyMessage = async (appId) => {
    const body = (inboxMsgMap[appId] || '').trim()
    if (!body) return
    try {
      await api.sendAppMessage(appId, { sender_role: 'learner', sender_id: learnerId, body })
      setInboxMsgMap((p) => ({ ...p, [appId]: '' }))
      await refreshInbox()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleDeleteResume = async (rid) => {
    try {
      await api.deleteResume(rid, learnerId)
      const rhRes = await api.learnerResumes(learnerId)
      setResumeHistory(rhRes.data || [])
    } catch (err) {
      setError(err.message)
    }
  }

  const handleUpdateSharing = async (nextDiscoverable, nextBlind) => {
    try {
      await api.updateSharing(learnerId, { discoverable: nextDiscoverable, blind_review: nextBlind })
      setDiscoverable(nextDiscoverable)
      setBlindReview(nextBlind)
      setSharingMsg('Sharing preferences updated.')
    } catch (err) {
      setSharingMsg(err.message)
    }
  }

  const handleAnalyzeText = async (e) => {
    e.preventDefault()
    setAtsState('loading')
    setAtsError(null)
    setNeedsOcrRetry(false)
    try {
      const res = await api.analyzeResumeText({ learner_id: learnerId, target_role_id: roleId, text: resumeText })
      setAtsResult(res.data)
      setAtsState('success')
      const [skRes, rhRes] = await Promise.all([api.learnerSkills(learnerId), api.learnerResumes(learnerId)])
      setSkillsData(skRes.data)
      setResumeHistory(rhRes.data || [])
    } catch (err) {
      setAtsError(err.message)
      setAtsState('error')
    }
  }

  const handleCorrectStoredResume = async () => {
    if (!atsResult?.id) return
    setAtsState('loading')
    setAtsError(null)
    try {
      const res = await api.correctResume(atsResult.id, {
        learner_id: learnerId,
        target_role_id: roleId,
        corrected_text: resumeText,
      })
      setAtsResult(res.data)
      setManualCorrectionMode(false)
      setAtsState('success')
      const [skRes, rhRes] = await Promise.all([api.learnerSkills(learnerId), api.learnerResumes(learnerId)])
      setSkillsData(skRes.data)
      setResumeHistory(rhRes.data || [])
    } catch (err) {
      setAtsError(err.message)
      setAtsState('error')
    }
  }

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setResumeFile(file)
    setAtsState('loading')
    setAtsError(null)
    setNeedsOcrRetry(false)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('learner_id', learnerId)
      fd.append('target_role_id', roleId)
      const res = await api.analyzeResumeFile(fd)
      setAtsResult(res.data)
      setAtsState('success')
      const [skRes, rhRes] = await Promise.all([api.learnerSkills(learnerId), api.learnerResumes(learnerId)])
      setSkillsData(skRes.data)
      setResumeHistory(rhRes.data || [])
    } catch (err) {
      setAtsError(err.message)
      setAtsState('error')
      const reason = err?.payload?.error?.reason
      if (reason === 'ocr_unavailable_or_empty' || reason === 'scanned_pdf_no_text' || /\.(png|jpe?g|webp|pdf)$/i.test(file.name)) {
        setNeedsOcrRetry(true)
      }
    }
  }

  const handleOcrRetry = async () => {
    if (!resumeFile || !ocrFallbackText.trim()) return
    setAtsState('loading')
    setAtsError(null)
    try {
      const fd = new FormData()
      fd.append('file', resumeFile)
      fd.append('learner_id', learnerId)
      fd.append('target_role_id', roleId)
      fd.append('ocr_text_fallback', ocrFallbackText)
      const res = await api.analyzeResumeFile(fd)
      setAtsResult(res.data)
      setResumeText(ocrFallbackText)
      setNeedsOcrRetry(false)
      setAtsState('success')
      const [skRes, rhRes] = await Promise.all([api.learnerSkills(learnerId), api.learnerResumes(learnerId)])
      setSkillsData(skRes.data)
      setResumeHistory(rhRes.data || [])
    } catch (err) {
      setAtsError(err.message)
      setAtsState('error')
    }
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-10">
      {/* Header ledger */}
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Section 02 · Synthetic Demo Dossier</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Learner Dossier</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-xl">
            Resume claims stay separate from confirmed demonstrated evidence. Switch synthetic learner or target role to inspect live gap alignment.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex flex-col gap-1 text-xs">
            <span className="bb-label-caps">Learner ID</span>
            <select
              value={learnerId}
              onChange={(e) => setLearnerId(e.target.value)}
              className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 font-data text-xs"
            >
              {['L050', 'L030', 'L016', 'L001', 'L002', 'L005'].map((id) => (
                <option key={id} value={id}>{id}</option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-xs">
            <span className="bb-label-caps">Target Role</span>
            <select
              value={roleId}
              onChange={(e) => setRoleId(e.target.value)}
              className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs"
            >
              {(roles.length ? roles : [{ id: 'J01', title: 'Junior Software Developer' }]).map((r) => (
                <option key={r.id} value={r.id}>{r.id} — {r.title}</option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-4 text-sm">
          {error}
        </div>
      )}

      {/* Key readiness metrics row (ruled ledger, not boxed card grid) */}
      <SkeletonSwap
        loading={loading}
        skeleton={<div className="h-20 bg-[var(--bb-surface)] rounded-[4px]" />}
      >
        {gapData && (
          <div className="grid grid-cols-2 md:grid-cols-4 divide-y md:divide-y-0 md:divide-x divide-[var(--bb-border)] border-y border-[var(--bb-border)] py-4">
            <div className="px-3 py-2">
              <div className="bb-label-caps">Confirmed Readiness</div>
              <div className="font-data text-3xl font-semibold mt-1">{gapData.confirmed_readiness}%</div>
            </div>
            <div className="px-3 py-2">
              <div className="bb-label-caps">Provisional Estimate</div>
              <div className="font-data text-3xl font-semibold mt-1 text-[var(--bb-violet)]">{gapData.provisional_readiness}%</div>
            </div>
            <div className="px-3 py-2">
              <div className="bb-label-caps">Requirements Satisfied</div>
              <div className="font-data text-3xl font-semibold mt-1">{gapData.requirements_satisfied} / {gapData.total_requirements}</div>
            </div>
            <div className="px-3 py-2">
              <div className="bb-label-caps">Demonstrated Skills</div>
              <div className="font-data text-3xl font-semibold mt-1">{skillsData?.demonstrated_skills?.length || 0}</div>
            </div>
          </div>
        )}
      </SkeletonSwap>

      {/* Evidence Constellation */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold">Evidence Constellation</h2>
          <Link to="/assessment" className="inline-flex items-center gap-1 text-xs font-data text-[var(--bb-violet)] no-underline">
            <span>Add new evidence via assessment</span>
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
        <EvidenceConstellation
          demonstrated={skillsData?.demonstrated_skills || []}
          resumeClaims={skillsData?.resume_claimed_skills || []}
        />
      </section>

      {/* Skill Gap Alignment (segmented meters, animates on role change) */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold">Skill Gap Alignment · {roleId}</h2>
          <span className="font-data text-xs text-[var(--bb-ink-muted)]">Exact 0–4 scale · Gaps shown as empty dashed slots</span>
        </div>
        <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
          {(gapData?.skills || []).map((sk) => {
            const state =
              sk.status === 'requirement_satisfied'
                ? 'confirmed'
                : sk.status === 'limited_confidence_awaiting_confirmation'
                  ? 'provisional'
                  : sk.demonstrated_level > 0
                    ? 'provisional'
                    : 'missing'
            return (
              <motion.div
                key={`${roleId}-${sk.skill_id}`}
                layout={mode !== 'lite'}
                transition={config.spring}
                className="py-3 grid grid-cols-1 md:grid-cols-12 gap-3 items-center"
              >
                <div className="md:col-span-4">
                  <div className="font-medium text-sm">{sk.name} <span className="font-data text-xs text-[var(--bb-ink-subtle)]">({sk.skill_id})</span></div>
                  <div className="mt-1">
                    <SplitMark state={state === 'missing' ? 'missing' : state} showLabel label={sk.status.replaceAll('_', ' ')} size={14} />
                  </div>
                </div>
                <div className="md:col-span-4">
                  <div className="bb-label-caps text-[10px] mb-1">Demonstrated vs Required ({sk.required_level})</div>
                  <SegmentedMeter value={sk.demonstrated_level} max={4} state={state} label={`${sk.name} demonstrated`} />
                </div>
                <div className="md:col-span-4 text-xs text-[var(--bb-ink-muted)]">
                  <div>Gap: <span className="font-data font-medium text-[var(--bb-ink)]">{sk.skill_gap}</span></div>
                  <p className="mt-0.5">{sk.explanation}</p>
                </div>
              </motion.div>
            )
          })}
        </div>
      </section>

      {/* Resume Upload & ATS Analysis */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 pt-4 border-t border-[var(--bb-border)]">
        <div className="lg:col-span-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="bb-label-caps">Phase 1 & 2 · Resume Intelligence</div>
            {ocrCaps && (
              <span className="font-data text-[10px] px-2 py-0.5 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)]">
                {ocrCaps.live_ocr_ready ? 'Live Tesseract OCR Ready' : 'OCR Transcript Fallback Mode Ready'}
              </span>
            )}
          </div>
          <h2 className="font-editorial text-2xl font-semibold">Resume, OCR & ATS Compatibility</h2>
          <p className="text-xs text-[var(--bb-ink-muted)]">
            Upload PDF, DOCX, TXT, or resume images (PNG/JPG/WEBP, max 5 MB) or edit text directly. Extracted skills remain <span className="font-data">self-reported (resume_claimed)</span> until independently verified via assessments or Project Defence.
          </p>
          <form onSubmit={handleAnalyzeText} className="space-y-3">
            <textarea
              value={resumeText}
              onChange={(e) => setResumeText(e.target.value)}
              rows={7}
              aria-label="Resume text input"
              className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 font-data text-xs"
            />
            <div className="flex flex-wrap items-center gap-3">
              <ProgressButton type="submit" state={atsState} loadingLabel="Analyzing…">
                Analyze pasted text
              </ProgressButton>
              <label className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]">
                <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{resumeFile ? resumeFile.name : 'Upload PDF / DOCX / TXT / Image'}</span>
                <input type="file" accept=".pdf,.docx,.txt,.png,.jpg,.jpeg,.webp" onChange={handleFileUpload} className="sr-only" />
              </label>
              {atsResult?.id && (
                <button
                  type="button"
                  onClick={() => setManualCorrectionMode((v) => !v)}
                  className="rounded-[4px] border border-[var(--bb-border-strong)] px-2.5 py-2 text-xs font-data cursor-pointer hover:bg-[var(--bb-surface)]"
                >
                  {manualCorrectionMode ? 'Cancel Correction' : 'Correct & Retry'}
                </button>
              )}
              <Link to="/journey" className="text-xs font-data text-[var(--bb-cobalt-text)] no-underline hover:underline">
                Open Claim-to-Evidence Hub →
              </Link>
            </div>
            {manualCorrectionMode && atsResult?.id && (
              <div className="rounded-[4px] border border-[var(--bb-cobalt)] bg-[var(--bb-surface)] p-3 space-y-2 text-xs">
                <div className="bb-label-caps">Manual Correction for {atsResult.id}</div>
                <p className="text-[var(--bb-ink-muted)]">Edit the extracted text above to correct skills, education, or project details, then save & re-run extraction.</p>
                <button type="button" onClick={handleCorrectStoredResume} className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">
                  Save Corrected Extraction
                </button>
              </div>
            )}
            {needsOcrRetry && (
              <div className="rounded-[4px] border border-[var(--bb-amber)] bg-[var(--bb-surface-attention)] p-3 space-y-2 text-xs">
                <div className="font-semibold">Scanned PDF / Image OCR Fallback</div>
                <p className="text-[var(--bb-ink-muted)]">
                  Live Tesseract binary is unavailable or the file has no selectable text. Paste or confirm your transcript below and retry safely:
                </p>
                <textarea
                  rows={3}
                  value={ocrFallbackText}
                  onChange={(e) => setOcrFallbackText(e.target.value)}
                  placeholder="Confirm extracted text from image/scanned resume..."
                  className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-2 font-data text-xs"
                />
                <button type="button" onClick={handleOcrRetry} className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">
                  Retry OCR with Confirmed Transcript
                </button>
              </div>
            )}
            {atsError && <div role="alert" className="text-xs text-[var(--bb-coral-ink)]">{atsError}</div>}
          </form>
        </div>

        <div className="lg:col-span-6">
          {atsResult ? (
            <div className="border border-[var(--bb-border-strong)] rounded-[4px] bg-[var(--bb-surface)] p-4 space-y-3">
              <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2">
                <span className="bb-label-caps flex items-center gap-1"><FileText className="h-3.5 w-3.5" /> {atsResult.score_breakdown?.metric_name || 'ATS Result'}</span>
                <span className="font-data text-2xl font-semibold">{atsResult.overall_score ?? '—'} / 100</span>
              </div>
              <div className="space-y-1.5">
                {(atsResult.score_breakdown?.components || []).map((c) => (
                  <div key={c.component} className="flex items-center justify-between text-xs border-b border-[var(--bb-border)] pb-1">
                    <span>{c.label}</span>
                    <span className="font-data">{c.score} / {c.max_score}</span>
                  </div>
                ))}
              </div>
              <div className="text-xs space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-[var(--bb-ink-muted)]">
                  <strong>Self-reported claims ({(atsResult.extracted_skills || []).length}):</strong>
                  <span className="font-data text-[10px]">
                    Duplicates collapsed: {atsResult.extracted_info?.duplicate_mentions_collapsed_count || 0}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(atsResult.extracted_skills || []).map((s) => (
                    <span key={s.skill_id} className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-0.5 font-data text-[10px]">
                      {s.skill_id} {s.name} · {s.match_type} ({Math.round((s.confidence ?? 0.78) * 100)}%)
                    </span>
                  ))}
                </div>
                {(atsResult.extracted_info?.sections_detected || []).length > 0 && (
                  <div className="text-[11px] text-[var(--bb-ink-muted)]">
                    <strong>Structured sections:</strong> {atsResult.extracted_info.sections_detected.join(', ')}
                    {atsResult.extracted_info?.education?.length ? ` · Edu (${atsResult.extracted_info.education.length})` : ''}
                    {atsResult.extracted_info?.projects?.length ? ` · Projects (${atsResult.extracted_info.projects.length})` : ''}
                    {atsResult.extracted_info?.certifications?.length ? ` · Certs (${atsResult.extracted_info.certifications.length})` : ''}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="border border-dashed border-[var(--bb-border-strong)] rounded-[4px] p-6 text-sm text-[var(--bb-ink-muted)]">
              Submit text or upload a document to inspect Beyond Binary&apos;s explainable ATS compatibility breakdown.
            </div>
          )}
          {resumeHistory.length > 0 && (
            <div className="mt-4 space-y-1.5 border-t border-[var(--bb-border)] pt-3">
              <div className="bb-label-caps">Saved Resume History</div>
              {resumeHistory.slice(0, 4).map((rh) => (
                <div key={rh.id} className="flex items-center justify-between text-xs font-data border-b border-[var(--bb-border)] pb-1">
                  <span>{rh.id} · {rh.target_role_id || 'any'} · {rh.overall_score ?? '—'}</span>
                  <HoldToConfirmButton onConfirm={() => handleDeleteResume(rh.id)}>
                    Hold to delete
                  </HoldToConfirmButton>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Sharing Preferences & Job Discovery */}
      <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-editorial text-2xl font-semibold">Job Discovery & Applications</h2>
          <div className="flex flex-wrap items-center gap-4 text-xs">
            <SquashToggle
              id="learner-discoverable"
              checked={discoverable}
              onChange={(val) => handleUpdateSharing(val, blindReview)}
              label="Discoverable"
            />
            <SquashToggle
              id="learner-blind"
              checked={blindReview}
              onChange={(val) => handleUpdateSharing(discoverable, val)}
              label="Blind-review"
            />
            {sharingMsg && <span className="font-data text-[11px] text-[var(--bb-emerald-ink)]">{sharingMsg}</span>}
          </div>
        </div>
        <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
          {jobMatches.slice(0, 5).map(({ job, compatibility }) => {
            const existingApp = applications.find((a) => a.posting_id === job.id && a.status !== 'withdrawn')
            return (
              <div key={job.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-medium">{job.title} <span className="font-data text-xs text-[var(--bb-ink-subtle)]">({job.id})</span></div>
                  <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">{job.organization} · {job.location} · {job.work_mode} · [Demo]</div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-data text-sm font-semibold">{compatibility.overall_compatibility}%</span>
                  {existingApp ? (
                    <button type="button" onClick={() => handleWithdrawApp(existingApp.id)} className="rounded-[4px] border border-[var(--bb-coral)] px-2.5 py-1 text-xs text-[var(--bb-coral-ink)] cursor-pointer">
                      Withdraw ({existingApp.status})
                    </button>
                  ) : (
                    <button type="button" onClick={() => handleApplyJob(job.id)} className="rounded-[4px] bg-[var(--bb-violet)] px-3 py-1 text-xs font-medium text-[var(--bb-violet-ink)] cursor-pointer">
                      Apply
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Phase 5: Learner Recruitment Inbox (Timeline, Schedules, Messages, Offers, Rejection Feedback) */}
      <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold">Learner Recruitment Inbox</h2>
          {inbox && (
            <div className="font-data text-xs text-[var(--bb-ink-muted)]">
              Applications: {inbox.applications_count} · Pending Offers: {inbox.pending_offers_count} · Upcoming Interviews: {inbox.upcoming_interviews_count}
            </div>
          )}
        </div>
        {(inbox?.applications || []).length === 0 ? (
          <p className="text-xs text-[var(--bb-ink-muted)]">No active application threads yet. Apply to a demo role above to track interviews, messages, and offers.</p>
        ) : (
          <div className="space-y-3">
            {inbox.applications.map((item) => (
              <div key={item.application_id} className="bb-dossier-card p-4 space-y-3 text-xs">
                <div className="flex flex-wrap justify-between items-center gap-2">
                  <div>
                    <div className="font-semibold text-sm">{item.title} <span className="font-data text-xs text-[var(--bb-ink-subtle)]">({item.application_id})</span></div>
                    <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">{item.location} · {item.work_mode} · Stage: <strong>{item.pipeline_stage}</strong></div>
                  </div>
                  {item.status !== 'withdrawn' && (
                    <button type="button" onClick={() => handleWithdrawApp(item.application_id)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                      Withdraw Application
                    </button>
                  )}
                </div>

                {item.schedules?.length > 0 && (
                  <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2.5 space-y-1">
                    <div className="bb-label-caps">Scheduled Interviews</div>
                    {item.schedules.map((s) => (
                      <div key={s.schedule_id} className="flex flex-wrap justify-between items-center gap-2 font-data text-[11px]">
                        <span>{s.scheduled_for} ({s.duration_minutes}m · {s.format}) — <strong>{s.status}</strong></span>
                        <div className="flex gap-2">
                          {s.status === 'proposed' && (
                            <button type="button" onClick={() => handleConfirmSchedule(s.schedule_id)} className="bb-btn-cobalt px-2 py-0.5 text-[11px] cursor-pointer">
                              Confirm
                            </button>
                          )}
                          <a href={`/api/schedules/${s.schedule_id}/ics`} className="underline text-[var(--bb-cobalt-text)]">
                            Download .ics
                          </a>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {item.offer && (
                  <div className="rounded border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-2.5 flex flex-wrap justify-between items-center gap-2">
                    <div className="font-data">
                      <strong>Demo Offer ({item.offer.status}):</strong> {item.offer.salary_offered} {item.offer.currency} · Start: {item.offer.start_date}
                    </div>
                    {item.offer.status === 'extended' && (
                      <div className="flex gap-2">
                        <button type="button" onClick={() => handleRespondOffer(item.offer.offer_id, 'accepted')} className="bb-btn-cobalt px-2.5 py-1 text-xs cursor-pointer">Accept Offer</button>
                        <button type="button" onClick={() => handleRespondOffer(item.offer.offer_id, 'declined')} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">Decline</button>
                      </div>
                    )}
                  </div>
                )}

                {item.rejection_feedback && (
                  <div className="rounded border border-[var(--bb-amber)] p-2.5 space-y-1">
                    <div className="font-semibold">Constructive Rejection Feedback</div>
                    <p className="text-[var(--bb-ink-muted)]">{item.rejection_feedback.summary}</p>
                    <Link to="/roadmap" className="text-[var(--bb-cobalt-text)] underline">Open Personalized Roadmap →</Link>
                  </div>
                )}

                <div className="space-y-1.5 border-t border-[var(--bb-border)] pt-2">
                  {(item.messages || []).map((m) => (
                    <div key={m.message_id} className="font-data text-[11px]">
                      <strong>{m.sender_role}:</strong> {m.body}
                    </div>
                  ))}
                  <div className="flex gap-2">
                    <input
                      value={inboxMsgMap[item.application_id] || ''}
                      onChange={(e) => setInboxMsgMap((p) => ({ ...p, [item.application_id]: e.target.value }))}
                      placeholder="Reply to recruiter..."
                      className="flex-1 rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1 text-xs"
                    />
                    <button type="button" onClick={() => handleReplyMessage(item.application_id)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                      Send Reply
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="space-y-3">
        <div className="bb-label-caps">Sticky Evidence Milestones · Scroll Deck</div>
        <StackingCardsDeck
          cards={[
            { id: 'd1', badge: 'Stage 01', title: 'Resume Claim Extraction', meta: 'Unverified', body: 'Normalized skills and duplicate detection prepare claims for practical verification.' },
            { id: 'd2', badge: 'Stage 02', title: 'Adaptive Assessment & Labs', meta: 'Provisional -> Confirmed', body: 'Rasch IRT, Parsons code ordering, and virtual laboratories test applied problem-solving.' },
            { id: 'd3', badge: 'Stage 03', title: 'Signed Skill Passport', meta: 'Ed25519 Verified', body: 'Immutable Evidence Receipts and Proof Freshness tracking back every issued credential.' },
          ]}
        />
      </section>
    </div>
  )
}
