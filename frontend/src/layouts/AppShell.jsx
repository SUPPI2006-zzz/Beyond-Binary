import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Compass,
  LayoutDashboard,
  ClipboardCheck,
  Map,
  ShieldCheck,
  Briefcase,
  MessageSquare,
  Sun,
  Moon,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { useTheme } from '../context/ThemeContext'
import { useMotionMode } from '../context/MotionContext'
import { MOTION_MODES, MOTION_MODE_LABELS } from '../animations/config'
import { SplitMark } from '../components/SplitMark'
import { PillIndicator, OriginMenu } from '../components/MotionPrimitives'

const NAV_ITEMS = [
  { to: '/', label: 'Dossier', short: 'Home', icon: Compass, code: '01' },
  { to: '/learner', label: 'Learner', short: 'Learner', icon: LayoutDashboard, code: '02' },
  { to: '/assessment', label: 'Assessment', short: 'Assess', icon: ClipboardCheck, code: '03' },
  { to: '/roadmap', label: 'Roadmap', short: 'Roadmap', icon: Map, code: '04' },
  { to: '/passport', label: 'Passport', short: 'Passport', icon: ShieldCheck, code: '05' },
  { to: '/recruiter', label: 'Recruiter', short: 'Recruit', icon: Briefcase, code: '06' },
  { to: '/assistant', label: 'Assistant', short: 'RAG', icon: MessageSquare, code: '07' },
]

export function AppShell() {
  const { theme, toggleTheme } = useTheme()
  const { mode, setMode, prefersReduced } = useMotionMode()
  const [drawerOpen, setDrawerOpen] = useState(false)
  const location = useLocation()

  return (
    <div className="min-h-screen flex flex-col bg-[var(--bb-bg)] text-[var(--bb-ink)]">
      {/* Top navigation bar — glass on Immersive/Balanced, solid in Lite */}
      <header className="sticky top-0 z-40 bb-glass border-b border-[var(--bb-border)]">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 md:px-8">
          <NavLink to="/" className="inline-flex items-center gap-2.5 text-[var(--bb-ink)] no-underline">
            <SplitMark state="verified" size={22} />
            <div className="leading-none">
              <div className="font-editorial text-lg font-semibold tracking-tight">Beyond Binary</div>
              <div className="bb-label-caps text-[10px]">Evidence Dossier · CB26-038</div>
            </div>
          </NavLink>

          {/* Desktop navigation rail */}
          <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active = item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to)
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className="relative inline-flex items-center gap-1.5 rounded-[4px] px-3 py-1.5 text-sm font-medium text-[var(--bb-ink)] no-underline"
                >
                  {active && <PillIndicator layoutId="desktop-nav-pill" />}
                  <span className="relative z-10 font-data text-[10px] text-[var(--bb-ink-subtle)]">{item.code}</span>
                  <span className="relative z-10">{item.label}</span>
                </NavLink>
              )
            })}
          </nav>

          {/* Right controls: Theme & Motion Mode */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
              className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 text-xs font-medium text-[var(--bb-ink)] cursor-pointer hover:bg-[var(--bb-surface)]"
            >
              {theme === 'dark' ? <Sun className="h-3.5 w-3.5" aria-hidden="true" /> : <Moon className="h-3.5 w-3.5" aria-hidden="true" />}
              <span className="hidden sm:inline">{theme === 'dark' ? 'Light' : 'Dark'}</span>
            </button>

            <OriginMenu triggerLabel={`Motion: ${MOTION_MODE_LABELS[mode].name}`} triggerIcon={SlidersHorizontal}>
              {(close) => (
                <div className="space-y-1">
                  <div className="px-2 py-1 bb-label-caps">Motion Mode</div>
                  {prefersReduced && (
                    <div className="px-2 pb-1 text-[11px] text-[var(--bb-ink-muted)]">
                      OS prefers-reduced-motion detected (Lite default).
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

      {/* Main page content */}
      <main id="main-content" className="flex-1 pb-20 lg:pb-8">
        <Outlet />
      </main>

      {/* Footer ledger rule */}
      <footer className="hidden lg:block border-t border-[var(--bb-border)] py-4 px-8">
        <div className="mx-auto flex max-w-7xl items-center justify-between text-xs text-[var(--bb-ink-muted)]">
          <span className="font-editorial">Beyond Binary — Ability beyond credentials.</span>
          <span className="font-data">Team CB26-038 · CodeBharat 2026 · Motion: {mode} · Theme: {theme}</span>
        </div>
      </footer>

      {/* Mobile bottom navigation */}
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 left-0 right-0 z-40 bb-glass border-t border-[var(--bb-border)] grid grid-cols-5 px-1 py-1.5"
      >
        {NAV_ITEMS.slice(0, 5).map((item) => {
          const Icon = item.icon
          const active = item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to)
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={`relative flex flex-col items-center justify-center rounded-[4px] py-1 text-[10px] font-medium no-underline ${
                active ? 'text-[var(--bb-ink)] font-semibold' : 'text-[var(--bb-ink-muted)]'
              }`}
            >
              {active && <PillIndicator layoutId="mobile-nav-pill" />}
              <Icon className="relative z-10 h-4 w-4 mb-0.5" aria-hidden="true" />
              <span className="relative z-10">{item.short}</span>
            </NavLink>
          )
        })}
      </nav>

      {/* Collapsible secondary mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex justify-end bg-black/30" role="dialog" aria-modal="true" aria-label="Navigation index">
          <div className="w-72 bg-[var(--bb-bg)] border-l border-[var(--bb-border-strong)] p-4 flex flex-col gap-3">
            <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2">
              <span className="bb-label-caps">Dossier Index</span>
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                aria-label="Close index menu"
                className="p-1 rounded-[4px] border border-[var(--bb-border)] cursor-pointer"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setDrawerOpen(false)}
                className="flex items-center justify-between border-b border-[var(--bb-border)] py-2 text-sm text-[var(--bb-ink)] no-underline"
              >
                <span className="flex items-center gap-2">
                  <span className="font-data text-xs text-[var(--bb-ink-subtle)]">{item.code}</span>
                  <span>{item.label}</span>
                </span>
              </NavLink>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
