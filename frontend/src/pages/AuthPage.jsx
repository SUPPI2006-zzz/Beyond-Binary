import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Eye, EyeOff, CheckCircle2, ArrowRight, ArrowLeft, GraduationCap, Briefcase } from 'lucide-react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { isNeonAuthConfigured, neonAuthClient } from '../lib/neonAuth'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton, PillIndicator } from '../components/MotionPrimitives'

const ONBOARDING_STEPS = [
  { num: 1, key: 'account', label: 'Account' },
  { num: 2, key: 'role', label: 'Role & Goals' },
  { num: 3, key: 'prefs', label: 'Preferences' },
  { num: 4, key: 'review', label: 'Review' },
]

const CAREER_ROLES = [
  { id: 'STUDENT', title: 'Student', focus: 'Fundamentals, Projects, Guidance' },
  { id: 'BEGINNER', title: 'Complete Beginner', focus: 'Start from scratch, zero experience' },
  { id: 'J01', title: 'Backend Developer', focus: 'Python, SQL, APIs' },
  { id: 'J02', title: 'Frontend Developer', focus: 'JavaScript, HTML/CSS, React' },
  { id: 'J03', title: 'Data Analyst', focus: 'SQL, Pandas, Visualization' },
  { id: 'J04', title: 'ML Engineer', focus: 'Python, Statistics, ML' },
  { id: 'J05', title: 'Full Stack Developer', focus: 'Frontend, Backend, Databases' },
  { id: 'J06', title: 'Cloud / DevOps Engineer', focus: 'Linux, Docker, CI/CD' },
  { id: 'J07', title: 'Cybersecurity Analyst', focus: 'Networking, Security, Auditing' },
  { id: 'J08', title: 'UI/UX Designer', focus: 'Wireframing, Usability, Design' },
  { id: 'UNDECIDED', title: "Not Sure Yet — Guide Me", focus: 'AI Career Discovery paths' },
]

