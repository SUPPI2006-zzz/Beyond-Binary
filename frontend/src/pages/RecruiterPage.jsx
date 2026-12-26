import { useEffect, useState } from 'react'
import { motion } from 'motion/react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { api } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { SquashToggle, HoldToConfirmButton } from '../components/InteractiveControls'
import { useMotionMode } from '../context/MotionContext'

export default function RecruiterPage() {
  const { mode, config } = useMotionMode()
  const [jobs, setJobs] = useState([])
  const [selectedJob, setSelectedJob] = useState('JOB01')
  const [blindReview, setBlindReview] = useState(true)
  const [activeCredsOnly, setActiveCredsOnly] = useState(false)
  const [candidates, setCandidates] = useState([])
  const [demand, setDemand] = useState(null)
  const [queryText, setQueryText] = useState('')
  const [queryRes, setQueryRes] = useState(null)
  const [shortlistMsg, setShortlistMsg] = useState(null)
  const [shortlist, setShortlist] = useState([])
  const [newJobTitle, setNewJobTitle] = useState('')

  // Beyond Binary 2.0 Recruiter Pro + Innovations
  const [compareIds, setCompareIds] = useState(['L050', 'L030'])
  const [comparison, setComparison] = useState(null)
  const [pools, setPools] = useState([])
  const [newPoolName, setNewPoolName] = useState('')
  const [savedSearches, setSavedSearches] = useState([])
  const [roleChallenges, setRoleChallenges] = useState([])
  const [rcTitle, setRcTitle] = useState('')
  const [rcSkill, setRcSkill] = useState('S01')
  const [rcRole, setRcRole] = useState('J01')
  const [rcFormat, setRcFormat] = useState('role_simulation')
  const [rcTimeLimit, setRcTimeLimit] = useState(20)
  const [rcAiDrafted, setRcAiDrafted] = useState(false)
  const [rcPrompt, setRcPrompt] = useState('')
  const [calibration, setCalibration] = useState(null)
  const [calScore, setCalScore] = useState(3)
  const [appId, setAppId] = useState('')
  const [dossier, setDossier] = useState(null)
  const [pipelineStage, setPipelineStage] = useState('interview')
  const [msgBody, setMsgBody] = useState('')
  const [recDashboard, setRecDashboard] = useState(null)
  const [pipelineView, setPipelineView] = useState('table') // table | kanban
  const [selectedAppIds, setSelectedAppIds] = useState([])
  const [schedTime, setSchedTime] = useState('2027-04-10T10:30:00Z')
  const [schedFormat, setSchedFormat] = useState('text_multilingual')
  const [scRec, setScRec] = useState('hire')
  const [scReason, setScReason] = useState('Verified practical SQL & API test scores')
  const [offerSalary, setOfferSalary] = useState(420000)
  const [offerStart, setOfferStart] = useState('2027-05-01')
  const [overrideReason, setOverrideReason] = useState('')

  const reloadDashboard = (blind = blindReview) =>
    api.recruiterDashboard('REC01', blind).then((r) => setRecDashboard(r.data)).catch(() => {})

  useEffect(() => {
    api.jobs().then((res) => setJobs(res.data || [])).catch(() => {})
    api.skillDemand().then((res) => setDemand(res.data)).catch(() => {})
    api.recruiterShortlist('REC01').then((res) => setShortlist(res.data || [])).catch(() => {})
    api.listPools('REC01').then((res) => setPools(res.data || [])).catch(() => {})
    api.listSavedSearches('REC01').then((res) => setSavedSearches(res.data || [])).catch(() => {})
    api.listRoleChallenges('status=all&recruiter_id=REC01').then((res) => setRoleChallenges(res.data || [])).catch(() => {})
    api.reviewerCalibration().then((res) => setCalibration(res.data)).catch(() => {})
    api.recruiterDashboard('REC01', true).then((res) => setRecDashboard(res.data)).catch(() => {})
  }, [])

  useEffect(() => {
    if (!selectedJob) return
    const qs = `blind_review=${blindReview}&active_credentials_only=${activeCredsOnly}`
    api.jobCandidates(selectedJob, qs)
      .then((res) => setCandidates(res.data || []))
      .catch(() => setCandidates([]))
  }, [selectedJob, blindReview, activeCredsOnly])

  const handleRunQuery = async (body) => {
    try {
      const res = await api.recruiterQuery(body)
      setQueryRes(res.data)
    } catch {
      setQueryRes(null)
    }
  }

  const handleShortlist = async (candidateId) => {
    const cleanId = candidateId.startsWith('CAND-') ? candidateId.slice(5) : candidateId
    try {
      await api.addShortlist('REC01', { posting_id: selectedJob, learner_id: cleanId, notes: 'Demo shortlist' })
      setShortlistMsg(`Shortlisted ${candidateId} for ${selectedJob}`)
      const sl = await api.recruiterShortlist('REC01')
      setShortlist(sl.data || [])
    } catch (err) {
      setShortlistMsg(err.message)
    }
  }

  const handleRemoveShortlist = async (entryId) => {
    try {
      await api.removeShortlist('REC01', entryId)
      const sl = await api.recruiterShortlist('REC01')
      setShortlist(sl.data || [])
    } catch (err) {
      setShortlistMsg(err.message)
    }
  }

  const handleCreateJob = async (e) => {
    e.preventDefault()
    if (!newJobTitle.trim()) return
    try {
      await api.createJob({
        recruiter_id: 'REC01',
        role_id: 'J01',
        title: newJobTitle.trim(),
        description: 'Fictional demo posting created from Recruiter Portal.',
        work_mode: 'hybrid',
        location: 'Hubballi',
        salary_min: 300000,
        salary_max: 450000,
        requirements: [
          { skill_id: 'S01', min_level: 2, requirement_type: 'required' },
          { skill_id: 'S05', min_level: 2, requirement_type: 'required' },
        ],
      })
      setNewJobTitle('')
      const jRes = await api.jobs()
      setJobs(jRes.data || [])
      const dRes = await api.skillDemand()
      setDemand(dRes.data)
    } catch (err) {
      setShortlistMsg(err.message)
    }
  }

  const chartData = (demand?.skills || []).slice(0, 8).map((s) => ({
    skill: s.skill_id,
    orgs: s.distinct_organizations_requiring,
    name: s.name,
  }))

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 md:px-8 space-y-10">
      <div className="border-b border-[var(--bb-border)] pb-6">
        <div className="bb-label-caps">Section 06 · Evidence-First Discovery (Fictional Demo Data)</div>
        <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1">Recruiter Portal</h1>
        <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
          Candidates are ranked by confirmed skills (60), preferred skills (15), active credentials (15), and practical evidence (10)—never college tier, marks, or gender.
        </p>
      </div>

      {/* Natural Language Query + Organizer Queries Q1-Q6 */}
      <section className="space-y-3 border-b border-[var(--bb-border)] pb-6">
        <div className="bb-label-caps">Organizer & Natural-Language Query Parser</div>
        <div className="flex flex-wrap gap-2">
          <input
            type="text"
            value={queryText}
            onChange={(e) => setQueryText(e.target.value)}
            placeholder="e.g. Junior developer, Python and SQL, Hubballi or remote"
            className="flex-1 min-w-[240px] rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 text-sm"
          />
          <button
            type="button"
            onClick={() => handleRunQuery({ query: queryText })}
            className="rounded-[4px] bg-[var(--bb-violet)] px-4 py-2 text-xs font-medium text-[var(--bb-violet-ink)] cursor-pointer"
          >
            Parse & search
          </button>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6'].map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => handleRunQuery({ query_id: q })}
              className="rounded-[4px] border border-[var(--bb-border-strong)] px-2.5 py-1 font-data text-xs cursor-pointer hover:bg-[var(--bb-surface)]"
            >
              Run {q}
            </button>
          ))}
        </div>
        {queryRes && (
          <div className="rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 font-data text-xs">
            Skills: [{queryRes.parsed.filters.skill_ids.join(', ')}] · Role: {queryRes.parsed.filters.role_id || 'any'} · Matching consenting learners: {queryRes.matching_candidate_count}
          </div>
        )}
      </section>

      {/* Candidate Match Reordering */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedJob}
              onChange={(e) => setSelectedJob(e.target.value)}
              className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 text-xs"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>{j.id} — {j.title}</option>
              ))}
            </select>
            <SquashToggle id="rec-blind-toggle" checked={blindReview} onChange={setBlindReview} label="Blind-review" />
            <SquashToggle id="rec-cred-toggle" checked={activeCredsOnly} onChange={setActiveCredsOnly} label="Active credentials only" />
          </div>
          {shortlistMsg && <span className="font-data text-xs text-[var(--bb-emerald-ink)]">{shortlistMsg}</span>}
        </div>

        <div className="divide-y divide-[var(--bb-border)] border-y border-[var(--bb-border)]">
          {candidates.slice(0, 10).map((c) => (
            <motion.div
              key={c.candidate_id}
              layout={mode !== 'lite'}
              transition={config.spring}
              className="py-3 flex flex-wrap items-center justify-between gap-3"
            >
              <div>
                <div className="font-data text-sm font-semibold">{c.candidate_id}</div>
                <div className="flex flex-wrap items-center gap-2 mt-1">
                  <SplitMark
                    state={c.active_credentials.length > 0 ? 'verified' : 'unverified'}
                    showLabel
                    label={c.active_credentials.length > 0 ? `${c.active_credentials.length} active credential(s)` : 'No active credential'}
                    size={14}
                  />
                </div>
              </div>
              <div className="flex items-center gap-4">
                <div className="text-right">
                  <div className="bb-label-caps text-[10px]">Compatibility</div>
                  <div className="font-data text-xl font-semibold">{c.compatibility.overall_compatibility}</div>
                </div>
                <button
                  type="button"
                  onClick={() => handleShortlist(c.candidate_id)}
                  className="rounded-[4px] border border-[var(--bb-border-strong)] px-3 py-1.5 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]"
                >
                  Shortlist
                </button>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Skill Demand Analytics (Ruled Recharts aesthetic + text summary) */}
      <section className="space-y-3 border-t border-[var(--bb-border)] pt-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl font-semibold">Skill Demand (Distinct Organizations)</h2>
          <span className="font-data text-xs text-[var(--bb-ink-muted)]">
            {demand?.active_organizations_count || 0} active demo orgs · {demand?.active_postings_count || 0} postings
          </span>
        </div>
        <div className="h-64 w-full border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3 rounded-[4px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid stroke="var(--bb-teal)" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="skill" tick={{ fontFamily: 'var(--bb-font-mono)', fontSize: 11, fill: 'var(--bb-ink)' }} />
              <YAxis allowDecimals={false} tick={{ fontFamily: 'var(--bb-font-mono)', fontSize: 11, fill: 'var(--bb-ink)' }} />
              <Tooltip
                cursor={{ fill: 'var(--bb-surface)' }}
                contentStyle={{
                  backgroundColor: 'var(--bb-surface-elevated)',
                  borderColor: 'var(--bb-border-strong)',
                  color: 'var(--bb-ink)',
                  borderRadius: '4px',
                  fontFamily: 'var(--bb-font-mono)',
                  fontSize: '12px',
                }}
              />
              <Bar dataKey="orgs" fill="var(--bb-cobalt)" isAnimationActive={config.chartAnimations !== 'off'} radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
          Accessible summary: {chartData.map((d) => `${d.skill} (${d.orgs} orgs)`).join(', ')}. Demonstration platform demand only.
        </p>
      </section>

      {/* Quick Job Posting Create & Shortlist Management */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-6 border-t border-[var(--bb-border)] pt-6">
        <form onSubmit={handleCreateJob} className="space-y-2">
          <div className="bb-label-caps">Create Fictional Demo Posting (REC01)</div>
          <div className="flex gap-2">
            <input
              type="text"
              value={newJobTitle}
              onChange={(e) => setNewJobTitle(e.target.value)}
              placeholder="e.g. Junior Python Engineer"
              className="flex-1 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs"
            />
            <button type="submit" className="rounded-[4px] bg-[var(--bb-violet)] px-3 py-1.5 text-xs font-medium text-[var(--bb-violet-ink)] cursor-pointer">
              Publish
            </button>
          </div>
        </form>
        <div className="space-y-2">
          <div className="bb-label-caps">REC01 Shortlist ({shortlist.length})</div>
          {shortlist.length === 0 ? (
            <div className="text-xs text-[var(--bb-ink-muted)]">No candidates shortlisted yet.</div>
          ) : (
            <div className="space-y-1">
              {shortlist.map((s) => (
                <div key={s.id} className="flex items-center justify-between text-xs font-data border-b border-[var(--bb-border)] pb-1">
                  <span>{s.learner_id} → {s.posting_id}</span>
                  <HoldToConfirmButton onConfirm={() => handleRemoveShortlist(s.id)}>
                    Hold to remove
                  </HoldToConfirmButton>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Candidate Comparison, Talent Pools & Saved Searches */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6 border-t border-[var(--bb-border)] pt-6">
        <div className="bb-dossier-card p-5 space-y-3">
          <div className="bb-label-caps">Blind Candidate Comparison (2–4 Candidates)</div>
          <div className="flex flex-wrap gap-2 items-center text-xs">
            <input
              value={compareIds.join(',')}
              onChange={(e) => setCompareIds(e.target.value.split(',').map((s) => s.trim()).filter(Boolean))}
              placeholder="L050,L030,L016"
              className="flex-1 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data"
            />
            <button
              type="button"
              onClick={() => api.compareCandidates({ learner_ids: compareIds, blind_review: blindReview }).then((r) => setComparison(r.data)).catch((e) => setShortlistMsg(e.message))}
              className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer"
            >
              Compare
            </button>
          </div>
          {comparison && (
            <div className="space-y-2 text-xs">
              {comparison.candidates.map((c) => (
                <div key={c.candidate_id} className="rounded border border-[var(--bb-border)] p-2 font-data">
                  <strong>{c.candidate_id}</strong> · Verified: {c.proof_summary.verified_skills_count} · Receipts: {c.proof_summary.receipts_count} · Freshness: {Math.round((c.proof_summary.overall_freshness || 1) * 100)}%
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bb-dossier-card p-5 space-y-3">
          <div className="bb-label-caps">Talent Pools ({pools.length}) & Saved Searches ({savedSearches.length})</div>
          <div className="flex gap-2">
            <input value={newPoolName} onChange={(e) => setNewPoolName(e.target.value)} placeholder="New talent pool name..." className="flex-1 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
            <button
              type="button"
              onClick={() => newPoolName.trim() && api.createPool('REC01', { name: newPoolName.trim() }).then(() => { setNewPoolName(''); api.listPools('REC01').then((r) => setPools(r.data || [])) })}
              className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer"
            >
              Create Pool
            </button>
            <button
              type="button"
              onClick={() => queryText.trim() && api.createSavedSearch('REC01', { name: queryText.slice(0, 24), raw_query: queryText }).then(() => api.listSavedSearches('REC01').then((r) => setSavedSearches(r.data || [])))}
              className="bb-btn-titanium px-3 py-1.5 text-xs cursor-pointer"
            >
              Save Current Query
            </button>
          </div>
          <div className="text-xs font-data text-[var(--bb-ink-muted)] space-y-1">
            {pools.map((p) => <div key={p.pool_id}>Pool: {p.name} ({p.members.length} members)</div>)}
            {savedSearches.map((s) => <div key={s.search_id}>Saved Search: {s.name} — &ldquo;{s.raw_query}&rdquo;</div>)}
          </div>
        </div>
      </section>

      {/* Role Challenge Studio 2.0 & Reviewer Calibration */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6 border-t border-[var(--bb-border)] pt-6">
        <div className="bb-dossier-card p-5 space-y-3">
          <div className="bb-label-caps">Role Challenge Studio 2.0 (Fairness-Checked)</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
            <input value={rcTitle} onChange={(e) => setRcTitle(e.target.value)} placeholder="Challenge title..." className="col-span-2 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
            <select aria-label="Studio role" value={rcRole} onChange={(e) => setRcRole(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data text-xs">
              {['J01', 'J02', 'J03', 'J04', 'J05'].map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
            <select aria-label="Studio skill" value={rcSkill} onChange={(e) => setRcSkill(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data text-xs">
              {['S01', 'S02', 'S03', 'S04', 'S05', 'S08', 'S09'].map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs items-center">
            <select aria-label="Question format" value={rcFormat} onChange={(e) => setRcFormat(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data text-xs">
              {['role_simulation', 'debugging', 'scenario', 'mcq', 'architecture_design', 'practical_exercise'].map((f) => <option key={f} value={f}>{f}</option>)}
            </select>
            <label className="font-data text-xs">Time(m): <input type="number" min={5} max={120} value={rcTimeLimit} onChange={(e) => setRcTimeLimit(Number(e.target.value))} className="w-14 ml-1 rounded border border-[var(--bb-border)] px-1.5 py-0.5" /></label>
            <label className="inline-flex items-center gap-1.5 text-[11px]">
              <input type="checkbox" checked={rcAiDrafted} onChange={(e) => setRcAiDrafted(e.target.checked)} />
              AI Draft (Requires Review)
            </label>
          </div>
          <textarea rows={2} value={rcPrompt} onChange={(e) => setRcPrompt(e.target.value)} placeholder="Practical role task prompt (automatically screened for bias terms)..." className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-2 text-xs" />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => api.createRoleChallenge({ recruiter_id: 'REC01', role_id: rcRole, skill_id: rcSkill, title: rcTitle, question_format: rcFormat, time_limit_minutes: rcTimeLimit, ai_generated: rcAiDrafted, prompt_en: rcPrompt, status: 'active' }).then(() => { setRcTitle(''); setRcPrompt(''); api.listRoleChallenges('status=all&recruiter_id=REC01').then((r) => setRoleChallenges(r.data || [])) }).catch((e) => setShortlistMsg(e.message))}
              className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer"
            >
              {rcAiDrafted ? 'Submit AI Draft for Review' : 'Publish Role Challenge'}
            </button>
          </div>
          <div className="space-y-1.5 max-h-40 overflow-y-auto text-xs font-data text-[var(--bb-ink-muted)]">
            <div>Studio Challenges ({roleChallenges.length}):</div>
            {roleChallenges.slice(0, 6).map((ch) => (
              <div key={ch.challenge_id} className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--bb-border)] pt-1">
                <span>{ch.title} ({ch.skill_id} · {ch.status} · v{ch.version_history?.length || 1})</span>
                <button
                  type="button"
                  onClick={() => api.updateRoleChallenge(ch.challenge_id, { status: ch.status === 'active' ? 'archived' : 'active' }).then(() => api.listRoleChallenges('status=all&recruiter_id=REC01').then((r) => setRoleChallenges(r.data || []))).catch((e) => setShortlistMsg(e.message))}
                  className="underline text-[var(--bb-cobalt-text)] cursor-pointer"
                >
                  {ch.status === 'active' ? 'Unpublish' : 'Republish'}
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="bb-dossier-card p-5 space-y-3">
          <div className="bb-label-caps">Reviewer Calibration System</div>
          {calibration?.available_anchor_probes?.[0] && (
            <div className="text-xs space-y-2">
              <div className="rounded border border-[var(--bb-border)] p-2 bg-[var(--bb-surface-elevated)]">
                Anchor Probe #{calibration.available_anchor_probes[0].probe_id}: {calibration.available_anchor_probes[0].answer_text?.slice(0, 140)}…
              </div>
              <div className="flex items-center gap-2">
                <label className="font-data">Score (0-4):
                  <input type="number" min="0" max="4" value={calScore} onChange={(e) => setCalScore(Number(e.target.value))} className="ml-2 w-14 rounded border border-[var(--bb-border)] px-2 py-1" />
                </label>
                <button
                  type="button"
                  onClick={() => api.submitCalibration({ reviewer_id: 'REC01', probe_id: calibration.available_anchor_probes[0].probe_id, reviewer_score: calScore }).then(() => api.reviewerCalibration().then((r) => setCalibration(r.data)))}
                  className="bb-btn-titanium px-3 py-1 text-xs cursor-pointer"
                >
                  Submit Calibration
                </button>
              </div>
            </div>
          )}
          {(calibration?.reviewers || []).map((rv) => (
            <div key={rv.reviewer_id} className="font-data text-xs text-[var(--bb-ink-muted)]">
              {rv.reviewer_id}: Reliability {rv.reliability_score}% · MAE {rv.mean_absolute_error} · Status: {rv.calibration_status}
            </div>
          ))}
        </div>
      </section>

      {/* Recruiter Control Centre KPIs */}
      {recDashboard && (
        <section className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="bb-dossier-card p-3"><div className="bb-label-caps">Active Jobs</div><div className="font-data text-2xl font-semibold">{recDashboard.kpis.active_jobs_count}</div></div>
            <div className="bb-dossier-card p-3"><div className="bb-label-caps">Applications</div><div className="font-data text-2xl font-semibold">{recDashboard.kpis.applications_total}</div></div>
            <div className="bb-dossier-card p-3"><div className="bb-label-caps">Shortlisted</div><div className="font-data text-2xl font-semibold">{recDashboard.kpis.shortlisted_count}</div></div>
            <div className="bb-dossier-card p-3"><div className="bb-label-caps">Interviews</div><div className="font-data text-2xl font-semibold">{recDashboard.kpis.upcoming_schedules_count}</div></div>
            <div className="bb-dossier-card p-3"><div className="bb-label-caps">Pending Offers</div><div className="font-data text-2xl font-semibold">{recDashboard.kpis.pending_offers_count}</div></div>
            <div className="bb-dossier-card p-3"><div className="bb-label-caps">Shortlist Conv.</div><div className="font-data text-2xl font-semibold">{recDashboard.conversion_rates.shortlist_rate_pct}%</div></div>
          </div>

          {/* Interactive Recruitment Pipeline (Kanban / Accessible Table + Bulk Actions) */}
          <div className="bb-dossier-card p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="bb-label-caps">Recruitment Pipeline ({recDashboard.applications.length} Applications)</div>
              <div className="flex flex-wrap gap-2 text-xs">
                <button type="button" onClick={() => setPipelineView(pipelineView === 'table' ? 'kanban' : 'table')} className="bb-btn-titanium px-2.5 py-1 cursor-pointer">
                  {pipelineView === 'table' ? 'Kanban Pipeline View' : 'Accessible Table View'}
                </button>
                {selectedAppIds.length > 0 && (
                  <button
                    type="button"
                    onClick={() => api.bulkPipeline('REC01', { application_ids: selectedAppIds, stage: pipelineStage }).then(() => { setSelectedAppIds([]); reloadDashboard() }).catch((e) => setShortlistMsg(e.message))}
                    className="bb-btn-cobalt px-2.5 py-1 cursor-pointer"
                  >
                    Move {selectedAppIds.length} Selected → {pipelineStage}
                  </button>
                )}
              </div>
            </div>

            {recDashboard.applications.length === 0 ? (
              <p className="text-xs text-[var(--bb-ink-muted)]">No applications submitted to this organization yet.</p>
            ) : pipelineView === 'kanban' ? (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                {['applied', 'screening', 'shortlisted', 'interview', 'offer', 'hired', 'rejected'].map((stg) => (
                  <div key={stg} className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2 space-y-1.5">
                    <div className="font-data text-[10px] uppercase font-semibold">{stg.replaceAll('_', ' ')}</div>
                    {recDashboard.applications.filter((a) => a.pipeline_stage === stg).map((a) => (
                      <button
                        key={a.application_id}
                        type="button"
                        onClick={() => { setAppId(a.application_id); api.applicationDossier(a.application_id).then((r) => setDossier(r.data)) }}
                        className="w-full text-left rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] p-1.5 cursor-pointer hover:border-[var(--bb-cobalt)]"
                      >
                        <div className="font-semibold">{a.candidate_id}</div>
                        <div className="text-[10px] text-[var(--bb-ink-muted)]">{a.posting_title}</div>
                      </button>
                    ))}
                  </div>
                ))}
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-[var(--bb-border)] font-data text-[10px] uppercase">
                      <th className="py-1.5 px-2">Sel</th>
                      <th className="py-1.5 px-2">App ID</th>
                      <th className="py-1.5 px-2">Candidate</th>
                      <th className="py-1.5 px-2">Role</th>
                      <th className="py-1.5 px-2">Stage</th>
                      <th className="py-1.5 px-2">Inspect</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recDashboard.applications.map((a) => (
                      <tr key={a.application_id} className="border-b border-[var(--bb-border)]">
                        <td className="py-1.5 px-2">
                          <input
                            type="checkbox"
                            checked={selectedAppIds.includes(a.application_id)}
                            onChange={(e) => setSelectedAppIds((prev) => e.target.checked ? [...prev, a.application_id] : prev.filter((x) => x !== a.application_id))}
                          />
                        </td>
                        <td className="py-1.5 px-2 font-data">{a.application_id}</td>
                        <td className="py-1.5 px-2 font-data">{a.candidate_id}</td>
                        <td className="py-1.5 px-2">{a.posting_title}</td>
                        <td className="py-1.5 px-2 font-data">{a.pipeline_stage}</td>
                        <td className="py-1.5 px-2">
                          <button type="button" onClick={() => { setAppId(a.application_id); api.applicationDossier(a.application_id).then((r) => setDossier(r.data)) }} className="underline text-[var(--bb-cobalt-text)] cursor-pointer">
                            Open Dossier
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Applicant Pipeline, Scorecards, Scheduling, Messaging, Offers & Rejection Feedback */}
      <section className="bb-dossier-card p-5 space-y-4">
        <div className="bb-label-caps">Applicant Dossier, Pipeline, Scorecards, Scheduling, Messaging & Offers</div>
        <div className="flex flex-wrap gap-2 text-xs">
          <input value={appId} onChange={(e) => setAppId(e.target.value)} placeholder="Application ID (e.g. APP-...)" className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data min-w-[200px]" />
          <button type="button" onClick={() => appId.trim() && api.applicationDossier(appId.trim()).then((r) => setDossier(r.data)).catch((e) => setShortlistMsg(e.message))} className="bb-btn-titanium px-3 py-1.5 cursor-pointer">
            Load Dossier
          </button>
          <select value={pipelineStage} onChange={(e) => setPipelineStage(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 font-data">
            {['applied', 'screening', 'shortlisted', 'assessment', 'technical_round', 'interview', 'final_review', 'offer', 'hired', 'rejected', 'archived'].map((st) => <option key={st} value={st}>{st}</option>)}
          </select>
          <button type="button" onClick={() => appId.trim() && api.updatePipeline(appId.trim(), { stage: pipelineStage, updated_by: 'REC01' }).then(() => { reloadDashboard(); api.applicationDossier(appId.trim()).then((r) => setDossier(r.data)) })} className="bb-btn-cobalt px-3 py-1.5 cursor-pointer">
            Update Stage
          </button>
        </div>
        {dossier && (
          <div className="text-xs space-y-3 border-t border-[var(--bb-border)] pt-3">
            <div className="font-data">
              {dossier.posting_title} · Candidate {dossier.learner_id} · Stage: <strong>{dossier.pipeline_stage}</strong> · Scorecards: {dossier.scorecards.length} · Schedules: {dossier.schedules.length}
            </div>

            {/* Structured Scorecard, Interview Scheduler, Offer & Human Override */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="rounded border border-[var(--bb-border)] p-3 space-y-2">
                <div className="bb-label-caps">Schedule Interview (Conflict-Checked)</div>
                <div className="flex flex-wrap gap-2">
                  <input value={schedTime} onChange={(e) => setSchedTime(e.target.value)} className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1 font-data" />
                  <select value={schedFormat} onChange={(e) => setSchedFormat(e.target.value)} className="rounded border border-[var(--bb-border)] px-2 py-1 font-data">
                    <option value="text_multilingual">text_multilingual</option>
                    <option value="video_optional">video_optional</option>
                    <option value="onsite">onsite</option>
                  </select>
                  <button type="button" onClick={() => api.createSchedule(dossier.application_id, { scheduled_for: schedTime, format: schedFormat, duration_minutes: 30 }).then(() => { reloadDashboard(); api.applicationDossier(dossier.application_id).then((r) => setDossier(r.data)) }).catch((e) => setShortlistMsg(e.message))} className="bb-btn-cobalt px-2.5 py-1 cursor-pointer">
                    Schedule
                  </button>
                </div>
              </div>

              <div className="rounded border border-[var(--bb-border)] p-3 space-y-2">
                <div className="bb-label-caps">Structured Interview Scorecard</div>
                <div className="flex flex-wrap gap-2">
                  <select value={scRec} onChange={(e) => setScRec(e.target.value)} className="rounded border border-[var(--bb-border)] px-2 py-1 font-data">
                    {['strong_hire', 'hire', 'hold', 'no_hire'].map((r) => <option key={r} value={r}>{r}</option>)}
                  </select>
                  <input value={scReason} onChange={(e) => setScReason(e.target.value)} className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1" placeholder="Evidence reason..." />
                  <button type="button" onClick={() => api.createScorecard(dossier.application_id, { reviewer_id: 'REC01', overall_recommendation: scRec, evidence_reasons: [scReason], rubric_scores: { technical: 3, problem_solving: 3 } }).then(() => api.applicationDossier(dossier.application_id).then((r) => setDossier(r.data))).catch((e) => setShortlistMsg(e.message))} className="bb-btn-titanium px-2.5 py-1 cursor-pointer">
                    Save Scorecard
                  </button>
                </div>
              </div>

              <div className="rounded border border-[var(--bb-border)] p-3 space-y-2">
                <div className="bb-label-caps">Offer Management (Demo)</div>
                <div className="flex flex-wrap gap-2">
                  <input type="number" value={offerSalary} onChange={(e) => setOfferSalary(Number(e.target.value))} className="w-24 rounded border border-[var(--bb-border)] px-2 py-1 font-data" />
                  <input type="date" value={offerStart} onChange={(e) => setOfferStart(e.target.value)} className="rounded border border-[var(--bb-border)] px-2 py-1 font-data" />
                  <button type="button" onClick={() => api.extendOffer(dossier.application_id, { salary_offered: offerSalary, start_date: offerStart, status: 'extended' }).then(() => { reloadDashboard(); api.applicationDossier(dossier.application_id).then((r) => setDossier(r.data)) }).catch((e) => setShortlistMsg(e.message))} className="bb-btn-cobalt px-2.5 py-1 cursor-pointer">
                    Extend Demo Offer
                  </button>
                </div>
              </div>

              <div className="rounded border border-[var(--bb-border)] p-3 space-y-2">
                <div className="bb-label-caps">Human Ranking Override (Audited)</div>
                <div className="flex flex-wrap gap-2">
                  <input value={overrideReason} onChange={(e) => setOverrideReason(e.target.value)} placeholder="Recorded human review rationale..." className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1" />
                  <button type="button" onClick={() => overrideReason.trim() && api.rankingOverride(dossier.application_id, { reason: overrideReason }).then(() => { setShortlistMsg('Human ranking override audited.'); setOverrideReason('') }).catch((e) => setShortlistMsg(e.message))} className="bb-btn-titanium px-2.5 py-1 cursor-pointer">
                    Record Override
                  </button>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <input value={msgBody} onChange={(e) => setMsgBody(e.target.value)} placeholder="Message candidate..." className="flex-1 rounded border border-[var(--bb-border)] px-2 py-1" />
              <button type="button" onClick={() => msgBody.trim() && api.sendAppMessage(dossier.application_id, { sender_role: 'recruiter', sender_id: 'REC01', body: msgBody }).then(() => { setMsgBody(''); api.applicationDossier(dossier.application_id).then((r) => setDossier(r.data)) })} className="bb-btn-titanium px-2.5 py-1 cursor-pointer">
                Send Message
              </button>
              <button type="button" onClick={() => api.issueRejectionFeedback(dossier.application_id, { summary: 'Close remaining skill gaps before reapplying.' }).then(() => api.applicationDossier(dossier.application_id).then((r) => setDossier(r.data)))} className="bb-btn-titanium px-2.5 py-1 cursor-pointer">
                Send Evidence Rejection Feedback
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
