import { useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { isSupabaseConfigured, supabase } from '../lib/supabase'
import { apiRequest } from '../services/api'
import { SplitMark } from '../components/SplitMark'
import { ProgressButton, PillIndicator } from '../components/MotionPrimitives'

export default function AuthPage() {
  const [tab, setTab] = useState('login') // 'login' | 'register' | 'forgot'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [fullName, setFullName] = useState('')
  const [accountType, setAccountType] = useState('learner')
  const [consent, setConsent] = useState(false)
  const [showPw, setShowPw] = useState(false)
  const [status, setStatus] = useState('idle')
  const [message, setMessage] = useState(null)
  const [error, setError] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setStatus('loading')
    setError(null)
    setMessage(null)

    try {
      if (tab === 'register') {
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
        if (!isSupabaseConfigured || !supabase) {
          setMessage('Server-side validation passed. Live account creation is pending Supabase URL & publishable key configuration.')
          setStatus('idle')
          return
        }
        const { error: supaErr } = await supabase.auth.signUp({
          email,
          password,
          options: {
            emailRedirectTo: `${window.location.origin}/auth`,
            data: { full_name: fullName, requested_account_type: accountType },
          },
        })
        if (supaErr) throw supaErr
        setMessage('Registration submitted. Please confirm your email address using the link sent to your inbox.')
      } else if (tab === 'login') {
        if (!isSupabaseConfigured || !supabase) {
          setError('Live Supabase Auth is not configured in this environment. Use synthetic demo views until VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY are set.')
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
        // Generic response to avoid account enumeration
        setMessage('If this email is registered, a password recovery link has been sent.')
      }
      setStatus('idle')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }

  return (
    <div className="mx-auto max-w-lg px-4 py-12 md:px-8 space-y-6">
      <div className="border-b border-[var(--bb-border)] pb-4">
        <div className="bb-label-caps">Authentication · Supabase Auth</div>
        <h1 className="font-editorial text-4xl font-semibold mt-1">Sign in or Register</h1>
      </div>

      <div className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-3 text-xs">
        <SplitMark
          state={isSupabaseConfigured ? 'verified' : 'provisional'}
          showLabel
          label={isSupabaseConfigured ? 'Supabase Auth Configured' : 'Supabase Env Keys Pending (Demo Mode Active)'}
        />
      </div>

      <div className="inline-flex rounded-[4px] border border-[var(--bb-border-strong)] p-0.5 bg-[var(--bb-surface-elevated)]">
        {[['login', 'Login'], ['register', 'Register'], ['forgot', 'Reset Password']].map(([k, lbl]) => (
          <button key={k} type="button" onClick={() => { setTab(k); setError(null); setMessage(null) }} className="relative px-3 py-1.5 text-xs font-medium cursor-pointer">
            {tab === k && <PillIndicator layoutId="auth-tab-pill" />}
            <span className="relative z-10">{lbl}</span>
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="bb-dossier-card p-6 space-y-4">
        {tab === 'register' && (
          <>
            <label className="block text-xs space-y-1">
              <span className="bb-label-caps">Full Name</span>
              <input type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
            </label>
            <label className="block text-xs space-y-1">
              <span className="bb-label-caps">Account Type</span>
              <select value={accountType} onChange={(e) => setAccountType(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm">
                <option value="learner">Learner</option>
                <option value="recruiter">Recruiter (requires approval)</option>
              </select>
            </label>
          </>
        )}

        <label className="block text-xs space-y-1">
          <span className="bb-label-caps">Email Address</span>
          <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
        </label>

        {tab !== 'forgot' && (
          <label className="block text-xs space-y-1">
            <span className="bb-label-caps">Password {tab === 'register' && '(min 12 chars)'}</span>
            <div className="relative">
              <input
                type={showPw ? 'text' : 'password'}
                required
                autoComplete={tab === 'register' ? 'new-password' : 'current-password'}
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
          </label>
        )}

        {tab === 'register' && (
          <>
            <label className="block text-xs space-y-1">
              <span className="bb-label-caps">Confirm Password</span>
              <input type={showPw ? 'text' : 'password'} required value={confirm} onChange={(e) => setConfirm(e.target.value)} className="w-full rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-bg)] px-3 py-2 text-sm" />
            </label>
            <label className="flex items-start gap-2 text-xs text-[var(--bb-ink-muted)] cursor-pointer">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5" />
              <span>I consent to Beyond Binary&apos;s privacy policy. Email confirmation is required before account activation.</span>
            </label>
          </>
        )}

        <ProgressButton type="submit" state={status === 'loading' ? 'loading' : 'idle'} className="w-full">
          {tab === 'login' ? 'Sign in' : tab === 'register' ? 'Validate & register' : 'Send recovery email'}
        </ProgressButton>

        {message && <div role="status" className="text-xs text-[var(--bb-emerald-ink)] font-medium">{message}</div>}
        {error && <div role="alert" className="text-xs text-[var(--bb-coral-ink)] font-medium">{error}</div>}
      </form>
    </div>
  )
}
