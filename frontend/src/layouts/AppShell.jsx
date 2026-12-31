import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { motion } from 'motion/react'
import {
  Compass,
  LayoutDashboard,
  ClipboardCheck,
  Map,
  ShieldCheck,
  Briefcase,
  MessageSquare,
  GitBranch,
  GraduationCap,
  Mic,
  Lock,
  Bell,
  WifiOff,
  Zap,
  Sun,
  Moon,
  SlidersHorizontal,
  X,
  LogIn,
  LogOut,
  UserCheck,
} from 'lucide-react'
import { useTheme } from '../context/ThemeContext'
import { useMotionMode } from '../context/MotionContext'
import { useAuth } from '../context/AuthContext'
import { useLowBandwidth } from '../context/LowBandwidthContext'
import { api } from '../services/api'
import { MOTION_MODES, MOTION_MODE_LABELS } from '../animations/config'
import { SplitMark } from '../components/SplitMark'
import { PillIndicator, OriginMenu } from '../components/MotionPrimitives'
import { BinaryMascot } from '../components/BinaryMascot'
import { BrandIntro } from '../components/BrandIntro'
import { GlobalAnimatedBackground } from '../components/GlobalAnimatedBackground'
import { SquashToggle } from '../components/InteractiveControls'

const PRIMARY_NAV_ITEMS = [
  { to: '/', label: 'Home', short: 'Home', icon: Compass, roles: 'all' },
  { to: '/learner', label: 'Learner', short: 'Learner', icon: LayoutDashboard, roles: 'learner' },
  { to: '/assessment', label: 'Assess', short: 'Assess', icon: ClipboardCheck, roles: 'learner' },
  { to: '/roadmap', label: 'Roadmap', short: 'Roadmap', icon: Map, roles: 'learner' },
  { to: '/passport', label: 'Passport', short: 'Passport', icon: ShieldCheck, roles: 'learner' },
  { to: '/recruiter', label: 'Recruiter', short: 'Recruit', icon: Briefcase, roles: 'recruiter' },
  { to: '/assistant', label: 'Assistant', short: 'RAG', icon: MessageSquare, roles: 'all' },
]

const SUITE_NAV_ITEMS = [
  { to: '/mentor', label: 'AI Career Mentor', short: 'Mentor', icon: UserCheck, roles: 'learner' },
  { to: '/journey', label: 'Journey Hub & Labs', short: 'Journey', icon: Compass, roles: 'learner' },
  { to: '/games', label: 'Skill Games Studio', short: 'Games', icon: Zap, roles: 'learner' },
  { to: '/interviews', label: 'AI Interview', short: 'Interview', icon: Mic, roles: 'learner' },
  { to: '/proof-graph', label: 'Proof Graph & Simulator', short: 'Graph', icon: GitBranch, roles: 'all' },
  { to: '/placement', label: 'Placement Officer', short: 'Campus', icon: GraduationCap, roles: 'all' },
  { to: '/privacy', label: 'Privacy & Accessibility', short: 'Privacy', icon: Lock, roles: 'all' },
]

const ALL_NAV_ITEMS = [...PRIMARY_NAV_ITEMS, ...SUITE_NAV_ITEMS]

