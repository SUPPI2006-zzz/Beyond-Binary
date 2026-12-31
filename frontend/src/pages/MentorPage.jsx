import { useCallback, useEffect, useState } from 'react'
import { BookOpen, Calendar, CheckCircle2, Code2, FolderGit2, GraduationCap, Sparkles } from 'lucide-react'
import { api } from '../services/api'

export default function MentorPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [tab, setTab] = useState('mentor')
  const [modes, setModes] = useState([])
  const [selectedMode, setSelectedMode] = useState('placement_prep')
  const [chatMsg, setChatMsg] = useState('')
  const [chatReply, setChatReply] = useState(null)
  const [memories, setMemories] = useState([])
  const [memoryInput, setMemoryInput] = useState('')

  const [profile, setProfile] = useState({ institution: '', branch: '', semester: '', daily_study_hours: 2.5, prep_deadline: '', learning_goals: '' })
  const [events, setEvents] = useState([])
  const [evForm, setEvForm] = useState({ title: '', event_type: 'exam', event_date: '' })

  const [courses, setCourses] = useState([])
  const [courseForm, setCourseForm] = useState({ course_name: '', provider: 'Custom', access_expiry_date: '', lectures_csv: 'title,duration_mins,completed\nIntro,30,false' })

  const [plan, setPlan] = useState(null)
  const [missedDate, setMissedDate] = useState('')

  const [dsaBank, setDsaBank] = useState([])
  const [codingData, setCodingData] = useState({ logs: [], independent_count: 0, assisted_count: 0 })
  const [codingForm, setCodingForm] = useState({ title: '', topic: 'Hashing', language: 'cpp', solve_mode: 'independent' })
  const [revQueue, setRevQueue] = useState([])

  const [projects, setProjects] = useState([])
  const [projTitle, setProjTitle] = useState('')
  const [reviews, setReviews] = useState(null)
  const [statusMsg, setStatusMsg] = useState('')
  const [error, setError] = useState(null)

  const loadAll = useCallback(async (lid) => {
    setError(null)
    try {
      const [mRes, pRes, eRes, cRes, plRes, codRes, dsaRes, rvRes, prRes, revRes, memRes] = await Promise.all([
        api.mentorModes().catch(() => ({ data: [] })),
        api.getMentorProfile(lid),
        api.listMentorEvents(lid),
        api.listMentorCourses(lid),
        api.getMentorPlan(lid),
        api.listMentorCoding(lid),
        api.mentorDsaBank(),
        api.mentorRevisionQueue(lid),
        api.listMentorProjects(lid),
        api.mentorReviews(lid),
        api.listMentorMemory(lid),
      ])
      setModes(mRes.data || [])
      if (pRes.data) setProfile(pRes.data)
      setEvents(eRes.data || [])
      setCourses(cRes.data || [])
      setPlan(plRes.data || null)
      setCodingData(codRes.data || { logs: [], independent_count: 0, assisted_count: 0 })
      setDsaBank(dsaRes.data || [])
      setRevQueue(rvRes.data || [])
      setProjects(prRes.data || [])
      setReviews(revRes.data || null)
      setMemories(memRes.data || [])
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    loadAll(learnerId)
  }, [learnerId, loadAll])

  const handleChat = async (e) => {
    e.preventDefault()
    if (!chatMsg.trim()) return
    setError(null)
    try {
      const res = await api.mentorChat({ learner_id: learnerId, specialist_mode: selectedMode, message: chatMsg })
      setChatReply(res.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSaveProfile = async (e) => {
    e.preventDefault()
    const res = await api.saveMentorProfile(learnerId, profile)
    setProfile(res.data)
    setStatusMsg('Mentor profile & constraints saved.')
  }

  const handleAddEvent = async (e) => {
    e.preventDefault()
    if (!evForm.title || !evForm.event_date) return
    await api.addMentorEvent(learnerId, evForm)
    setEvForm({ title: '', event_type: 'exam', event_date: '' })
    const res = await api.listMentorEvents(learnerId)
    setEvents(res.data || [])
  }

  const handleAddCourse = async (e) => {
    e.preventDefault()
    if (!courseForm.course_name) return
    const res = await api.addMentorCourse(learnerId, courseForm)
    setCourses(res.data || [])
    setCourseForm({ ...courseForm, course_name: '' })
  }

  const handleGeneratePlan = async () => {
    const res = await api.generateMentorPlan({ learner_id: learnerId, deadline_date: profile.prep_deadline || undefined })
    setPlan(res.data)
  }

  const handleTaskStatus = async (blockId, status) => {
    if (!plan?.plan_id) return
    const res = await api.updateMentorTask(plan.plan_id, { learner_id: learnerId, block_id: blockId, status })
    setPlan((p) => ({ ...p, daily_tasks: res.data.daily_tasks }))
  }

  const handleReschedule = async () => {
    if (!plan?.plan_id || !missedDate) return
    const res = await api.rescheduleMentorPlan(plan.plan_id, { learner_id: learnerId, missed_dates: [missedDate] })
    setPlan((p) => ({ ...p, daily_tasks: res.data.daily_tasks }))
    setStatusMsg(res.data.explanation)
  }

  const handleLogCoding = async (e) => {
    e.preventDefault()
    if (!codingForm.title) return
    const res = await api.logMentorCoding(learnerId, codingForm)
    setCodingData(res.data)
    setCodingForm({ ...codingForm, title: '' })
  }

  const handleAddProject = async (e) => {
    e.preventDefault()
    if (!projTitle.trim()) return
    const res = await api.createMentorProject(learnerId, { title: projTitle, domain: 'Full-Stack' })
    setProjects(res.data || [])
    setProjTitle('')
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-6">
      <div className="border-b border-[var(--bb-border)] pb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Phase 6.5B · Personalized AI Career Mentor & Placement Prep</div>
          <h1 className="font-editorial text-4xl font-semibold mt-1 inline-flex items-center gap-3">
            <GraduationCap className="h-8 w-8 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
            AI Career Mentor & Placement Studio
          </h1>
          <p className="mt-1 text-sm text-[var(--bb-ink-muted)]">
            10 specialist mentor modes, exam-aware study planner, course expiry radar, independent DSA tracker, and project studio.
          </p>
        </div>
        <select aria-label="Learner" value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
          {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
        </select>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          { id: 'mentor', label: 'AI Career Mentor', icon: Sparkles },
          { id: 'profile', label: 'Profile & Exams', icon: Calendar },
          { id: 'planner', label: 'Roadmap & Planner', icon: CheckCircle2 },
          { id: 'courses', label: 'Courses & Expiry', icon: BookOpen },
          { id: 'dsa', label: 'Independent DSA', icon: Code2 },
          { id: 'projects', label: 'Projects & Reviews', icon: FolderGit2 },
        ].map((t) => {
          const Icon = t.icon
          return (
            <button key={t.id} type="button" onClick={() => setTab(t.id)} className={`px-3 py-2 text-xs rounded inline-flex items-center gap-1.5 cursor-pointer ${tab === t.id ? 'bb-btn-cobalt' : 'bb-btn-titanium'}`}>
              <Icon className="h-3.5 w-3.5" aria-hidden="true" /> {t.label}
            </button>
          )
        })}
      </div>

      {statusMsg && <div className="rounded border border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] p-2.5 text-xs font-data">{statusMsg}</div>}
      {error && <div role="alert" className="rounded border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-xs">{error}</div>}

      {tab === 'mentor' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bb-dossier-card p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="bb-label-caps">10 Specialist Mentor Modes</div>
              <select aria-label="Specialist Mode" value={selectedMode} onChange={(e) => setSelectedMode(e.target.value)} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs">
                {modes.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
              </select>
            </div>
            <form onSubmit={handleChat} className="space-y-3">
              <textarea rows={3} value={chatMsg} onChange={(e) => setChatMsg(e.target.value)} placeholder="Ask your mentor about DSA patterns, expiring courses, exam schedules, or project architecture..." className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 text-xs" />
              <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">Ask Mentor</button>
            </form>
            {chatReply && (
              <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 space-y-2 text-xs">
                <div className="font-semibold text-[var(--bb-cobalt-text)]">{chatReply.specialist_label}</div>
                <p>{chatReply.reply}</p>
              </div>
            )}
          </div>

          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">User-Controlled Memory ({memories.length})</div>
            <div className="flex gap-2">
              <input value={memoryInput} onChange={(e) => setMemoryInput(e.target.value)} placeholder="Remember goal or preference..." className="flex-1 rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
              <button type="button" onClick={async () => { if (!memoryInput.trim()) return; const r = await api.addMentorMemory(learnerId, { note_text: memoryInput, specialist_mode: selectedMode }); setMemories(r.data || []); setMemoryInput('') }} className="bb-btn-titanium px-2.5 py-1.5 text-xs cursor-pointer">Pin</button>
            </div>
            <div className="space-y-1.5 max-h-56 overflow-y-auto text-xs">
              {memories.map((m) => (
                <div key={m.id} className="flex justify-between gap-2 border-b border-[var(--bb-border)] py-1.5">
                  <span>{m.note_text}</span>
                  <button type="button" onClick={async () => { await api.deleteMentorMemory(learnerId, m.id); setMemories((prev) => prev.filter((x) => x.id !== m.id)) }} className="text-[var(--bb-coral)] text-[11px] cursor-pointer">Delete</button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'profile' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleSaveProfile} className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Editable Academic & Prep Profile</div>
            <input value={profile.institution || ''} onChange={(e) => setProfile({ ...profile, institution: e.target.value })} placeholder="Institution" className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input value={profile.branch || ''} onChange={(e) => setProfile({ ...profile, branch: e.target.value })} placeholder="Branch (e.g. CSE)" className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
              <input value={profile.semester || ''} onChange={(e) => setProfile({ ...profile, semester: e.target.value })} placeholder="Semester" className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <label className="text-xs">Daily Study Hours
                <input type="number" step="0.5" min="0.5" max="14" value={profile.daily_study_hours ?? 2.5} onChange={(e) => setProfile({ ...profile, daily_study_hours: Number(e.target.value) })} className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs mt-1" />
              </label>
              <label className="text-xs">Prep Deadline
                <input type="date" value={profile.prep_deadline || ''} onChange={(e) => setProfile({ ...profile, prep_deadline: e.target.value })} className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs mt-1" />
              </label>
            </div>
            <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs cursor-pointer">Save Profile</button>
          </form>

          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Examination & Holiday Calendar ({events.length})</div>
            <form onSubmit={handleAddEvent} className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <input value={evForm.title} onChange={(e) => setEvForm({ ...evForm, title: e.target.value })} placeholder="Exam / Event title" className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs" />
              <select value={evForm.event_type} onChange={(e) => setEvForm({ ...evForm, event_type: e.target.value })} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 text-xs">
                <option value="exam">Exam</option>
                <option value="internal_assessment">Internal</option>
                <option value="assignment">Assignment</option>
                <option value="holiday">Holiday</option>
              </select>
              <input type="date" value={evForm.event_date} onChange={(e) => setEvForm({ ...evForm, event_date: e.target.value })} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 text-xs" />
              <button type="submit" className="bb-btn-titanium px-3 py-1.5 text-xs sm:col-span-3 cursor-pointer">Add Academic Event</button>
            </form>
            <div className="space-y-1.5 max-h-44 overflow-y-auto text-xs font-data">
              {events.map((ev) => (
                <div key={ev.id} className="flex justify-between border-b border-[var(--bb-border)] py-1">
                  <span>{ev.event_date} · [{ev.event_type}] {ev.title}</span>
                  <button type="button" onClick={async () => { await api.deleteMentorEvent(learnerId, ev.id); setEvents((p) => p.filter((x) => x.id !== ev.id)) }} className="text-[var(--bb-coral)] cursor-pointer">Remove</button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'planner' && (
        <div className="bb-dossier-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="bb-label-caps">Exam-Aware Roadmap & Daily Time-Blocked Planner</div>
              {plan && <div className="font-data text-xs mt-1">Feasibility: <strong>{plan.feasibility_status}</strong> · Available: {plan.total_available_hours}h vs Required: {plan.total_required_hours}h</div>}
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={handleGeneratePlan} className="bb-btn-cobalt px-4 py-2 text-xs cursor-pointer">Generate Realistic Plan</button>
              {plan && (
                <div className="flex gap-1">
                  <input type="date" aria-label="Missed Date" value={missedDate} onChange={(e) => setMissedDate(e.target.value)} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1 text-xs" />
                  <button type="button" onClick={handleReschedule} className="bb-btn-titanium px-2.5 py-1 text-xs cursor-pointer">Reschedule Missed</button>
                </div>
              )}
            </div>
          </div>
          {plan?.tradeoff_notes && <p className="text-xs text-[var(--bb-ink-muted)]">{plan.tradeoff_notes}</p>}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {(plan?.daily_tasks || []).slice(0, 6).map((d) => (
              <div key={d.date} className="rounded border border-[var(--bb-border)] p-3 space-y-2 text-xs">
                <div className="flex justify-between font-data text-[11px]">
                  <span>Day {d.day_number} · {d.date}</span>
                  <span>{d.available_hours}h ({d.mode})</span>
                </div>
                {(d.tasks || []).map((t) => (
                  <div key={t.block_id} className="flex justify-between items-center gap-2 border-t border-[var(--bb-border)] pt-1.5">
                    <span>{t.title} ({t.status})</span>
                    <button type="button" onClick={() => handleTaskStatus(t.block_id, 'completed')} className="bb-btn-titanium px-2 py-0.5 text-[10px] cursor-pointer">Done</button>
                  </div>
                ))}
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'courses' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={handleAddCourse} className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Add External Course + CSV Lectures</div>
            <input value={courseForm.course_name} onChange={(e) => setCourseForm({ ...courseForm, course_name: e.target.value })} placeholder="Course Name" className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
            <div className="grid grid-cols-2 gap-2">
              <input value={courseForm.provider} onChange={(e) => setCourseForm({ ...courseForm, provider: e.target.value })} placeholder="Provider" className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
              <input type="date" value={courseForm.access_expiry_date} onChange={(e) => setCourseForm({ ...courseForm, access_expiry_date: e.target.value })} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
            </div>
            <textarea rows={3} value={courseForm.lectures_csv} onChange={(e) => setCourseForm({ ...courseForm, lectures_csv: e.target.value })} className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-2 font-data text-[11px]" />
            <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs cursor-pointer">Add Course</button>
          </form>
          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Course Expiry Radar ({courses.length})</div>
            {courses.map((c) => (
              <div key={c.id} className="rounded border border-[var(--bb-border)] p-3 text-xs space-y-1">
                <div className="font-semibold">{c.course_name} ({c.provider})</div>
                <div className="font-data text-[11px]">Progress: {c.progress_pct}% · Remaining: {c.remaining_hours}h · Feasibility: {c.feasibility}</div>
                {c.deadline_warning && <div className="text-[var(--bb-amber-ink)] font-data text-[11px]">{c.deadline_warning}</div>}
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'dsa' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Independent vs AI-Assisted Coding Tracker</div>
            <div className="font-data text-xs">Independent: <strong>{codingData.independent_count}</strong> · Assisted/Hints: <strong>{codingData.assisted_count}</strong></div>
            <form onSubmit={handleLogCoding} className="space-y-2">
              <input value={codingForm.title} onChange={(e) => setCodingForm({ ...codingForm, title: e.target.value })} placeholder="Problem Title" className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
              <div className="grid grid-cols-2 gap-2">
                <select value={codingForm.language} onChange={(e) => setCodingForm({ ...codingForm, language: e.target.value })} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 text-xs">
                  <option value="cpp">C++ (STL)</option>
                  <option value="python">Python</option>
                </select>
                <select value={codingForm.solve_mode} onChange={(e) => setCodingForm({ ...codingForm, solve_mode: e.target.value })} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1.5 text-xs">
                  <option value="independent">Independent</option>
                  <option value="with_hints">With Hints</option>
                  <option value="ai_assisted">AI Assisted</option>
                  <option value="viewed_solution">Viewed Solution</option>
                </select>
              </div>
              <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs cursor-pointer">Log Coding Attempt</button>
            </form>
            <div className="space-y-1 text-xs font-data">
              {dsaBank.map((p) => <div key={p.problem_id} className="border-b border-[var(--bb-border)] py-1">{p.problem_id} · {p.title} ({p.topic})</div>)}
            </div>
          </div>
          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Spaced Revision Queue ({revQueue.length})</div>
            {revQueue.slice(0, 8).map((r, i) => (
              <div key={`${r.target}-${i}`} className="rounded border border-[var(--bb-border)] p-2.5 text-xs">
                <div className="font-semibold">{r.target} ({r.kind})</div>
                <div className="text-[var(--bb-ink-muted)]">{r.reason}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'projects' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Project Development Studio ({projects.length})</div>
            <form onSubmit={handleAddProject} className="flex gap-2">
              <input value={projTitle} onChange={(e) => setProjTitle(e.target.value)} placeholder="New Project Title" className="flex-1 rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 text-xs" />
              <button type="submit" className="bb-btn-cobalt px-3 py-1.5 text-xs cursor-pointer">Create</button>
            </form>
            {projects.map((p) => (
              <div key={p.id} className="rounded border border-[var(--bb-border)] p-3 text-xs space-y-1">
                <div className="font-semibold">{p.title} ({p.deployment_status})</div>
                <div className="font-data text-[11px]">Tests: {String(p.testing_checklist_done)} · Security: {String(p.security_checklist_done)} · README: {String(p.readme_checklist_done)}</div>
              </div>
            ))}
          </div>
          <div className="bb-dossier-card p-5 space-y-3">
            <div className="bb-label-caps">Daily, Weekly & Monthly Readiness Reviews</div>
            {reviews && (
              <div className="space-y-2 text-xs font-data">
                <div>Daily: {reviews.daily_review.completed_tasks} completed / {reviews.daily_review.pending_tasks} pending</div>
                <div>Weekly: {reviews.weekly_review.independent_problems_solved} independent / {reviews.weekly_review.assisted_or_hint_problems} assisted</div>
                <div>Monthly: {reviews.monthly_placement_review.demonstrated_skills_count} demonstrated skills, {reviews.monthly_placement_review.completed_interviews_count} interviews</div>
                <div className="text-[11px] text-[var(--bb-ink-muted)]">{reviews.monthly_placement_review.honesty_note}</div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
