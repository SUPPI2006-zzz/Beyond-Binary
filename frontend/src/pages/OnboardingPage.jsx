import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Sparkles, GraduationCap, BookOpen, Compass, Briefcase,
  RefreshCw, Code2, UserCheck, ArrowRight, ArrowLeft, Search, CheckCircle2,
} from 'lucide-react'
import { apiRequest } from '../services/api'

const PROFILE_ICONS = {
  beginner: Sparkles,
  school_student: BookOpen,
  college_student: GraduationCap,
  self_taught: Code2,
  fresher: UserCheck,
  job_seeker: Briefcase,
  working_professional: Compass,
  career_switcher: RefreshCw,
}

export default function OnboardingPage() {
  const [catalog, setCatalog] = useState(null)
  const [step, setStep] = useState(1) // 1..4
  const [profileId, setProfileId] = useState('beginner')
  const [goals, setGoals] = useState(['explore'])
  const [experience, setExperience] = useState('none')
  const [language, setLanguage] = useState('en')
  const [weeklyHours, setWeeklyHours] = useState(6)
  const [interest, setInterest] = useState('')
  const [recs, setRecs] = useState([])
  const [recLoading, setRecLoading] = useState(false)
  const [recMethod, setRecMethod] = useState(null)
  const [savedNotice, setSavedNotice] = useState(false)
  const [filterCat, setFilterCat] = useState('All')
  const [search, setSearch] = useState('')

  useEffect(() => {
    apiRequest('/onboarding/catalog')
      .then((res) => setCatalog(res.data))
      .catch(() => {})
    apiRequest('/onboarding/preferences/L050')
      .then((res) => {
        const d = res?.data
        if (!d) return
        if (d.profile_id) setProfileId(d.profile_id)
        if (Array.isArray(d.goals) && d.goals.length) setGoals(d.goals)
        if (d.experience_level) setExperience(d.experience_level)
        if (d.language) setLanguage(d.language)
        if (d.weekly_hours) setWeeklyHours(d.weekly_hours)
        if (typeof d.interest === 'string') setInterest(d.interest)
      })
      .catch(() => {})
  }, [])

  const toggleGoal = (id) => {
    setGoals((prev) => (prev.includes(id) ? prev.filter((g) => g !== id) : [...prev, id]))
  }

  const fetchRecommendations = async () => {
    setRecLoading(true)
    setSavedNotice(false)
    try {
      await apiRequest('/onboarding/preferences/L050', {
        method: 'PUT',
        body: { profile_id: profileId, goals, experience_level: experience, language, weekly_hours: weeklyHours, interest },
      })
      setSavedNotice(true)
    } catch {
      // non-fatal for recommendation display
    }
    try {
      const res = await apiRequest('/onboarding/recommend', {
        method: 'POST',
        body: { profile_id: profileId, goals, experience_level: experience, interest, language },
      })
      setRecs(res.data?.recommendations || [])
      setRecMethod(res.data?.method || null)
    } catch {
      setRecs([])
    } finally {
      setRecLoading(false)
    }
  }

  const allExploreItems = useMemo(() => {
    if (!catalog) return []
    const items = [
      ...(catalog.learning_paths || []).map((p) => ({ ...p, kind: 'Beginner Path', label: p.title })),
      ...(catalog.organizer_roles || []).map((r) => ({ ...r, kind: 'Organizer Role', label: r.title })),
      ...(catalog.curated_roles || []).map((r) => ({ ...r, kind: 'Curated Role', label: r.title })),
    ]
    const q = search.trim().toLowerCase()
    return items.filter((item) => {
      const catOk = filterCat === 'All' || item.kind === filterCat
      const qOk = !q || item.label.toLowerCase().includes(q)
      return catOk && qOk
    })
  }, [catalog, filterCat, search])

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 md:px-8 space-y-6">
      <div className="border-b border-[var(--bb-border)] pb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Personalized Onboarding · No Mandatory Job Role</div>
          <h1 className="font-editorial text-3xl md:text-4xl font-bold mt-1 text-[var(--bb-ink)]">
            {step === 1 && 'Tell us about yourself'}
            {step === 2 && 'What do you want to achieve?'}
            {step === 3 && 'Personalize your learning'}
            {step === 4 && 'Your recommended starting paths'}
          </h1>
        </div>
        <div className="font-data text-xs text-[var(--bb-cobalt-text)]">
          Step {step} / 4
        </div>
      </div>

      {/* Animated Progress Bar */}
      <div className="h-1.5 w-full rounded-full bg-[var(--bb-border)] overflow-hidden">
        <div
          className="h-full bg-[var(--bb-cobalt)] transition-all duration-300"
          style={{ width: `${(step / 4) * 100}%` }}
        />
      </div>

      {/* STEP 1: Learner Profile Selection */}
      {step === 1 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {(catalog?.learner_profiles || []).map((p) => {
            const Icon = PROFILE_ICONS[p.id] || Sparkles
            const selected = profileId === p.id
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => setProfileId(p.id)}
                data-selected={selected}
                className="bb-choice-card p-4 text-left space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className={`inline-flex h-8 w-8 items-center justify-center rounded-[8px] ${selected ? 'bg-[var(--bb-cobalt)] text-white' : 'bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)]'}`}>
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  {selected && <CheckCircle2 className="h-4 w-4 text-[var(--bb-emerald-ink)]" aria-hidden="true" />}
                </div>
                <div className="text-sm font-semibold text-[var(--bb-ink)]">{p.label}</div>
                <div className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">{p.description}</div>
              </button>
            )
          })}
        </div>
      )}

      {/* STEP 2: Multi-Select Learning Goals */}
      {step === 2 && (
        <div className="flex flex-wrap gap-2.5">
          {(catalog?.learning_goals || []).map((g) => {
            const selected = goals.includes(g.id)
            return (
              <button
                key={g.id}
                type="button"
                onClick={() => toggleGoal(g.id)}
                data-selected={selected}
                className="bb-choice-card px-4 py-2.5 text-xs font-medium text-[var(--bb-ink)] inline-flex items-center gap-2"
              >
                {selected && <CheckCircle2 className="h-3.5 w-3.5 text-[var(--bb-emerald-ink)]" aria-hidden="true" />}
                <span>{g.label}</span>
              </button>
            )
          })}
        </div>
      )}

      {/* STEP 3: Experience, Language, Weekly Budget & Interests */}
      {step === 3 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 rounded-[16px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-6">
          <label className="block space-y-1 text-xs">
            <span className="bb-label-caps">Current Experience Level</span>
            <select value={experience} onChange={(e) => setExperience(e.target.value)} className="w-full rounded-[8px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm text-[var(--bb-ink)]">
              <option value="none">None / Complete Beginner</option>
              <option value="basic">Basic / Learning Fundamentals</option>
              <option value="intermediate">Intermediate / Built Projects</option>
              <option value="experienced">Experienced Professional</option>
            </select>
          </label>
          <label className="block space-y-1 text-xs">
            <span className="bb-label-caps">Preferred Learning Language</span>
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className="w-full rounded-[8px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm text-[var(--bb-ink)]">
              <option value="en">English</option>
              <option value="kn">ಕನ್ನಡ (Kannada)</option>
            </select>
          </label>
          <label className="block space-y-1 text-xs">
            <span className="bb-label-caps">Weekly Learning Hours: {weeklyHours}h/week</span>
            <input type="range" min={2} max={25} value={weeklyHours} onChange={(e) => setWeeklyHours(Number(e.target.value))} className="w-full accent-[var(--bb-cobalt)]" />
          </label>
          <label className="block space-y-1 text-xs">
            <span className="bb-label-caps">Areas of Interest (optional)</span>
            <input type="text" value={interest} onChange={(e) => setInterest(e.target.value)} placeholder="e.g. AI, data, web design, cybersecurity" className="w-full rounded-[8px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm text-[var(--bb-ink)]" />
          </label>
        </div>
      )}

      {/* STEP 4: Recommendations + Searchable Career & Learning Path Catalog */}
      {step === 4 && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center gap-2 font-data text-[11px]">
            {savedNotice && (
              <span className="rounded-[6px] border border-[var(--bb-emerald)] px-2.5 py-1 text-[var(--bb-emerald-ink)]">
                ✓ Preferences saved to Neon PostgreSQL
              </span>
            )}
            {recMethod && (
              <span className="rounded-[6px] border border-[var(--bb-border-strong)] px-2.5 py-1 text-[var(--bb-ink-muted)]">
                Source: {recMethod === 'live_gemini_career_discovery' ? 'Live Gemini AI' : 'Deterministic Fallback'}
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {recLoading ? (
              <div className="font-data text-xs text-[var(--bb-ink-muted)]">Computing personalized paths…</div>
            ) : (
              recs.map((r) => (
                <div key={r.id} className="rounded-[14px] border border-[var(--bb-cobalt)] bg-[var(--bb-surface)] p-5 space-y-2.5">
                  <span className="bb-lime-chip rounded-[4px] px-2 py-0.5 text-[10px] uppercase">{r.type.replace('_', ' ')}</span>
                  <h3 className="font-editorial text-xl font-bold text-[var(--bb-ink)]">{r.title}</h3>
                  <p className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">{r.reason}</p>
                  <Link to={r.next_url} className="bb-btn-cobalt inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold no-underline">
                    <span>Start Path</span>
                    <ArrowRight className="h-3 w-3" aria-hidden="true" />
                  </Link>
                </div>
              ))
            )}
          </div>

          <div className="space-y-3 border-t border-[var(--bb-border)] pt-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-1.5">
                {['All', 'Beginner Path', 'Organizer Role', 'Curated Role'].map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => setFilterCat(cat)}
                    className={`rounded-[6px] border px-2.5 py-1 font-data text-[11px] cursor-pointer ${
                      filterCat === cat
                        ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                        : 'border-[var(--bb-border)] bg-[var(--bb-surface)] text-[var(--bb-ink-muted)]'
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
              <label className="relative flex items-center">
                <Search className="h-3.5 w-3.5 text-[var(--bb-ink-subtle)] absolute left-2.5" aria-hidden="true" />
                <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search paths or roles…" className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] pl-8 pr-3 py-1 text-xs text-[var(--bb-ink)]" />
              </label>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 max-h-[340px] overflow-y-auto pr-1">
              {allExploreItems.map((item) => (
                <div key={`${item.kind}-${item.id}`} className="rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-xs font-semibold text-[var(--bb-ink)]">{item.label}</div>
                    <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">{item.kind}</div>
                  </div>
                  <Link to="/roadmap" className="font-data text-[11px] text-[var(--bb-cobalt-text)] hover:underline no-underline">Explore</Link>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Navigation Footer */}
      <div className="flex items-center justify-between pt-4 border-t border-[var(--bb-border)]">
        <div className="flex items-center gap-3">
          {step > 1 && (
            <button type="button" onClick={() => setStep((s) => s - 1)} className="bb-btn-titanium inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold cursor-pointer">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Back</span>
            </button>
          )}
          <Link to="/learner" className="font-data text-xs text-[var(--bb-ink-muted)] hover:text-[var(--bb-ink)] no-underline">
            Skip to Dashboard
          </Link>
        </div>

        {step < 4 ? (
          <button
            type="button"
            onClick={() => {
              if (step === 3) fetchRecommendations()
              setStep((s) => s + 1)
            }}
            className="bb-btn-cobalt inline-flex items-center gap-1.5 px-5 py-2.5 text-xs font-semibold cursor-pointer"
          >
            <span>{step === 3 ? 'See Recommendations' : 'Continue'}</span>
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        ) : (
          <Link to="/learner" className="bb-btn-cobalt inline-flex items-center gap-1.5 px-5 py-2.5 text-xs font-semibold no-underline">
            <span>Go to Learner Dossier</span>
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        )}
      </div>
    </div>
  )
}
