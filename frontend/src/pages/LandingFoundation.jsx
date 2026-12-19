import { lazy, Suspense, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Briefcase } from 'lucide-react'
import { SplitMark } from '../components/SplitMark'
import { FadeIn, SegmentedMeter } from '../components/MotionPrimitives'
import { useMotionMode } from '../context/MotionContext'

const SilkCanvas = lazy(() => import('../components/SilkCanvas'))

const STORY_BEATS = [
  {
    num: '01',
    title: 'Evidence fragments',
    state: 'unverified',
    surface: 'var(--bb-bg)',
    copy: 'Resume claims and self-reports remain unverified until tested against practical challenges.',
  },
  {
    num: '02',
    title: 'Demonstrated profile',
    state: 'provisional',
    surface: 'var(--bb-surface)',
    copy: 'Adaptive English and Kannada challenges assemble skill evidence without penalizing background or language.',
  },
  {
    num: '03',
    title: 'Signed credential',
    state: 'verified',
    surface: 'var(--bb-surface-attention)',
    copy: 'Sufficient confirmed evidence mints an Ed25519-signed credential verifiable publicly by anyone.',
  },
  {
    num: '04',
    title: 'Fair career link',
    state: 'completed',
    surface: 'var(--bb-surface-muted)',
    copy: 'Employers filter on proven ability and blind-review mode—never college tier, marks, or gender.',
  },
]

function MagneticCTA({ to, children, className }) {
  const { config } = useMotionMode()
  const [offset, setOffset] = useState({ x: 0, y: 0 })
  const enabled = config.magneticButtons === 'full'

  const onMove = (e) => {
    if (!enabled) return
    const rect = e.currentTarget.getBoundingClientRect()
    const dx = (e.clientX - (rect.left + rect.width / 2)) * 0.14
    const dy = (e.clientY - (rect.top + rect.height / 2)) * 0.14
    setOffset({ x: Math.max(-6, Math.min(6, dx)), y: Math.max(-5, Math.min(5, dy)) })
  }

  const onLeave = () => {
    if (enabled) setOffset({ x: 0, y: 0 })
  }

  return (
    <Link
      to={to}
      onMouseMove={onMove}
      onMouseLeave={onLeave}
      style={enabled ? { transform: `translate(${offset.x}px, ${offset.y}px)`, transition: 'transform 140ms ease-out' } : undefined}
      className={className}
    >
      {children}
    </Link>
  )
}

export default function LandingFoundation() {
  const { mode, config } = useMotionMode()

  return (
    <div className="mx-auto max-w-7xl px-4 md:px-8">
      {/* Hero section — immediately usable; optional lazy canvas in Immersive Mode ONLY */}
      <section className="relative overflow-hidden py-12 md:py-20 border-b border-[var(--bb-border)]">
        {config.liquidSilkBg === 'full' && (
          <Suspense fallback={null}>
            <SilkCanvas />
          </Suspense>
        )}
        <FadeIn className="relative z-10">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-6">
            <span className="bb-label-caps">Dossier No. CB26-038 · CodeBharat 2026</span>
            <SplitMark state="verified" showLabel label="Evidence-First Platform" />
          </div>
          <h1 className="font-editorial text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-semibold leading-[0.98] text-[var(--bb-ink)] max-w-4xl">
            Ability beyond credentials.
          </h1>
          <p className="mt-6 max-w-2xl text-base md:text-lg text-[var(--bb-ink-muted)] leading-relaxed">
            An editorial record of practical proof. Beyond Binary replaces resume guesswork with adaptive multilingual assessments, prerequisite-aware roadmaps, and cryptographically signed skill passports.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <MagneticCTA
              to="/learner"
              className="inline-flex items-center gap-2 rounded-[4px] bg-[var(--bb-violet)] px-5 py-2.5 text-sm font-medium text-[var(--bb-violet-ink)] no-underline hover:opacity-95"
            >
              <span>Open learner dossier</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </MagneticCTA>
            <MagneticCTA
              to="/recruiter"
              className="inline-flex items-center gap-2 rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-5 py-2.5 text-sm font-medium text-[var(--bb-ink)] no-underline hover:bg-[var(--bb-surface)]"
            >
              <Briefcase className="h-4 w-4" aria-hidden="true" />
              <span>Recruiter portal</span>
            </MagneticCTA>
            <Link
              to="/passport"
              className="inline-flex items-center gap-2 rounded-[4px] border border-[var(--bb-border)] px-4 py-2.5 text-sm font-medium text-[var(--bb-ink-muted)] no-underline hover:bg-[var(--bb-surface)]"
            >
              <span>Verify a credential</span>
            </Link>
            <span className="font-data text-xs text-[var(--bb-ink-subtle)] ml-1">
              Motion: {mode}
            </span>
          </div>
        </FadeIn>
      </section>

      {/* Numbered ruled ledger beats */}
      <section aria-label="How evidence becomes proof" className="divide-y divide-[var(--bb-border)] border-b border-[var(--bb-border)]">
        {STORY_BEATS.map((beat) => (
          <div
            key={beat.num}
            style={{ backgroundColor: beat.surface }}
            className="grid grid-cols-1 md:grid-cols-12 gap-4 px-4 py-8 md:px-6 items-start"
          >
            <div className="md:col-span-2 font-data text-sm text-[var(--bb-ink-subtle)]">
              {beat.num} / 04
            </div>
            <div className="md:col-span-4">
              <h2 className="font-editorial text-2xl md:text-3xl font-semibold text-[var(--bb-ink)]">
                {beat.title}
              </h2>
              <div className="mt-2">
                <SplitMark state={beat.state} showLabel />
              </div>
            </div>
            <p className="md:col-span-6 text-sm md:text-base text-[var(--bb-ink-muted)] leading-relaxed">
              {beat.copy}
            </p>
          </div>
        ))}
      </section>

      {/* Specimen meter row */}
      <section className="py-10 grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
        <div>
          <div className="bb-label-caps mb-2">Specimen · Segmented Proficiency Scale (0–4)</div>
          <h3 className="font-editorial text-2xl font-semibold">Missing evidence stays visible.</h3>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)]">
            Empty dashed slots represent untested or insufficient evidence—never disguised as mastery.
          </p>
        </div>
        <div className="space-y-3 border-l-0 md:border-l border-[var(--bb-border)] md:pl-8">
          <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2">
            <span className="font-data text-xs">Confirmed example</span>
            <SegmentedMeter value={3} max={4} state="confirmed" label="Confirmed proficiency specimen" />
          </div>
          <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2">
            <span className="font-data text-xs">Provisional fallback</span>
            <SegmentedMeter value={2} max={4} state="provisional" label="Provisional proficiency specimen" />
          </div>
          <div className="flex items-center justify-between pb-1">
            <span className="font-data text-xs">Untested requirement</span>
            <SegmentedMeter value={0} max={4} state="missing" label="Missing evidence specimen" />
          </div>
        </div>
      </section>
    </div>
  )
}