export default function AuthPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { applyNeonSession, refreshSession, isAuthenticated, user, role, signOut } = useAuth()
  const initialTab = searchParams.get('tab') === 'register' ? 'register' : 'login'

  const [tab, setTab] = useState(initialTab) // 'login' | 'register' | 'forgot'
  const [step, setStep] = useState(1) // 1..4 for register onboarding
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [fullName, setFullName] = useState('')
  const [accountType, setAccountType] = useState('learner')
  const [selectedRole, setSelectedRole] = useState('J01')
  const [orgName, setOrgName] = useState('')
  const [language, setLanguage] = useState('en')
  const [weeklyHours, setWeeklyHours] = useState(6)
  const [consent, setConsent] = useState(false)
  const [showPw, setShowPw] = useState(false)
  const [status, setStatus] = useState('idle')
  const [message, setMessage] = useState(null)
  const [error, setError] = useState(null)
  const [resendCooldown, setResendCooldown] = useState(0)

  useEffect(() => {
    if (resendCooldown <= 0) return undefined
    const t = setTimeout(() => setResendCooldown((c) => Math.max(0, c - 1)), 1000)
    return () => clearTimeout(t)
  }, [resendCooldown])

  const pwScore =
    (password.length >= 12 ? 1 : 0) +
    (/[A-Z]/.test(password) && /[a-z]/.test(password) ? 1 : 0) +
    (/\d/.test(password) ? 1 : 0) +
    (/[^A-Za-z0-9]/.test(password) ? 1 : 0)
  const pwLabel = pwScore <= 1 ? 'Weak' : pwScore === 2 ? 'Fair' : pwScore === 3 ? 'Strong' : 'Very Strong'
  const pwColor = pwScore <= 1 ? 'var(--bb-coral)' : pwScore === 2 ? 'var(--bb-amber)' : 'var(--bb-emerald)'

  const handleResend = async () => {
    if (resendCooldown > 0 || !email.trim()) return
    setError(null)
    if (!isSupabaseConfigured || !supabase) {
      setMessage('Resend verification email requires live Supabase Auth & SMTP configuration.')
      return
    }
    try {
      const { error: rErr } = await supabase.auth.resend({ type: 'signup', email: email.trim() })
      if (rErr) throw rErr
      setResendCooldown(60)
      setMessage('Verification email resent. Please check your inbox.')
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setStatus('loading')
    setError(null)
    setMessage(null)

    try {
      if (tab === 'register') {
        if (!consent) {
          throw new Error('Please check the privacy consent box before registering.')
        }
        try {
          await apiRequest('/auth/validate-registration', {
            method: 'POST',
            body: {
              email,
              password,
              password_confirm: confirm,
              full_name: fullName,
              account_type: accountType,
              privacy_consent: consent,
            },
          })
        } catch (valErr) {
          // Only bypass if the optional validation route itself is unavailable (404) on a static host
          if (valErr?.status !== 404) {
            throw valErr
          }
        }
        if (isNeonAuthConfigured && neonAuthClient) {
          const res = await neonAuthClient.signUp.email({
            email: email.trim(),
            password,
            name: fullName.trim(),
          })
          if (res?.error) {
            throw new Error(res.error.message || `Neon Auth registration failed (${res.error.status || 'error'}).`)
          }
          if (res?.data?.user) {
            applyNeonSession(res.data, accountType)
          }
          try {
            window.localStorage.setItem('bb_preferred_language', language)
          } catch {
            // ignore storage errors
          }
          await refreshSession()
          setMessage('Account created with Neon Auth! Redirecting to your workspace...')
          setStatus('idle')
          navigate(accountType === 'recruiter' ? '/recruiter' : '/onboarding', { replace: true })
          return
        }
        if (!isSupabaseConfigured || !supabase) {
          setMessage('Server-side validation passed. Live account creation is pending Auth configuration.')
          setStatus('idle')
          return
        }
        const { error: supaErr } = await supabase.auth.signUp({
          email,
          password,
          options: {
            emailRedirectTo: `${window.location.origin}/auth`,
            data: {
              full_name: fullName,
              requested_account_type: accountType,
              preferred_language: language,
              target_role: accountType === 'learner' ? selectedRole : undefined,
              weekly_hours: accountType === 'learner' ? weeklyHours : undefined,
              organization_name: accountType === 'recruiter' ? orgName : undefined,
            },
          },
        })
        if (supaErr) throw supaErr
        setMessage('Registration submitted. Please confirm your email address using the link sent to your inbox.')
      } else if (tab === 'login') {
        if (isNeonAuthConfigured && neonAuthClient) {
          const res = await neonAuthClient.signIn.email({
            email: email.trim(),
            password,
          })
          if (res?.error) throw new Error(res.error.message || 'Invalid email or password.')
          let resolvedRole = 'learner'
          if (res?.data?.user) {
            const applied = applyNeonSession(res.data)
            resolvedRole = applied?.role || 'learner'
          }
          await refreshSession()
          setMessage('Signed in successfully with Neon Auth. Redirecting...')
          setStatus('idle')
          navigate(resolvedRole === 'recruiter' ? '/recruiter' : '/learner', { replace: true })
          return
        }
        if (!isSupabaseConfigured || !supabase) {
          setError('Live authentication is not configured. Please contact support.')
          setStatus('error')
          return
        }
        const { error: supaErr } = await supabase.auth.signInWithPassword({ email, password })
        if (supaErr) throw supaErr
        setMessage('Signed in successfully.')
      } else {
        if (!isSupabaseConfigured || !supabase) {
          setMessage('If this email is registered, a password recovery link will be sent once Supabase SMTP is configured.')
          setStatus('idle')
          return
        }
        await supabase.auth.resetPasswordForEmail(email, {
          redirectTo: `${window.location.origin}/auth`,
        })
        setMessage('If this email is registered, a password recovery link has been sent.')
      }
      setStatus('idle')
    } catch (err) {
      const fields = err?.payload?.error?.fields
      if (fields && typeof fields === 'object') {
        setError(Object.values(fields).join(' '))
      } else {
        setError(err.message)
      }
      setStatus('error')
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 md:px-8">
      <div className="grid grid-cols-1 lg:grid-cols-12 rounded-[18px] border border-[var(--bb-border)] overflow-hidden shadow-[var(--bb-shadow-depth)]">
        {/* Left Animated Cobalt-to-Midnight Artwork Panel */}
        <div
          className="lg:col-span-5 relative p-8 flex flex-col justify-between min-h-[240px] lg:min-h-[560px] text-white overflow-hidden"
          style={{ background: 'linear-gradient(155deg, #0B0B0B 0%, #0E1A40 54%, #0047FF 130%)' }}
        >
          <div aria-hidden="true" className="pointer-events-none absolute inset-0">
            <div className="absolute -top-16 -right-16 h-64 w-64 rounded-full opacity-40" style={{ background: 'radial-gradient(circle, #7868F6 0%, transparent 70%)' }} />
            <div className="absolute bottom-8 left-8 h-48 w-48 rounded-full opacity-35" style={{ background: 'radial-gradient(circle, #38D9FF 0%, transparent 70%)' }} />
            <div className="absolute right-8 bottom-14 h-20 w-20 rotate-12 rounded-[12px] border border-white/25 bg-[#101522]/80" />
            <div className="absolute right-20 bottom-24 h-6 w-6 rounded-full bg-[#CCFF00]" />
          </div>

          <div className="relative z-10 space-y-2">
            <span className="bb-lime-chip rounded-[6px] px-2.5 py-1 text-[10px] uppercase tracking-wider">
              Beyond Binary · Authentication
            </span>
            <h2 className="font-editorial text-3xl font-bold leading-tight pt-2">
              Proof-backed identity for learners &amp; teams.
            </h2>
            <p className="text-xs text-[#D9E2F5] leading-relaxed">
              Protected by {isNeonAuthConfigured ? 'Neon Better Auth' : 'secure authentication'}, email confirmation, role-based access control, and Ed25519 digital credentials.
            </p>
          </div>

          <div className="relative z-10 space-y-2 font-data text-[11px] text-[#E8EDF5]">
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-[#CCFF00]" />
              <span>Strict email &amp; 12+ char passphrase checks</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-[#38D9FF]" />
              <span>Zero college-tier or demographic bias</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-[#7868F6]" />
              <span>Recruiter accounts require approval</span>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="lg:col-span-7 bg-[var(--bb-surface)] p-6 md:p-8 space-y-6">
          <div className="bb-hero-copy border-b border-[var(--bb-border)] pb-4 flex flex-wrap items-end justify-between gap-3">
            <div>
              <div className="bb-label-caps">
                Authentication · {isNeonAuthConfigured ? 'Neon Better Auth' : isSupabaseConfigured ? 'Supabase Auth' : 'Demo Mode'}
              </div>
              <h1 className="font-editorial text-3xl font-bold mt-1 text-[var(--bb-ink)]">
                {tab === 'register' ? 'Create your dossier account' : tab === 'forgot' ? 'Recover access' : 'Sign in to Beyond Binary'}
              </h1>
            </div>
            <SplitMark
              state={isNeonAuthConfigured || isSupabaseConfigured ? 'verified' : 'provisional'}
              showLabel
              label={
                isNeonAuthConfigured
                  ? 'Neon Auth Live'
                  : isSupabaseConfigured
                    ? 'Supabase Live'
                    : 'Demo Mode'
              }
            />
          </div>

          {isAuthenticated && user && (
            <div className="rounded-[8px] border border-[var(--bb-emerald)] bg-[var(--bb-surface-elevated)] p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
              <div className="space-y-0.5">
                <div className="font-semibold text-[var(--bb-emerald-ink)]">
                  Signed in as {user.name || user.email}
                </div>
                <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">{user.email}</div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => navigate(role === 'recruiter' ? '/recruiter' : '/learner')}
                  className="rounded-[4px] bg-[var(--bb-cobalt)] px-3 py-1.5 text-xs font-medium text-white cursor-pointer"
                >
                  Open Dashboard
                </button>
                <button
                  type="button"
                  onClick={() => signOut()}
                  className="rounded-[4px] border border-[var(--bb-border-strong)] px-3 py-1.5 text-xs font-medium text-[var(--bb-ink)] cursor-pointer"
                >
                  Sign Out
                </button>
              </div>
            </div>
          )}

      {/* Mode Switcher */}
      <div className="inline-flex rounded-[6px] border border-[var(--bb-border)] p-1 bg-[var(--bb-surface)]">
        {[['login', 'Login'], ['register', 'Register'], ['forgot', 'Reset Password']].map(([k, lbl]) => (
          <button
            key={k}
            type="button"
            onClick={() => { setTab(k); setError(null); setMessage(null); setStep(1) }}
            className={`relative px-4 py-1.5 text-xs font-medium rounded-[4px] cursor-pointer ${
              tab === k ? 'text-white' : 'text-[var(--bb-ink-muted)] hover:text-[var(--bb-ink)]'
            }`}
          >
            {tab === k && <PillIndicator layoutId="auth-tab-pill" />}
            <span className="relative z-10">{lbl}</span>
          </button>
        ))}
      </div>

      {/* Multi-step Animated Onboarding Track (Register only) */}
      {tab === 'register' && (
        <div className="grid grid-cols-4 gap-2" aria-label="Onboarding progress">
          {ONBOARDING_STEPS.map((s) => {
            const done = step > s.num
            const active = step === s.num
            return (
              <button
                key={s.key}
                type="button"
                onClick={() => setStep(s.num)}
                className={`rounded-[6px] border px-3 py-2 text-left transition-colors cursor-pointer ${
                  active
                    ? 'border-[var(--bb-cobalt)] bg-[var(--bb-surface-elevated)]'
                    : done
                      ? 'border-[var(--bb-emerald)] bg-[var(--bb-surface)]'
                      : 'border-[var(--bb-border)] bg-[var(--bb-surface)] opacity-70'
                }`}
              >
                <div className="flex items-center justify-between font-data text-[10px] uppercase">
                  <span>0{s.num}</span>
                  {done && <CheckCircle2 className="h-3.5 w-3.5 text-[var(--bb-emerald-ink)]" aria-hidden="true" />}
                </div>
                <div className="text-xs font-medium mt-0.5 text-[var(--bb-ink)]">{s.label}</div>
              </button>
            )
          })}
        </div>
      )}

      <form onSubmit={handleSubmit} className="bb-reveal-card bb-dossier-card p-6 space-y-5">
        {/* REGISTER STEP 1: Account Type Choice Cards + Identity */}
        {tab === 'register' && step === 1 && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3" role="radiogroup" aria-label="Select account type">
              {[
                { id: 'learner', title: 'Learner', desc: 'Take adaptive assessments & earn signed skill passports.', icon: GraduationCap },
                { id: 'recruiter', title: 'Recruiter', desc: 'Discover verified talent & manage postings (approval required).', icon: Briefcase },
              ].map((opt) => {
                const Icon = opt.icon
                const selected = accountType === opt.id
                return (
                  <label
                    key={opt.id}
                    data-selected={selected}
                    className="bb-choice-card p-4 flex items-start gap-3"
                  >
                    <input
                      type="radio"
                      name="account_type"
                      value={opt.id}
                      checked={selected}
                      onChange={() => setAccountType(opt.id)}
                      className="sr-only"
                    />
                    <span className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-[4px] ${selected ? 'bg-[var(--bb-cobalt)] text-white' : 'bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)]'}`}>
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </span>
                    <div>
                      <div className="text-sm font-semibold text-[var(--bb-ink)]">{opt.title}</div>
                      <div className="text-xs text-[var(--bb-ink-muted)] mt-0.5">{opt.desc}</div>
                    </div>
                  </label>
                )
              })}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Full Name</span>
                <input type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
              </label>
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Email Address</span>
                <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
              </label>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Password (min 12 chars)</span>
                <div className="relative">
                  <input
                    type={showPw ? 'text' : 'password'}
                    required
                    autoComplete="new-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 pr-10 text-sm"
                  />
                  <button
                    type="button"
                    aria-label={showPw ? 'Hide password' : 'Show password'}
                    onClick={() => setShowPw((v) => !v)}
                    className="absolute right-2.5 top-2 text-[var(--bb-ink-muted)] cursor-pointer"
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
                {password.length > 0 && (
                  <div className="mt-1.5 space-y-1">
                    <div className="h-1.5 w-full rounded bg-[var(--bb-border)] overflow-hidden">
                      <div className="h-full transition-all" style={{ width: `${pwScore * 25}%`, backgroundColor: pwColor }} />
                    </div>
                    <div className="font-data text-[10px]" style={{ color: pwScore >= 3 ? 'var(--bb-emerald-ink)' : 'var(--bb-ink-muted)' }}>
                      Strength: {pwLabel}
                    </div>
                  </div>
                )}
              </label>
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Confirm Password</span>
                <input type={showPw ? 'text' : 'password'} required value={confirm} onChange={(e) => setConfirm(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
              </label>
            </div>

            <div className="flex justify-end pt-2">
              <button
                type="button"
                onClick={() => {
                  setError(null)
                  if (!fullName.trim()) {
                    setError('Please enter your full name.')
                    return
                  }
                  if (!email.trim() || !email.includes('@')) {
                    setError('Please enter a valid email address.')
                    return
                  }
                  if (password.length < 12) {
                    setError('Password must be at least 12 characters.')
                    return
                  }
                  if (!confirm) {
                    setError('Please confirm your password before continuing.')
                    return
                  }
                  if (password !== confirm) {
                    setError('Passwords do not match.')
                    return
                  }
                  setStep(2)
                }}
                className="bb-button-ripple inline-flex items-center gap-1.5 rounded-[4px] bg-[var(--bb-cobalt)] px-4 py-2 text-xs font-medium text-[var(--bb-cobalt-ink)] cursor-pointer"
              >
                <span>Next: Role & Goals</span>
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          </div>
        )}

        {/* REGISTER STEP 2: Role Selection / Organization */}
        {tab === 'register' && step === 2 && (
          <div className="space-y-4">
            {accountType === 'learner' ? (
              <>
                <div className="bb-label-caps">Select your target career role</div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3" role="radiogroup" aria-label="Target career role">
                  {CAREER_ROLES.map((r) => {
                    const selected = selectedRole === r.id
                    return (
                      <label key={r.id} data-selected={selected} className="bb-choice-card p-3.5 block">
                        <input
                          type="radio"
                          name="career_role"
                          value={r.id}
                          checked={selected}
                          onChange={() => setSelectedRole(r.id)}
                          className="sr-only"
                        />
                        <div className="flex items-center justify-between">
                          <span className="font-data text-[11px] text-[var(--bb-cobalt-text)]">{r.id}</span>
                          {selected && <span className="bb-lime-chip rounded-[2px] px-1.5 py-0.5 text-[10px]">Selected</span>}
                        </div>
                        <div className="text-sm font-semibold mt-1 text-[var(--bb-ink)]">{r.title}</div>
                        <div className="text-xs text-[var(--bb-ink-muted)] mt-0.5">{r.focus}</div>
                      </label>
                    )
                  })}
                </div>
              </>
            ) : (
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Organization Name (Recruiter Approval Required)</span>
                <input
                  type="text"
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                  placeholder="e.g. Acme Engineering Pvt Ltd"
                  className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm"
                />
              </label>
            )}

            <div className="flex items-center justify-between pt-2">
              <button type="button" onClick={() => setStep(1)} className="inline-flex items-center gap-1 text-xs text-[var(--bb-ink-muted)] cursor-pointer">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Back</span>
              </button>
              <button type="button" onClick={() => setStep(3)} className="bb-button-ripple inline-flex items-center gap-1.5 rounded-[4px] bg-[var(--bb-cobalt)] px-4 py-2 text-xs font-medium text-white cursor-pointer">
                <span>Next: Preferences</span>
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          </div>
        )}

        {/* REGISTER STEP 3: Language & Weekly Time Budget */}
        {tab === 'register' && step === 3 && (
          <div className="space-y-4">
            <div>
              <div className="bb-label-caps mb-2">Preferred Language</div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {[
                  { id: 'en', label: 'English', sub: 'Default technical prompts' },
                  { id: 'kn', label: 'ಕನ್ನಡ (Kannada)', sub: 'Bilingual prompts & feedback' },
                  { id: 'hi', label: 'हिन्दी (Hindi)', sub: 'Hindi prompts & feedback' },
                ].map((l) => (
                  <label key={l.id} data-selected={language === l.id} className="bb-choice-card p-3.5 block">
                    <input type="radio" name="lang" value={l.id} checked={language === l.id} onChange={() => setLanguage(l.id)} className="sr-only" />
                    <div className="text-sm font-semibold text-[var(--bb-ink)]">{l.label}</div>
                    <div className="text-xs text-[var(--bb-ink-muted)] mt-0.5">{l.sub}</div>
                  </label>
                ))}
              </div>
            </div>

            {accountType === 'learner' && (
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Weekly Learning Time Budget: {weeklyHours} hrs/week</span>
                <input
                  type="range"
                  min={2}
                  max={25}
                  value={weeklyHours}
                  onChange={(e) => setWeeklyHours(Number(e.target.value))}
                  className="w-full accent-[var(--bb-cobalt)]"
                />
              </label>
            )}

            <div className="flex items-center justify-between pt-2">
              <button type="button" onClick={() => setStep(2)} className="inline-flex items-center gap-1 text-xs text-[var(--bb-ink-muted)] cursor-pointer">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Back</span>
              </button>
              <button type="button" onClick={() => setStep(4)} className="bb-button-ripple inline-flex items-center gap-1.5 rounded-[4px] bg-[var(--bb-cobalt)] px-4 py-2 text-xs font-medium text-white cursor-pointer">
                <span>Next: Review & Submit</span>
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          </div>
        )}

        {/* REGISTER STEP 4: Profile Review & Privacy Consent */}
        {tab === 'register' && step === 4 && (
          <div className="space-y-4">
            <div className="rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-bg)] p-4 space-y-1.5 text-xs font-data">
              <div><span className="text-[var(--bb-ink-subtle)]">Name:</span> {fullName || '—'}</div>
              <div><span className="text-[var(--bb-ink-subtle)]">Email:</span> {email || '—'}</div>
              <div><span className="text-[var(--bb-ink-subtle)]">Account type:</span> {accountType}</div>
              <div><span className="text-[var(--bb-ink-subtle)]">Language:</span> {language.toUpperCase()}</div>
              {accountType === 'learner' && <div><span className="text-[var(--bb-ink-subtle)]">Target role:</span> {selectedRole} · {weeklyHours}h/wk</div>}
              {accountType === 'recruiter' && <div><span className="text-[var(--bb-ink-subtle)]">Organization:</span> {orgName || 'Pending'}</div>}
            </div>

            <label className="flex items-start gap-2 text-xs text-[var(--bb-ink-muted)] cursor-pointer">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 accent-[var(--bb-cobalt)]" />
              <span>I consent to Beyond Binary&apos;s privacy policy. Email confirmation is required before account activation.</span>
            </label>

            <div className="flex items-center justify-between gap-3">
              <button type="button" onClick={() => setStep(3)} className="inline-flex items-center gap-1 text-xs text-[var(--bb-ink-muted)] cursor-pointer">
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Back</span>
              </button>
              <ProgressButton type="submit" state={status === 'loading' ? 'loading' : 'idle'} className="flex-1">
                Validate & register
              </ProgressButton>
            </div>
          </div>
        )}

        {/* LOGIN & FORGOT PASSWORD */}
        {tab !== 'register' && (
          <div className="space-y-4">
            <label className="block text-xs space-y-1">
              <span className="bb-label-caps">Email Address</span>
              <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
            </label>

            {tab === 'login' && (
              <label className="block text-xs space-y-1">
                <span className="bb-label-caps">Password</span>
                <div className="relative">
                  <input
                    type={showPw ? 'text' : 'password'}
                    required
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 pr-10 text-sm"
                  />
                  <button
                    type="button"
                    aria-label={showPw ? 'Hide password' : 'Show password'}
                    onClick={() => setShowPw((v) => !v)}
                    className="absolute right-2.5 top-2 text-[var(--bb-ink-muted)] cursor-pointer"
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
                {password.length > 0 && (
                  <div className="mt-1.5 space-y-1">
                    <div className="h-1.5 w-full rounded bg-[var(--bb-border)] overflow-hidden">
                      <div className="h-full transition-all" style={{ width: `${pwScore * 25}%`, backgroundColor: pwColor }} />
                    </div>
                    <div className="font-data text-[10px]" style={{ color: pwScore >= 3 ? 'var(--bb-emerald-ink)' : 'var(--bb-ink-muted)' }}>
                      Strength: {pwLabel}
                    </div>
                  </div>
                )}
              </label>
            )}

            <ProgressButton type="submit" state={status === 'loading' ? 'loading' : 'idle'} className="w-full">
              {tab === 'login' ? 'Sign in' : 'Send recovery email'}
            </ProgressButton>
          </div>
        )}

        {message && (
          <div role="status" className="bb-success-icon text-xs text-[var(--bb-emerald-ink)] font-medium rounded-[4px] border border-[var(--bb-emerald)] bg-[var(--bb-surface-elevated)] p-3 space-y-2">
            <div>{message}</div>
            {tab === 'register' && email.trim() && (
              <button
                type="button"
                disabled={resendCooldown > 0}
                onClick={handleResend}
                className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-2.5 py-1 font-data text-[10px] text-[var(--bb-ink)] cursor-pointer disabled:opacity-50"
              >
                {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend verification email'}
              </button>
            )}
          </div>
        )}
        {error && (
          <div role="alert" className="text-xs text-[var(--bb-coral-ink)] font-medium rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-elevated)] p-3">
            {error}
          </div>
        )}
      </form>
        </div>
      </div>
    </div>
  )
}
