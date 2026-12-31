import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Compass,
  Code2,
  ShieldAlert,
  Flame,
  Award,
  Github,
  Globe,
  FileCheck,
  RefreshCw,
  GitBranch,
  History,
  Upload,
} from 'lucide-react'
import { api } from '../services/api'
import { OfflineLearningPanel } from '../components/OfflineLearningPanel'
import { MeasuredHorizontalRail, ScrollJourneyLine } from '../components/arctic/ArcticScrollStages'

function splitCsv(raw) {
  return String(raw || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
}

export default function JourneyHubPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [nextActions, setNextActions] = useState(null)
  const [progress, setProgress] = useState(null)
  const [claims, setClaims] = useState(null)
  const [dashboard, setDashboard] = useState(null)
  const [ocrCaps, setOcrCaps] = useState(null)
  const [defenceHistory, setDefenceHistory] = useState([])
  const [engagement, setEngagement] = useState(null)
  const [leaderboard, setLeaderboard] = useState([])
  const [posts, setPosts] = useState([])

  // Phase 3: Adaptive Weekly Planner, 13-Track Curriculum & Virtual Lab Workbench
  const [planner, setPlanner] = useState(null)
  const [tracksMeta, setTracksMeta] = useState([])
  const [weeklyHours, setWeeklyHours] = useState(6)
  const [trackFilter, setTrackFilter] = useState('ALL')
  const [levelFilter, setLevelFilter] = useState('all')
  const [typeFilter, setTypeFilter] = useState('all')
  const [moduleQuery, setModuleQuery] = useState('')
  const [activeModule, setActiveModule] = useState(null)
  const [modSubmission, setModSubmission] = useState('')
  const [labInputs, setLabInputs] = useState({})
  const [modEval, setModEval] = useState(null)
  const [modMsg, setModMsg] = useState(null)

  // Editable GitHub manifest state
  const [editingArtId, setEditingArtId] = useState(null)
  const [githubUrl, setGithubUrl] = useState('https://github.com/demo-learner/flask-sql-api')
  const [ghLanguages, setGhLanguages] = useState('Python, SQL')
  const [ghFiles, setGhFiles] = useState('app.py, tests/test_api.py, README.md, requirements.txt')
  const [ghDeps, setGhDeps] = useState('flask, sqlalchemy, pytest')
  const [ghSummary, setGhSummary] = useState('Flask SQL REST API with automated pytest coverage')
  const [ghOwnership, setGhOwnership] = useState('sole_author')
  const [ghSkills, setGhSkills] = useState('S01, S05, S09')
  const [ghHasTests, setGhHasTests] = useState(true)
  const [ghHasReadme, setGhHasReadme] = useState(true)
  const [ghFetchLive, setGhFetchLive] = useState(false)
  const [ghConsent, setGhConsent] = useState(false)

  // Editable Portfolio state
  const [portfolioUrl, setPortfolioUrl] = useState('https://demo-learner.example.dev')
  const [pfTitle, setPfTitle] = useState('Responsive SQL Analytics Portfolio')
  const [pfDeployedUrl, setPfDeployedUrl] = useState('https://analytics.demo-learner.example.dev')
  const [pfScreenshot, setPfScreenshot] = useState('architecture-preview.png')
  const [pfSummary, setPfSummary] = useState('Built HTML/CSS responsive portfolio and SQL analytics dashboard')
  const [pfSkills, setPfSkills] = useState('S03, S05')

  // Editable Certificate state
  const [certTitle, setCertTitle] = useState('SQL Foundations')
  const [certIssuer, setCertIssuer] = useState('OpenLearn Demo')
  const [certCredId, setCertCredId] = useState('')
  const [certUrl, setCertUrl] = useState('https://openlearn.example.org/cert/demo')
  const [certIssueDate, setCertIssueDate] = useState('2026-01-15')
  const [certExpiryDate, setCertExpiryDate] = useState('')
  const [certSkills, setCertSkills] = useState('S05')
  const [certFile, setCertFile] = useState(null)

  // Project Defence state
  const [defTitle, setDefTitle] = useState('Attendance & Analytics API')
  const [defSummary, setDefSummary] = useState('Flask backend with SQLite queries and pytest unit tests')
  const [defSkills, setDefSkills] = useState('S01, S05')
  const [defArtifactId, setDefArtifactId] = useState('')
  const [defLanguage, setDefLanguage] = useState('en')
  const [defence, setDefence] = useState(null)
  const [defAnswers, setDefAnswers] = useState({})
  const [defFollowUpNote, setDefFollowUpNote] = useState(null)
  const [defResult, setDefResult] = useState(null)

  // Community post
  const [postTitle, setPostTitle] = useState('')
  const [postBody, setPostBody] = useState('')
  const [statusMsg, setStatusMsg] = useState(null)
  const [error, setError] = useState(null)

  const refresh = useCallback(async (lid) => {
    setError(null)
    try {
      const [na, pr, cl, eng, lb, cp, dash, defHist, pl, modRes] = await Promise.all([
        api.journeyNextAction(lid),
        api.journeyProgress(lid),
        api.classifiedClaims(lid),
        api.engagementProfile(lid),
        api.engagementLeaderboard(),
        api.communityPosts(),
        api.claimsDashboard(lid).catch(() => ({ data: null })),
        api.projectDefenceHistory(lid).catch(() => ({ data: [] })),
        api.journeyPlanner(lid, weeklyHours).catch(() => ({ data: null })),
        api.journeyModules().catch(() => ({ meta: { tracks: [] } })),
      ])
      setNextActions(na.data)
      setProgress(pr.data)
      setClaims(cl.data)
      setEngagement(eng.data)
      setLeaderboard(lb.data || [])
      setPosts(cp.data || [])
      setDashboard(dash?.data || null)
      setDefenceHistory(Array.isArray(defHist?.data) ? defHist.data : [])
      setPlanner(pl?.data || null)
      setTracksMeta(modRes?.meta?.tracks || [])
    } catch (err) {
      setError(err.message)
    }
  }, [weeklyHours])

  useEffect(() => {
    api.ocrCapabilities().then((r) => setOcrCaps(r.data || null)).catch(() => {})
  }, [])

  useEffect(() => {
    refresh(learnerId)
  }, [learnerId, refresh])

  const openModuleWorkspace = (m) => {
    setActiveModule(m)
    setModEval(m.last_evaluation || null)
    const spec = m.content?.lab_spec
    if (spec?.starter_code) {
      setModSubmission(spec.starter_code)
    } else if (m.content?.starter_code) {
      setModSubmission(m.content.starter_code)
    } else {
      setModSubmission('')
    }
    const initInputs = {}
    ;(spec?.fields || []).forEach((f) => {
      initInputs[f.key] = ''
    })
    setLabInputs(initInputs)
  }

  const handleCompleteModule = async (e, action = 'complete') => {
    if (e) e.preventDefault()
    if (!activeModule) return
    const hasInputs = Object.values(labInputs).some((v) => String(v || '').trim())
    if (action === 'complete' && !modSubmission.trim() && !hasInputs) return
    setError(null)
    try {
      const spec = activeModule.content?.lab_spec
      const payload = {
        learner_id: learnerId,
        action,
        submission_text: modSubmission,
        code: spec?.starter_code ? modSubmission : '',
        lab_inputs: labInputs,
      }
      const res = await api.completeModule(activeModule.module_id, payload)
      if (action === 'reset') {
        setModMsg(`Reset ${activeModule.title} for a clean retry.`)
        setModEval(null)
        openModuleWorkspace(activeModule)
      } else if (action === 'save_draft') {
        setModMsg(`Saved in-progress draft for ${activeModule.title} to your adaptive planner.`)
      } else {
        setModEval(res.data)
        setModMsg(
          `${activeModule.title}: ${res.data.passed ? 'Passed' : 'Recorded'} (${res.data.score}%, mode: ${res.data.execution_mode || 'rubric'}).`
        )
      }
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleToggleSocial = async (socialEnabled, optInLb) => {
    setError(null)
    try {
      await api.updateEngagementPreferences(learnerId, {
        social_features_enabled: socialEnabled,
        opt_in_leaderboard: optInLb,
      })
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleVerifyGithub = async (e) => {
    e.preventDefault()
    setError(null)
    setStatusMsg(null)
    const body = {
      learner_id: learnerId,
      github_url: githubUrl,
      claimed_skills: splitCsv(ghSkills),
      repo_manifest: {
        languages: splitCsv(ghLanguages),
        files: splitCsv(ghFiles),
        dependencies: splitCsv(ghDeps),
        ownership_role: ghOwnership,
        has_tests: ghHasTests,
        has_readme: ghHasReadme,
        summary: ghSummary,
      },
      fetch_live: ghFetchLive,
      external_consent_granted: ghConsent,
    }
    try {
      const res = editingArtId
        ? await api.updateArtifact(editingArtId, body)
        : await api.verifyGithub(body)
      setEditingArtId(null)
      setStatusMsg(
        `GitHub ${res.data.verification_status.toUpperCase()} (${res.data.verification_mode}, score ${res.data.corroboration_score})` +
          (res.data.details?.live_fetch_error ? ` · Live fallback note: ${res.data.details.live_fetch_error}` : '')
      )
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleVerifyPortfolio = async (e) => {
    e.preventDefault()
    setError(null)
    setStatusMsg(null)
    const body = {
      learner_id: learnerId,
      portfolio_url: portfolioUrl,
      project_summaries: [pfSummary],
      projects: [
        {
          title: pfTitle,
          deployed_url: pfDeployedUrl,
          description: pfSummary,
          screenshot_name: pfScreenshot,
          claimed_skills: splitCsv(pfSkills),
        },
      ],
      claimed_skills: splitCsv(pfSkills),
    }
    try {
      const res = editingArtId
        ? await api.updateArtifact(editingArtId, body)
        : await api.verifyPortfolio(body)
      setEditingArtId(null)
      setStatusMsg(`Portfolio ${res.data.verification_status.toUpperCase()} (score ${res.data.corroboration_score}).`)
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleVerifyCert = async (e) => {
    e.preventDefault()
    setError(null)
    setStatusMsg(null)
    try {
      let res
      if (certFile && !editingArtId) {
        const fd = new FormData()
        fd.append('learner_id', learnerId)
        fd.append('title', certTitle)
        fd.append('issuer', certIssuer)
        fd.append('credential_id', certCredId)
        fd.append('certificate_url', certUrl)
        fd.append('issue_date', certIssueDate)
        fd.append('expiry_date', certExpiryDate)
        fd.append('skill_ids', certSkills)
        fd.append('file', certFile)
        res = await api.verifyCertificateUpload(fd)
      } else {
        const body = {
          learner_id: learnerId,
          title: certTitle,
          issuer: certIssuer,
          credential_id: certCredId || null,
          certificate_url: certUrl || null,
          issue_date: certIssueDate || null,
          expiry_date: certExpiryDate || null,
          skill_ids: splitCsv(certSkills),
        }
        res = editingArtId
          ? await api.updateArtifact(editingArtId, body)
          : await api.verifyCertificate(body)
      }
      setEditingArtId(null)
      setCertFile(null)
      const dupMsg = res.data.details?.duplicate_detected ? ' [Duplicate certificate detected]' : ''
      setStatusMsg(
        `Certificate ${res.data.verification_status.toUpperCase()}${dupMsg}: ${res.data.details?.explainable_decision || ''}`
      )
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const beginEditArtifact = (art) => {
    setEditingArtId(art.artifact_id)
    const ed = art.details?.editable_payload || {}
    if (art.artifact_type === 'github') {
      const m = ed.repo_manifest || {}
      setGithubUrl(ed.github_url || art.source_url || '')
      setGhLanguages((m.languages || []).join(', '))
      setGhFiles((m.files || []).join(', '))
      setGhDeps((m.dependencies || []).join(', '))
      setGhSummary(m.summary || '')
      setGhOwnership(m.ownership_role || 'sole_author')
      setGhSkills((ed.claimed_skills || art.claimed_skills || []).join(', '))
      setGhHasTests(Boolean(m.has_tests))
      setGhHasReadme(Boolean(m.has_readme))
    } else if (art.artifact_type === 'portfolio') {
      const firstProj = (ed.projects || [])[0] || {}
      setPortfolioUrl(ed.portfolio_url || art.source_url || '')
      setPfTitle(firstProj.title || 'Portfolio Project')
      setPfDeployedUrl(firstProj.deployed_url || '')
      setPfScreenshot(firstProj.screenshot_name || '')
      setPfSummary(firstProj.description || (ed.project_summaries || [])[0] || '')
      setPfSkills((ed.claimed_skills || art.claimed_skills || []).join(', '))
    } else if (art.artifact_type === 'certificate') {
      setCertTitle(ed.title || art.title || '')
      setCertIssuer(ed.issuer || '')
      setCertCredId(ed.credential_id || '')
      setCertUrl(ed.certificate_url || art.source_url || '')
      setCertIssueDate(ed.issue_date || '')
      setCertExpiryDate(ed.expiry_date || '')
      setCertSkills((ed.skill_ids || art.claimed_skills || []).join(', '))
    }
  }

  const handleStartDefence = async () => {
    setError(null)
    try {
      const res = await api.startProjectDefence({
        learner_id: learnerId,
        project_title: defTitle,
        project_summary: defSummary,
        claimed_skills: splitCsv(defSkills),
        artifact_id: defArtifactId || null,
        language: defLanguage,
      })
      setDefence(res.data)
      setDefAnswers({})
      setDefFollowUpNote(null)
      setDefResult(null)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleFollowUpDefence = async () => {
    if (!defence) return
    setError(null)
    try {
      const res = await api.followUpProjectDefence(defence.defence_id, {
        learner_id: learnerId,
        answers: defAnswers,
      })
      const fu = res.data.follow_up_question
      setDefence((prev) => ({
        ...prev,
        questions: prev.questions.some((q) => q.question_id === fu.question_id)
          ? prev.questions.map((q) => (q.question_id === fu.question_id ? fu : q))
          : [...prev.questions, fu],
      }))
      setDefFollowUpNote(
        `Targeted follow-up generated for ${res.data.targeted_skill_id} (${(res.data.missing_evidence_identified || []).join(', ')}).`
      )
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSubmitDefence = async (e) => {
    e.preventDefault()
    if (!defence) return
    setError(null)
    try {
      const res = await api.submitProjectDefence(defence.defence_id, { learner_id: learnerId, answers: defAnswers })
      setDefResult(res.data)
      setDefence(null)
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleCheckin = async () => {
    try {
      await api.engagementCheckin({ learner_id: learnerId, xp_gain: 20, opt_in_leaderboard: true })
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleCreatePost = async (e) => {
    e.preventDefault()
    if (!postTitle.trim() || !postBody.trim()) return
    try {
      await api.createCommunityPost({ learner_id: learnerId, post_type: 'proof_share', title: postTitle, body: postBody, opt_in_public: true })
      setPostTitle('')
      setPostBody('')
      await refresh(learnerId)
    } catch (err) {
      setError(err.message)
    }
  }

  const artifacts = dashboard?.artifacts || claims?.artifacts || []
  const claimRows = dashboard?.claims || claims?.claims || []
  const outstandingTasks = dashboard?.outstanding_tasks || []
  const provenanceChains = dashboard?.provenance_graph?.chains || []

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-10">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Modules 1, 5 & 9 · Claim-to-Evidence Hub & Learner Journey</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Journey Hub, Labs & Claim Verifier</h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            Unified Claim-to-Evidence dashboard connecting resume claims, editable GitHub manifests, portfolios, certificates, AI Project Defence, Proof Graph, Evidence Receipts, and Passport readiness.
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-2 text-[11px] font-data">
            <span className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-0.5">
              {ocrCaps?.live_ocr_ready ? 'Live Tesseract OCR Ready' : 'OCR Fallback Transcript Mode Ready'}
            </span>
            <Link to="/proof-graph" className="rounded-[4px] border border-[var(--bb-border)] px-2 py-0.5 text-[var(--bb-cobalt-text)] no-underline hover:bg-[var(--bb-surface)]">
              Proof Graph →
            </Link>
            <Link to="/passport" className="rounded-[4px] border border-[var(--bb-border)] px-2 py-0.5 text-[var(--bb-cobalt-text)] no-underline hover:bg-[var(--bb-surface)]">
              Skill Passport →
            </Link>
            <Link to="/assistant" className="rounded-[4px] border border-[var(--bb-border)] px-2 py-0.5 text-[var(--bb-cobalt-text)] no-underline hover:bg-[var(--bb-surface)]">
              Binary Copilot →
            </Link>
          </div>
        </div>
        <label className="flex flex-col gap-1 text-xs">
          <span className="bb-label-caps">Learner</span>
          <select value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </label>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}
      {statusMsg && <div className="rounded-[4px] border border-[var(--bb-cobalt)] bg-[var(--bb-surface)] p-3 font-data text-xs">{statusMsg}</div>}
      {modMsg && <div className="rounded-[4px] border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-3 text-sm">{modMsg}</div>}

      {/* Unified Summary Strip */}
      {dashboard && (
        <section className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div className="bb-dossier-card p-3">
            <div className="bb-label-caps">Claims Tracked</div>
            <div className="font-data text-2xl font-semibold mt-1">{claimRows.length}</div>
          </div>
          <div className="bb-dossier-card p-3">
            <div className="bb-label-caps">Artifacts</div>
            <div className="font-data text-2xl font-semibold mt-1">{artifacts.length}</div>
          </div>
          <div className="bb-dossier-card p-3">
            <div className="bb-label-caps">Defences</div>
            <div className="font-data text-2xl font-semibold mt-1">{defenceHistory.length}</div>
          </div>
          <div className="bb-dossier-card p-3">
            <div className="bb-label-caps">Receipts / Passports</div>
            <div className="font-data text-2xl font-semibold mt-1">{dashboard.receipts_count} / {dashboard.active_credentials_count}</div>
          </div>
          <div className="bb-dossier-card p-3 col-span-2 md:col-span-1">
            <div className="bb-label-caps">Proof Freshness</div>
            <div className="font-data text-2xl font-semibold mt-1">{Math.round((dashboard.freshness?.overall_freshness ?? 1) * 100)}%</div>
          </div>
        </section>
      )}

      {/* Next Best Actions + Priority Queue Verification Tasks */}
      <section className="space-y-4">
        <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
          <Compass className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
          Next Best Actions & Outstanding Verification Queue
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {(nextActions?.recommended_actions || []).map((act, idx) => (
            <div key={`na-${idx}`} className="bb-dossier-card p-4 flex flex-col justify-between gap-2">
              <div>
                <span className="font-data text-[10px] uppercase px-1.5 py-0.5 rounded bg-[var(--bb-surface-muted)]">{act.priority}</span>
                <h3 className="font-editorial text-lg font-semibold mt-1">{act.title}</h3>
                <p className="text-xs text-[var(--bb-ink-muted)] mt-1">{act.reason}</p>
              </div>
              <Link to={act.route || '/assessment'} className="text-xs font-data text-[var(--bb-cobalt-text)] no-underline hover:underline">
                Open {act.route || '/assessment'} →
              </Link>
            </div>
          ))}
        </div>

        {outstandingTasks.length > 0 && (
          <div className="bb-dossier-card p-4 space-y-2">
            <div className="bb-label-caps">Min-Heap Priority Queue · Outstanding Verification Tasks</div>
            <div className="divide-y divide-[var(--bb-border)] text-xs">
              {outstandingTasks.slice(0, 5).map((t) => (
                <div key={t.task_id} className="py-2 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-data uppercase text-[10px] px-1.5 py-0.5 rounded bg-[var(--bb-surface-muted)] mr-2">{t.priority}</span>
                    <span className="font-semibold">{t.title}</span>
                    <div className="text-[var(--bb-ink-muted)] mt-0.5">{t.supporting_evidence}</div>
                  </div>
                  <Link to={t.route || '/assessment'} className="font-data text-[11px] text-[var(--bb-cobalt-text)] no-underline hover:underline">
                    Resolve →
                  </Link>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Claim Classification, External Checks (Editable) & Project Defence */}
      <section className="space-y-5 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold">Claim Classification, External Checks & Project Defence</h2>
          {editingArtId && (
            <button type="button" onClick={() => setEditingArtId(null)} className="bb-btn-titanium px-3 py-1 text-xs cursor-pointer">
              Cancel Editing ({editingArtId})
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Editable GitHub Verification Form */}
          <form onSubmit={handleVerifyGithub} className="bb-dossier-card p-4 space-y-2 text-xs">
            <div className="bb-label-caps inline-flex items-center gap-1"><Github className="h-3.5 w-3.5" aria-hidden="true" /> GitHub Evidence & Manifest</div>
            <input aria-label="GitHub repository URL" value={githubUrl} onChange={(e) => setGithubUrl(e.target.value)} placeholder="https://github.com/owner/repo" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
            <input aria-label="GitHub languages" value={ghLanguages} onChange={(e) => setGhLanguages(e.target.value)} placeholder="Languages (Python, SQL)" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5" />
            <input aria-label="GitHub files" value={ghFiles} onChange={(e) => setGhFiles(e.target.value)} placeholder="Files (app.py, tests/test_api.py, README.md)" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
            <input aria-label="GitHub dependencies" value={ghDeps} onChange={(e) => setGhDeps(e.target.value)} placeholder="Dependencies (flask, pytest, sqlalchemy)" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5" />
            <div className="grid grid-cols-2 gap-2">
              <select aria-label="Ownership role" value={ghOwnership} onChange={(e) => setGhOwnership(e.target.value)} className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5">
                <option value="sole_author">Sole Author</option>
                <option value="primary_maintainer">Primary Maintainer</option>
                <option value="contributor">Contributor</option>
              </select>
              <input aria-label="GitHub claimed skills" value={ghSkills} onChange={(e) => setGhSkills(e.target.value)} placeholder="S01, S05" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
            </div>
            <textarea rows={2} aria-label="Repository summary" value={ghSummary} onChange={(e) => setGhSummary(e.target.value)} placeholder="Technical architecture summary..." className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2" />
            <div className="flex flex-wrap gap-3 text-[11px]">
              <label className="inline-flex items-center gap-1 cursor-pointer"><input type="checkbox" checked={ghHasTests} onChange={(e) => setGhHasTests(e.target.checked)} /> Tests</label>
              <label className="inline-flex items-center gap-1 cursor-pointer"><input type="checkbox" checked={ghHasReadme} onChange={(e) => setGhHasReadme(e.target.checked)} /> README</label>
              <label className="inline-flex items-center gap-1 cursor-pointer"><input type="checkbox" checked={ghFetchLive} onChange={(e) => setGhFetchLive(e.target.checked)} /> Live API</label>
            </div>
            {ghFetchLive && (
              <label className="flex items-start gap-1.5 rounded border border-[var(--bb-amber)] bg-[var(--bb-surface-attention)] p-2 text-[11px] cursor-pointer">
                <input type="checkbox" checked={ghConsent} onChange={(e) => setGhConsent(e.target.checked)} />
                <span>I consent to Beyond Binary querying public GitHub API metadata for this URL.</span>
              </label>
            )}
            <button type="submit" className="bb-btn-cobalt w-full px-3 py-1.5 text-xs cursor-pointer">
              {editingArtId ? 'Save & Retry GitHub Check' : 'Verify GitHub Repo'}
            </button>
          </form>

          {/* Editable Portfolio & Deployed Projects Form */}
          <form onSubmit={handleVerifyPortfolio} className="bb-dossier-card p-4 space-y-2 text-xs">
            <div className="bb-label-caps inline-flex items-center gap-1"><Globe className="h-3.5 w-3.5" aria-hidden="true" /> Portfolio & Deployed Projects</div>
            <input aria-label="Portfolio URL" value={portfolioUrl} onChange={(e) => setPortfolioUrl(e.target.value)} placeholder="https://your-portfolio.dev" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
            <input aria-label="Project title" value={pfTitle} onChange={(e) => setPfTitle(e.target.value)} placeholder="Project Title" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5" />
            <input aria-label="Deployed project URL" value={pfDeployedUrl} onChange={(e) => setPfDeployedUrl(e.target.value)} placeholder="https://app.example.dev" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
            <div className="grid grid-cols-2 gap-2">
              <input aria-label="Screenshot filename" value={pfScreenshot} onChange={(e) => setPfScreenshot(e.target.value)} placeholder="demo.png" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
              <input aria-label="Portfolio skills" value={pfSkills} onChange={(e) => setPfSkills(e.target.value)} placeholder="S03, S05" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
            </div>
            <textarea rows={3} aria-label="Portfolio project description" value={pfSummary} onChange={(e) => setPfSummary(e.target.value)} placeholder="Describe architecture, live features & skills..." className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2" />
            <button type="submit" className="bb-btn-cobalt w-full px-3 py-1.5 text-xs cursor-pointer">
              {editingArtId ? 'Save & Retry Portfolio' : 'Verify Portfolio'}
            </button>
          </form>

          {/* Editable Certification Upload & Metadata Form */}
          <form onSubmit={handleVerifyCert} className="bb-dossier-card p-4 space-y-2 text-xs">
            <div className="bb-label-caps inline-flex items-center gap-1"><FileCheck className="h-3.5 w-3.5" aria-hidden="true" /> Certification Verification</div>
            <input aria-label="Certificate title" value={certTitle} onChange={(e) => setCertTitle(e.target.value)} placeholder="Certificate Title" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5" />
            <div className="grid grid-cols-2 gap-2">
              <input aria-label="Certificate issuer" value={certIssuer} onChange={(e) => setCertIssuer(e.target.value)} placeholder="Issuer" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5" />
              <input aria-label="Credential ID" value={certCredId} onChange={(e) => setCertCredId(e.target.value)} placeholder="CRED-... or ID" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
            </div>
            <input aria-label="Certificate URL" value={certUrl} onChange={(e) => setCertUrl(e.target.value)} placeholder="https://issuer.org/verify/..." className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
            <div className="grid grid-cols-2 gap-2">
              <input type="date" aria-label="Issue date" value={certIssueDate} onChange={(e) => setCertIssueDate(e.target.value)} className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
              <input type="date" aria-label="Expiry date" value={certExpiryDate} onChange={(e) => setCertExpiryDate(e.target.value)} className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
            </div>
            <div className="grid grid-cols-2 gap-2 items-center">
              <input aria-label="Certificate skills" value={certSkills} onChange={(e) => setCertSkills(e.target.value)} placeholder="S05" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data" />
              <label className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-border-strong)] px-2 py-1.5 cursor-pointer truncate">
                <Upload className="h-3 w-3 shrink-0" aria-hidden="true" />
                <span className="truncate">{certFile ? certFile.name : 'Upload Cert'}</span>
                <input type="file" accept=".pdf,.txt,.png,.jpg,.jpeg,.webp" onChange={(e) => setCertFile(e.target.files?.[0] || null)} className="sr-only" />
              </label>
            </div>
            <button type="submit" className="bb-btn-cobalt w-full px-3 py-1.5 text-xs cursor-pointer">
              {editingArtId ? 'Save & Retry Certificate' : 'Submit Certificate (Pending Check)'}
            </button>
          </form>
        </div>

        {/* Submitted Artifacts & History */}
        {artifacts.length > 0 && (
          <div className="bb-dossier-card p-4 space-y-2">
            <div className="bb-label-caps">Verification Artifact History & Reviewer Feedback ({artifacts.length})</div>
            <div className="divide-y divide-[var(--bb-border)] text-xs">
              {artifacts.map((art) => (
                <div key={art.artifact_id} className="py-2.5 flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-0.5 max-w-3xl">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold">{art.title}</span>
                      <span className="font-data text-[10px] uppercase px-1.5 py-0.5 rounded border border-[var(--bb-border-strong)]">{art.verification_status}</span>
                      <span className="font-data text-[10px] text-[var(--bb-ink-muted)]">{art.verification_mode}</span>
                      {typeof art.role_relevance_cosine === 'number' && (
                        <span className="font-data text-[10px] text-[var(--bb-cobalt-text)]">Cosine: {art.role_relevance_cosine}</span>
                      )}
                    </div>
                    <div className="text-[var(--bb-ink-muted)]">
                      Skills: {(art.claimed_skills || []).join(', ') || 'None'} · Score: {art.corroboration_score}
                      {art.details?.duplicate_detected ? ' · Duplicate Credential Detected' : ''}
                    </div>
                    {art.details?.explainable_decision && <div className="text-[11px] text-[var(--bb-ink-muted)]">{art.details.explainable_decision}</div>}
                    {art.details?.human_review && (
                      <div className="text-[11px] text-[var(--bb-emerald-ink)]">
                        Human Review ({art.details.human_review.decision}): {art.details.human_review.feedback}
                      </div>
                    )}
                  </div>
                  <button type="button" onClick={() => beginEditArtifact(art)} className="bb-btn-titanium inline-flex items-center gap-1 px-2.5 py-1 text-[11px] cursor-pointer">
                    <RefreshCw className="h-3 w-3" aria-hidden="true" /> Edit / Retry
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* AI-Powered Project Defence & History */}
        <div className="bb-dossier-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="bb-label-caps">Evidence-Anchored AI Project Defence (EN / KN / HI)</div>
              <div className="text-sm text-[var(--bb-ink-muted)]">Defend architecture, individual contribution, failure modes, and 10x scaling tradeoffs to mint an Evidence Receipt.</div>
            </div>
            <button type="button" onClick={handleStartDefence} className="bb-btn-titanium px-3 py-1.5 text-xs font-medium cursor-pointer">
              Start Project Defence
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-2 text-xs">
            <input aria-label="Defence project title" value={defTitle} onChange={(e) => setDefTitle(e.target.value)} placeholder="Project title" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5" />
            <input aria-label="Defence claimed skills" value={defSkills} onChange={(e) => setDefSkills(e.target.value)} placeholder="S01, S05" className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data" />
            <select aria-label="Link submitted artifact" value={defArtifactId} onChange={(e) => setDefArtifactId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data">
              <option value="">No linked artifact</option>
              {artifacts.map((a) => <option key={a.artifact_id} value={a.artifact_id}>{a.title}</option>)}
            </select>
            <select aria-label="Defence language" value={defLanguage} onChange={(e) => setDefLanguage(e.target.value)} className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5">
              <option value="en">English (en)</option>
              <option value="kn">ಕನ್ನಡ (kn)</option>
              <option value="hi">हिन्दी (hi)</option>
            </select>
          </div>
          <textarea rows={2} aria-label="Defence project summary" value={defSummary} onChange={(e) => setDefSummary(e.target.value)} placeholder="Summarize project implementation & individual contribution..." className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2 text-xs" />

          {defence && (
            <form onSubmit={handleSubmitDefence} className="space-y-3 border-t border-[var(--bb-border)] pt-3">
              {defence.evidence_note && <div className="font-data text-[11px] text-[var(--bb-cobalt-text)]">Anchored evidence: {defence.evidence_note}</div>}
              {defence.questions.map((q) => (
                <div key={q.question_id} className="space-y-1">
                  <div className="text-xs font-medium">{q.prompt}</div>
                  <textarea
                    rows={2}
                    required={q.question_id !== 'PDQ_FOLLOWUP'}
                    value={defAnswers[q.question_id] || ''}
                    onChange={(e) => setDefAnswers((prev) => ({ ...prev, [q.question_id]: e.target.value }))}
                    className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-2 text-xs"
                  />
                </div>
              ))}
              {defFollowUpNote && <div className="font-data text-[11px] text-[var(--bb-cobalt-text)]">{defFollowUpNote}</div>}
              <div className="flex flex-wrap gap-2">
                <button type="button" onClick={handleFollowUpDefence} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">
                  Ask Evidence Follow-Up
                </button>
                <button type="submit" className="bb-btn-cobalt px-4 py-1.5 text-xs cursor-pointer">Submit Defence & Mint Receipt</button>
              </div>
            </form>
          )}
          {defResult && (
            <div className="rounded-[4px] border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-3 font-data text-xs space-y-1">
              <div>AI-Generated Project Defence {defResult.evaluation.passed ? 'PASSED' : 'RECORDED'} · Avg {defResult.evaluation.average_score}/4 · Receipt: {defResult.receipt.receipt_id}</div>
              {(defResult.evaluation.claims_needing_evidence || []).length > 0 && (
                <div className="text-[var(--bb-ink-muted)]">
                  Claims needing further evidence: {defResult.evaluation.claims_needing_evidence.map((c) => `${c.skill_id} (${c.reason})`).join('; ')}
                </div>
              )}
            </div>
          )}

          {defenceHistory.length > 0 && (
            <div className="border-t border-[var(--bb-border)] pt-3 space-y-1.5">
              <div className="bb-label-caps inline-flex items-center gap-1"><History className="h-3.5 w-3.5" aria-hidden="true" /> Project Defence Session History</div>
              <div className="divide-y divide-[var(--bb-border)] text-xs">
                {defenceHistory.slice(0, 5).map((dh) => (
                  <div key={dh.defence_id} className="py-1.5 flex flex-wrap justify-between gap-2">
                    <span>
                      <strong>{dh.project_title}</strong> ({dh.defence_id}) · {dh.status}
                      {dh.receipt_id ? ` · Receipt ${dh.receipt_id}` : ''}
                    </span>
                    <span className="font-data text-[11px] text-[var(--bb-ink-muted)]">
                      {dh.ai_evaluation?.ai_generated ? `AI Avg ${dh.ai_evaluation?.average_score ?? '—'}/4` : 'In Progress'}
                      {dh.human_review ? ` · Human: ${dh.human_review.decision}` : ' · Pending optional human review'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Classified Claims & DFS Provenance Graph Chains */}
        {claimRows.length > 0 && (
          <div className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {claimRows.map((c) => (
                <div key={c.skill_id} className="rounded-[6px] border border-[var(--bb-border)] p-3 bg-[var(--bb-surface)] text-xs">
                  <div className="flex items-center justify-between gap-1">
                    <span className="font-semibold">{c.skill_name} ({c.skill_id})</span>
                    <span className="font-data text-[10px] uppercase text-[var(--bb-ink-subtle)]">{c.independently_verified ? 'Verified' : 'Self/Artifact'}</span>
                  </div>
                  <div className="font-data text-[11px] text-[var(--bb-cobalt-text)] mt-0.5">{c.classification.replaceAll('_', ' ')}</div>
                  <div className="text-[var(--bb-ink-muted)] mt-1">Assessed Level: {c.assessed_level} · Conf: {c.confidence}</div>
                </div>
              ))}
            </div>
            {provenanceChains.length > 0 && (
              <div className="bb-dossier-card p-3 text-xs space-y-1">
                <div className="bb-label-caps inline-flex items-center gap-1"><GitBranch className="h-3.5 w-3.5" aria-hidden="true" /> Claim-to-Evidence Graph DFS Provenance</div>
                <div className="flex flex-wrap gap-2">
                  {provenanceChains.slice(0, 6).map((ch) => (
                    <span key={ch.skill_id} className="rounded-[4px] border border-[var(--bb-border)] px-2 py-1 font-data text-[10px]">
                      {ch.skill_id}: {ch.dfs_nodes.join(' → ')}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </section>

      {/* Phase 3: Adaptive Weekly Planner, Overdue Auto-Reschedule & Spaced Revision */}
      {planner && (
        <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-editorial text-2xl font-semibold">Adaptive Weekly Learning Planner & Checkpoints</h2>
              <p className="text-xs text-[var(--bb-ink-muted)]">
                Target Difficulty: <strong className="font-data uppercase">{planner.adaptive_difficulty_tier}</strong> · Daily Goal: <strong className="font-data">{planner.daily_goal_minutes}m</strong> · Overdue Auto-Rescheduled: <strong className="font-data">{planner.overdue_rescheduled_count}</strong>
              </p>
            </div>
            <div className="flex items-center gap-2 text-xs">
              <label className="inline-flex items-center gap-1.5">
                <span className="bb-label-caps">Weekly Hours</span>
                <input
                  type="number"
                  min={1}
                  max={40}
                  value={weeklyHours}
                  onChange={(e) => setWeeklyHours(Math.max(1, Math.min(40, Number(e.target.value) || 6)))}
                  className="w-16 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data text-xs"
                />
              </label>
              <button type="button" onClick={() => refresh(learnerId)} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">
                Recalculate Plan
              </button>
            </div>
          </div>

          {planner.resume_activity && (
            <div className="bb-dossier-card p-3 flex flex-wrap items-center justify-between gap-2 bg-[var(--bb-surface-attention)] text-xs">
              <div>
                <span className="bb-label-caps">Resume Last Activity · </span>
                <strong>{planner.resume_activity.title}</strong> ({planner.resume_activity.status})
              </div>
              <button
                type="button"
                onClick={() => {
                  const found = (progress?.modules || []).find((x) => x.module_id === planner.resume_activity.module_id)
                  if (found) openModuleWorkspace(found)
                }}
                className="bb-btn-cobalt px-3 py-1 text-xs cursor-pointer"
              >
                Resume Activity
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {(planner.weekly_schedule || []).map((slot) => (
              <div key={slot.day} className="bb-dossier-card p-3 space-y-2 text-xs">
                <div className="flex justify-between font-data text-[11px] font-semibold">
                  <span>{slot.day}</span>
                  <span>{slot.allocated_minutes}m</span>
                </div>
                {slot.tasks.length === 0 ? (
                  <p className="text-[var(--bb-ink-subtle)] text-[11px]">Buffer / review day</p>
                ) : (
                  <ul className="space-y-1.5">
                    {slot.tasks.map((t) => (
                      <li key={t.module_id} className="rounded-[4px] border border-[var(--bb-border)] p-1.5">
                        <div className="font-medium leading-snug">{t.title}</div>
                        <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">{t.track_id} · {t.difficulty} · {t.estimated_minutes}m</div>
                        <div className="text-[10px] text-[var(--bb-ink-muted)] mt-0.5">{t.reasons?.[0]}</div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>

          {planner.revision_reminders?.length > 0 && (
            <div className="bb-dossier-card p-3 text-xs space-y-1">
              <div className="bb-label-caps">Spaced Revision & Reassessment Reminders</div>
              {planner.revision_reminders.map((r) => (
                <div key={r.module_id} className="text-[var(--bb-ink-muted)]">
                  <strong>{r.title}</strong> ({r.skill_id}) — completed {r.days_since_completion}d ago · {r.recommended_action}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* 13 Learning Tracks, Interactive Virtual Labs, Playgrounds & Weekly Checkpoints */}
      <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
            <Code2 className="h-5 w-5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
            13 Learning Tracks, Virtual Labs & Checkpoints ({progress?.completed_count || 0}/{progress?.total_modules || 0})
          </h2>
          {modMsg && <span className="font-data text-xs text-[var(--bb-lime-ink)]">{modMsg}</span>}
        </div>

        {/* Filter Controls across 13 tracks, level, type, and search */}
        <div className="bb-dossier-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <label className="space-y-1">
            <span className="bb-label-caps">Learning Track (13 Paths)</span>
            <select value={trackFilter} onChange={(e) => setTrackFilter(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data text-xs">
              <option value="ALL">All 13 Learning Tracks</option>
              {(tracksMeta.length > 0 ? tracksMeta : progress?.track_summary || []).map((t) => (
                <option key={t.track_id} value={t.track_id}>{t.track_id}: {t.name}</option>
              ))}
            </select>
          </label>
          <label className="space-y-1">
            <span className="bb-label-caps">Difficulty Level</span>
            <select value={levelFilter} onChange={(e) => setLevelFilter(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data text-xs">
              <option value="all">All Levels</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="bb-label-caps">Activity Type</span>
            <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data text-xs">
              <option value="all">All Types</option>
              <option value="lesson">Lesson</option>
              <option value="virtual_lab">Virtual Laboratory</option>
              <option value="mini_project">Mini Project</option>
              <option value="checkpoint">Checkpoint</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="bb-label-caps">Search Topics / Skills</span>
            <input value={moduleQuery} onChange={(e) => setModuleQuery(e.target.value)} placeholder="e.g. SQL, SSRF, Circuit, Financial..." className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 text-xs" />
          </label>
        </div>

        {/* 13 Track Progress Strip */}
        {(progress?.track_summary || []).length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {progress.track_summary.map((ts) => (
              <button
                key={ts.track_id}
                type="button"
                onClick={() => setTrackFilter(trackFilter === ts.track_id ? 'ALL' : ts.track_id)}
                className={`rounded-[4px] border px-2 py-1 font-data text-[10px] cursor-pointer ${trackFilter === ts.track_id ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white' : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)]'}`}
              >
                {ts.track_id} {ts.name.split(' ')[0]} ({ts.completed}/{ts.total})
              </button>
            ))}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {(progress?.modules || [])
            .filter((m) => trackFilter === 'ALL' || m.track_id === trackFilter)
            .filter((m) => levelFilter === 'all' || m.level === levelFilter)
            .filter((m) => typeFilter === 'all' || m.module_type === typeFilter || (typeFilter === 'checkpoint' && m.module_type === 'weekly_checkpoint') || (typeFilter === 'virtual_lab' && m.module_type === 'coding_playground'))
            .filter((m) => {
              const q = moduleQuery.trim().toLowerCase()
              if (!q) return true
              return `${m.title} ${m.track_name} ${m.skill_id} ${m.content?.summary || ''}`.toLowerCase().includes(q)
            })
            .map((m) => (
              <div key={m.module_id} className="bb-dossier-card p-4 space-y-2">
                <div className="flex justify-between items-start gap-2">
                  <div>
                    <span className="font-data text-[10px] uppercase text-[var(--bb-ink-subtle)]">
                      {m.track_id} · {m.level || 'beginner'} · {m.module_type.replaceAll('_', ' ')} · {m.skill_id} · {m.estimated_minutes}m
                    </span>
                    <h3 className="font-editorial text-lg font-semibold">{m.title}</h3>
                  </div>
                  <span className={`font-data text-xs ${m.status === 'completed' ? 'text-[var(--bb-lime-ink)]' : 'text-[var(--bb-ink-muted)]'}`}>
                    {m.status === 'completed' ? `Done (${m.score}%)` : m.status === 'in_progress' ? 'In Progress' : 'Pending'}
                  </span>
                </div>
                <p className="text-xs text-[var(--bb-ink-muted)]">{m.content?.summary || m.content?.task || m.content?.lab_task || m.content?.checkpoint_prompt}</p>
                {m.content?.real_world_example && (
                  <p className="text-[11px] text-[var(--bb-ink-subtle)]"><strong>Real-world note:</strong> {m.content.real_world_example}</p>
                )}
                <div className="flex items-center gap-2 pt-1">
                  <button type="button" onClick={() => openModuleWorkspace(m)} className="bb-btn-titanium px-3 py-1 text-xs cursor-pointer">
                    {m.module_type === 'virtual_lab' ? 'Open Virtual Lab' : 'Open Activity'}
                  </button>
                  {m.attempts_count > 0 && <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">Attempts: {m.attempts_count}</span>}
                </div>
              </div>
            ))}
        </div>

        {activeModule && (
          <form onSubmit={(e) => handleCompleteModule(e, 'complete')} className="bb-dossier-card p-5 space-y-3 bg-[var(--bb-surface-elevated)]">
            <div className="flex flex-wrap justify-between items-center gap-2">
              <div>
                <div className="bb-label-caps">{activeModule.track_id} · {activeModule.level} · {activeModule.module_type.replaceAll('_', ' ')}</div>
                <div className="font-editorial text-xl font-semibold">{activeModule.title}</div>
              </div>
              {activeModule.content?.lab_spec && (
                <span className="rounded-[4px] border border-[var(--bb-border-strong)] px-2 py-0.5 font-data text-[10px]">
                  Mode: {activeModule.content.lab_spec.execution_mode} (No Host Execution)
                </span>
              )}
            </div>

            {activeModule.content?.objectives?.length > 0 && (
              <ul className="list-disc pl-5 text-xs text-[var(--bb-ink-muted)]">
                {activeModule.content.objectives.map((o) => <li key={o}>{o}</li>)}
              </ul>
            )}

            {activeModule.content?.lab_spec?.scenario && (
              <pre className="whitespace-pre-wrap rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 font-data text-xs">
                {activeModule.content.lab_spec.scenario}
              </pre>
            )}

            <p className="text-xs font-medium">
              {activeModule.content?.practice_question?.prompt || activeModule.content?.task || activeModule.content?.lab_task || activeModule.content?.checkpoint_prompt || activeModule.content?.micro_check}
            </p>

            {(activeModule.content?.lab_spec?.fields || []).map((f) => (
              <label key={f.key} className="block text-xs space-y-1">
                <span className="font-medium">{f.label}</span>
                <input
                  value={labInputs[f.key] || ''}
                  onChange={(e) => setLabInputs((prev) => ({ ...prev, [f.key]: e.target.value }))}
                  placeholder={f.placeholder}
                  className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] px-2.5 py-1.5 font-data text-xs"
                />
              </label>
            ))}

            <textarea
              rows={activeModule.content?.lab_spec?.starter_code ? 6 : 3}
              value={modSubmission}
              onChange={(e) => setModSubmission(e.target.value)}
              placeholder={activeModule.content?.lab_spec?.fields ? 'Optional reasoning / explanation notes...' : 'Enter your code or concise structured response...'}
              className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-2 font-data text-xs"
            />

            {modEval && (
              <div className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 text-xs space-y-1">
                <div className="font-semibold">Evaluation ({modEval.score}% · {modEval.execution_mode})</div>
                {(modEval.checks || []).map((c) => (
                  <div key={c.label} className={c.passed ? 'text-[var(--bb-lime-ink)]' : 'text-[var(--bb-amber-ink)]'}>
                    {c.passed ? 'PASS' : 'CHECK'}: {c.label}
                  </div>
                ))}
                {(modEval.feedback || []).map((f, idx) => <div key={idx} className="text-[var(--bb-ink-muted)]">{f}</div>)}
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              <button type="submit" className="bb-btn-cobalt px-4 py-1.5 text-xs cursor-pointer">Submit Practice</button>
              <button type="button" onClick={() => handleCompleteModule(null, 'save_draft')} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">Save Draft</button>
              <button type="button" onClick={() => handleCompleteModule(null, 'reset')} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">Reset & Retry</button>
              <button type="button" onClick={() => setActiveModule(null)} className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">Close</button>
            </div>
          </form>
        )}
      </section>

      {/* Strictly Isolated Engagement: Streaks, Badges, Weekly Challenge & Opt-in Community */}
      <section className="space-y-4 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold inline-flex items-center gap-2">
            <Flame className="h-5 w-5 text-[var(--bb-amber)]" aria-hidden="true" />
            Streaks, Badges & Opt-In Community
          </h2>
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-amber)] px-2.5 py-1 font-data text-[11px] text-[var(--bb-amber-ink)]">
              <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              XP & streaks NEVER count as verified skill evidence
            </span>
            <button
              type="button"
              onClick={() => handleToggleSocial(!(engagement?.social_features_enabled ?? true), false)}
              className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer"
            >
              {engagement?.social_features_enabled === false ? 'Enable Social & Leagues' : 'Disable Social & Leagues'}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bb-dossier-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="bb-label-caps">Your Consistency</div>
                <div className="font-data text-2xl font-semibold mt-1">
                  {engagement?.xp || 0} XP · {engagement?.current_streak_days || 0}d Streak · {(engagement?.league || 'bronze').toUpperCase()} League
                </div>
              </div>
              <button type="button" onClick={handleCheckin} className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">
                Daily Check-In (+20 XP)
              </button>
            </div>

            {engagement?.weekly_challenge && (
              <div className="rounded-[4px] border border-[var(--bb-border)] p-2.5 text-xs space-y-1">
                <div className="flex justify-between font-data text-[11px]">
                  <span>{engagement.weekly_challenge.title}</span>
                  <span>{engagement.weekly_challenge.completed}/{engagement.weekly_challenge.target} ({engagement.weekly_challenge.pct}%)</span>
                </div>
              </div>
            )}

            {engagement?.badges?.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {engagement.badges.map((b) => (
                  <span key={b.id} className={`rounded-[4px] border px-2 py-1 text-[11px] font-data ${b.earned ? 'border-[var(--bb-lime)] text-[var(--bb-lime-ink)]' : 'border-[var(--bb-border)] text-[var(--bb-ink-subtle)]'}`}>
                    {b.earned ? 'Earned' : 'Locked'}: {b.title}
                  </span>
                ))}
              </div>
            )}

            {engagement?.social_features_enabled !== false && (
              <div className="border-t border-[var(--bb-border)] pt-3">
                <div className="bb-label-caps mb-2 inline-flex items-center gap-1"><Award className="h-3.5 w-3.5" aria-hidden="true" /> Opt-In Leaderboard</div>
                <div className="divide-y divide-[var(--bb-border)] text-xs font-data">
                  {leaderboard.slice(0, 5).map((r) => (
                    <div key={r.learner_id} className="py-1.5 flex justify-between">
                      <span>#{r.rank} {r.learner_id} ({r.league})</span>
                      <span>{r.xp} XP · {r.current_streak_days}d</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {engagement?.social_features_enabled === false ? (
            <div className="bb-dossier-card p-5 text-xs text-[var(--bb-ink-muted)] flex items-center">
              Social sharing and competitive leaderboards are disabled for your account. Your private learning streaks and assessments continue normally.
            </div>
          ) : (
            <div className="bb-dossier-card p-5 space-y-3">
              <div className="bb-label-caps">Opt-In Proof & Milestone Sharing Community</div>
              <form onSubmit={handleCreatePost} className="space-y-2">
                <input value={postTitle} onChange={(e) => setPostTitle(e.target.value)} placeholder="Share a milestone or study note..." className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
                <textarea rows={2} value={postBody} onChange={(e) => setPostBody(e.target.value)} placeholder="What did you build or learn?" className="w-full rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
                <button type="submit" className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer">Share Publicly (Opt-In)</button>
              </form>
              <div className="space-y-2 max-h-48 overflow-y-auto pt-2">
                {posts.map((p) => (
                  <div key={p.post_id} className="rounded-[4px] border border-[var(--bb-border)] p-2.5 text-xs">
                    <div className="font-semibold">{p.title} <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">by {p.learner_id}</span></div>
                    <p className="text-[var(--bb-ink-muted)] mt-0.5">{p.body}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>

      <ScrollJourneyLine />

      <MeasuredHorizontalRail
        title="13-Track Claim-to-Evidence Progression Rail"
        items={(progress?.modules || []).slice(0, 8).map((m, idx) => ({
          id: m.module_id || idx,
          tag: `${m.track_id || 'TRACK'} · ${m.difficulty || 'core'}`,
          title: m.title,
          summary: m.summary || 'Practical laboratory & competency checkpoint.',
          meta: m.status === 'completed' ? 'Completed' : 'Ready to Practice',
        }))}
      />

      <OfflineLearningPanel learnerId={learnerId} modules={progress?.modules || []} />
    </div>
  )
}
