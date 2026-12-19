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

  useEffect(() => {
    api.jobs().then((res) => setJobs(res.data || [])).catch(() => {})
    api.skillDemand().then((res) => setDemand(res.data)).catch(() => {})
    api.recruiterShortlist('REC01').then((res) => setShortlist(res.data || [])).catch(() => {})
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
              <Bar dataKey="orgs" fill="var(--bb-violet)" isAnimationActive={config.chartAnimations !== 'off'} radius={[0, 0, 0, 0]} />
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
    </div>
  )
}