export function AppShell() {
  const { theme, toggleTheme } = useTheme()
  const { mode, setMode, config, prefersReduced } = useMotionMode()
  const { isAuthenticated, user, role, learnerId, recruiterId, officerId, signOut } = useAuth()
  const {
    experienceMode,
    lowBandwidth,
    toggleLowBandwidth,
    isOnline,
    offlineQueue,
    swUpdateAvailable,
    applySwUpdate,
    canInstallPwa,
    promptInstallPwa,
  } = useLowBandwidth()
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)
  const [notifs, setNotifs] = useState([])
  const location = useLocation()

  const activeRecipientId = isAuthenticated
    ? (learnerId || recruiterId || officerId || user?.id || null)
    : null

  useEffect(() => {
    if (!activeRecipientId) {
      setNotifs([])
      return
    }
    api.notifications(activeRecipientId)
      .then((res) => setNotifs(res.data || []))
      .catch(() => {})
  }, [activeRecipientId, location.pathname])

  const unreadCount = notifs.filter((n) => !n.is_read).length
  const displayName = user?.name || user?.user_metadata?.full_name || (user?.email ? user.email.split('@')[0] : 'Account')
  const filterByRole = (items) =>
    items.filter((item) => {
      if (!isAuthenticated || !role || role === 'admin' || role === 'ceo') return true
      if (item.roles === 'all') return true
      return item.roles === role
    })
  const visiblePrimaryNav = filterByRole(PRIMARY_NAV_ITEMS)
  const visibleSuiteNav = filterByRole(SUITE_NAV_ITEMS)
  const visibleNavItems = filterByRole(ALL_NAV_ITEMS)
  const dashboardRoute = role === 'recruiter' ? '/recruiter' : '/learner'

  return (
    <div className="relative min-h-screen flex flex-col bg-[var(--bb-bg)] text-[var(--bb-ink)]">
      <GlobalAnimatedBackground />
      {/* Solid opaque top navigation bar */}
      <header className="sticky top-0 z-40 bb-solid-nav">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-2 lg:gap-3 px-4 py-3 md:px-8">
          <NavLink to="/" className="inline-flex shrink-0 items-center gap-2 text-[var(--bb-ink)] no-underline whitespace-nowrap">
            <SplitMark state="verified" size={22} />
            <span className="font-editorial text-base sm:text-lg font-semibold tracking-tight whitespace-nowrap">Beyond Binary</span>
          </NavLink>

          {/* Clean desktop navigation rail + compact 2.0 Suite menu */}
          <nav aria-label="Primary" className="hidden lg:flex items-center gap-0.5 xl:gap-1">
            {visiblePrimaryNav.map((item) => {
              const active = item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to)
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={`relative inline-flex items-center rounded-[4px] px-2 xl:px-2.5 py-1.5 text-sm font-medium no-underline whitespace-nowrap transition-colors ${
                    active ? 'text-white' : 'text-[var(--bb-ink)] hover:text-[var(--bb-cobalt-text)]'
                  }`}
                >
                  {active && <PillIndicator layoutId="desktop-nav-pill" />}
                  <span className="relative z-10">{item.label}</span>
                </NavLink>
              )
            })}
            <OriginMenu triggerLabel="2.0 Suite" triggerIcon={GitBranch}>
              {(close) => (
                <div className="space-y-1">
                  <div className="px-2 py-1 bb-label-caps">Beyond Binary 2.0</div>
                  {visibleSuiteNav.map((item) => {
                    const Icon = item.icon
                    const active = location.pathname.startsWith(item.to)
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        onClick={close}
                        className={`flex items-center gap-2 rounded-[4px] px-2.5 py-2 text-xs no-underline border ${
                          active
                            ? 'bg-[var(--bb-surface)] border-[var(--bb-violet)] font-semibold text-[var(--bb-ink)]'
                            : 'border-transparent text-[var(--bb-ink)] hover:bg-[var(--bb-surface)]'
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
                        <span>{item.label}</span>
                      </NavLink>
                    )
                  })}
                </div>
              )}
            </OriginMenu>
          </nav>

          {/* Right controls: Offline/Low-Bandwidth, Notifications, Theme, Motion, Sign In */}
          <div className="flex shrink-0 items-center gap-1.5 sm:gap-2 relative">
            {!isOnline && (
              <span className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-amber)] px-2 py-1 font-data text-[10px] text-[var(--bb-amber-ink)]">
                <WifiOff className="h-3 w-3" aria-hidden="true" /> Offline ({offlineQueue.length})
              </span>
            )}
            {canInstallPwa && (
              <button
                type="button"
                onClick={() => void promptInstallPwa()}
                className="hidden sm:inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] px-2 py-1 text-[11px] font-data text-white cursor-pointer"
              >
                Install App
              </button>
            )}
            {swUpdateAvailable && (
              <button
                type="button"
                onClick={() => { applySwUpdate(); window.location.reload() }}
                className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-lime)] bg-[var(--bb-lime)] px-2 py-1 text-[11px] font-data text-[var(--bb-lime-on)] cursor-pointer"
              >
                Update Ready
              </button>
            )}
            <button
              type="button"
              onClick={toggleLowBandwidth}
              title={`Experience Mode: ${experienceMode} (Click to cycle Full / Balanced / Lite)`}
              aria-label="Cycle Experience Bandwidth Mode"
              aria-pressed={lowBandwidth}
              className={`hidden md:inline-flex items-center gap-1 rounded-[4px] border px-2 py-1 text-[11px] font-data whitespace-nowrap cursor-pointer ${
                lowBandwidth
                  ? 'border-[var(--bb-lime)] bg-[var(--bb-surface-attention)] text-[var(--bb-lime-ink)]'
                  : 'border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)]'
              }`}
            >
              <Zap className="h-3 w-3" aria-hidden="true" />
              <span className="hidden xl:inline">
                {experienceMode === 'lite' ? 'Lite Mode' : experienceMode === 'balanced' ? 'Balanced' : 'Full Mode'}
              </span>
            </button>
            <button
              type="button"
              onClick={() => setNotifOpen((o) => !o)}
              aria-label="Toggle notifications"
              className="relative inline-flex items-center rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-1.5 cursor-pointer"
            >
              <Bell className="h-3.5 w-3.5" aria-hidden="true" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 h-3.5 w-3.5 rounded-full bg-[var(--bb-cobalt)] text-white font-data text-[9px] flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>
            {notifOpen && (
              <div className="absolute right-0 top-10 z-50 w-72 bb-solid-panel p-3 shadow-lg space-y-2">
                <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-1">
                  <span className="bb-label-caps">Notifications</span>
                  <button type="button" onClick={() => setNotifOpen(false)} className="text-xs cursor-pointer">Close</button>
                </div>
                {!activeRecipientId ? (
                  <p className="text-xs text-[var(--bb-ink-muted)]">Sign in to view account notifications.</p>
                ) : notifs.length === 0 ? (
                  <p className="text-xs text-[var(--bb-ink-muted)]">No notifications yet for {activeRecipientId}.</p>
                ) : (
                  <div className="space-y-1.5 max-h-60 overflow-y-auto">
                    {notifs.slice(0, 6).map((n) => (
                      <div key={n.notification_id} className="rounded border border-[var(--bb-border)] p-2 text-xs">
                        <div className="font-semibold">{n.title}</div>
                        <div className="text-[var(--bb-ink-muted)] mt-0.5">{n.body}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
            <div className="hidden sm:flex items-center gap-1.5 pr-1">
              {theme === 'dark' ? <Moon className="h-3.5 w-3.5" aria-hidden="true" /> : <Sun className="h-3.5 w-3.5" aria-hidden="true" />}
              <SquashToggle
                id="nav-theme-toggle"
                checked={theme === 'dark'}
                onChange={() => toggleTheme()}
                ariaLabel={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              />
            </div>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              className="sm:hidden inline-flex items-center rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-1.5 text-xs cursor-pointer"
            >
              {theme === 'dark' ? <Sun className="h-3.5 w-3.5" aria-hidden="true" /> : <Moon className="h-3.5 w-3.5" aria-hidden="true" />}
            </button>

            <OriginMenu triggerLabel={MOTION_MODE_LABELS[mode].name} triggerIcon={SlidersHorizontal}>
              {(close) => (
                <div className="space-y-1">
                  <div className="px-2 py-1 bb-label-caps">Motion Mode</div>
                  {prefersReduced && (
                    <div className="px-2 pb-1 text-[11px] text-[var(--bb-ink-muted)]">
                      OS reduced-motion active (Lite default).
                    </div>
                  )}
                  {MOTION_MODES.map((m) => {
                    const selected = mode === m
                    return (
                      <button
                        key={m}
                        type="button"
                        role="menuitemradio"
                        aria-checked={selected}
                        onClick={() => {
                          setMode(m)
                          close()
                        }}
                        className={`w-full text-left rounded-[4px] px-2.5 py-2 text-xs cursor-pointer border ${
                          selected
                            ? 'bg-[var(--bb-surface)] border-[var(--bb-violet)] font-semibold'
                            : 'border-transparent hover:bg-[var(--bb-surface)]'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span>{MOTION_MODE_LABELS[m].name}</span>
                          {selected && <span className="font-data text-[10px] text-[var(--bb-violet)]">ACTIVE</span>}
                        </div>
                        <div className="text-[11px] text-[var(--bb-ink-muted)] mt-0.5">{MOTION_MODE_LABELS[m].summary}</div>
                      </button>
                    )
                  })}
                </div>
              )}
            </OriginMenu>

            {isAuthenticated ? (
              <div className="flex items-center gap-1.5">
                <NavLink
                  to={dashboardRoute}
                  title={`${user?.email || displayName}${role ? ` (${role})` : ''}`}
                  className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-emerald)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--bb-ink)] no-underline"
                >
                  <UserCheck className="h-3.5 w-3.5 text-[var(--bb-emerald-ink)]" aria-hidden="true" />
                  <span className="hidden sm:inline max-w-[120px] truncate">{displayName}</span>
                </NavLink>
                <button
                  type="button"
                  onClick={() => signOut()}
                  aria-label="Sign out"
                  className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--bb-ink)] hover:border-[var(--bb-coral)] cursor-pointer"
                >
                  <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                  <span className="hidden sm:inline">Sign Out</span>
                </button>
              </div>
            ) : (
              <NavLink
                to="/auth"
                className="bb-button-ripple inline-flex items-center gap-1.5 rounded-[4px] bg-[var(--bb-violet)] px-3 py-1.5 text-xs font-medium text-[var(--bb-violet-ink)] no-underline"
              >
                <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Sign In</span>
              </NavLink>
            )}

            <button
              type="button"
              onClick={() => setDrawerOpen(true)}
              aria-label="Open index menu"
              className="lg:hidden inline-flex items-center rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-1.5 cursor-pointer"
            >
              <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>

      {/* Main content with fast route crossfade */}
      <main id="main-content" className="flex-1 pb-20 lg:pb-8">
        <motion.div
          key={location.pathname}
          initial={mode === 'lite' ? false : { opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: config.durationFast, ease: [0.22, 1, 0.36, 1] }}
        >
          <Outlet />
        </motion.div>
      </main>

      {/* Solid footer */}
      <footer className="relative z-10 hidden lg:block border-t border-[var(--bb-border)] bg-[var(--bb-surface)] py-4 px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between text-xs text-[var(--bb-ink-muted)]">
          <span className="font-editorial">Beyond Binary — Ability beyond credentials.</span>
          <span className="font-data">Team CB26-038 · CodeBharat 2026 · Motion: {mode} · Theme: {theme}</span>
        </div>
      </footer>

      {/* Solid opaque mobile bottom navigation */}
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 left-0 right-0 z-40 bg-[var(--bb-nav-bg)] border-t border-[var(--bb-border)] grid px-1 py-1.5"
        style={{ gridTemplateColumns: `repeat(${Math.min(visibleNavItems.length, 5)}, minmax(0, 1fr))` }}
      >
        {visibleNavItems.slice(0, 5).map((item) => {
          const Icon = item.icon
          const active = item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to)
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={`relative flex flex-col items-center justify-center rounded-[4px] py-1 text-[10px] font-medium no-underline ${
                active ? 'text-white font-semibold' : 'text-[var(--bb-ink-muted)]'
              }`}
            >
              {active && <PillIndicator layoutId="mobile-nav-pill" />}
              <Icon className="relative z-10 h-4 w-4 mb-0.5" aria-hidden="true" />
              <span className="relative z-10">{item.short}</span>
            </NavLink>
          )
        })}
      </nav>

      {/* Solid opaque mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex justify-end bg-black/40" role="dialog" aria-modal="true" aria-label="Navigation index">
          <div className="w-72 bg-[var(--bb-bg)] border-l border-[var(--bb-border-strong)] p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2">
              <span className="bb-label-caps">Navigation</span>
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                aria-label="Close index menu"
                className="p-1 rounded-[4px] border border-[var(--bb-border)] cursor-pointer"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            {visibleNavItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setDrawerOpen(false)}
                className="border-b border-[var(--bb-border)] py-2 text-sm text-[var(--bb-ink)] no-underline"
              >
                {item.label}
              </NavLink>
            ))}
            {isAuthenticated ? (
              <div className="space-y-2 pt-1">
                <div className="text-xs font-data text-[var(--bb-emerald-ink)] truncate">
                  Signed in: {user?.email || displayName}
                </div>
                <button
                  type="button"
                  onClick={() => {
                    signOut()
                    setDrawerOpen(false)
                  }}
                  className="inline-flex items-center gap-1.5 py-1.5 text-sm font-semibold text-[var(--bb-coral-ink)] cursor-pointer"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  <span>Sign Out</span>
                </button>
              </div>
            ) : (
              <NavLink to="/auth" onClick={() => setDrawerOpen(false)} className="py-2 text-sm font-semibold text-[var(--bb-violet)] no-underline">
                Sign In / Register
              </NavLink>
            )}
          </div>
        </div>
      )}
      <BinaryMascot />
      <BrandIntro />
    </div>
  )
}
