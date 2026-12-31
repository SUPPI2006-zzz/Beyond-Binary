import { lazy, Suspense, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion, useScroll, useTransform } from 'motion/react'
import { ArrowRight, CheckCircle2, ChevronDown, Compass, Globe2, Layers, ShieldCheck } from 'lucide-react'
import { SplitMark } from '../components/SplitMark'
import { SegmentedMeter } from '../components/MotionPrimitives'
import { StorytellingShowcase } from '../components/StorytellingShowcase'
import { ClipWipeManifesto, StaggeredWordReveal, TickerSentenceFlow } from '../components/arctic/ArcticTextMotions'
import { ScrollChapterBand } from '../components/arctic/ArcticScrollStages'
import { ArcticCardSwap } from '../components/arctic/ArcticArtifacts'
import { useMotionMode } from '../context/MotionContext'
import { useLowBandwidth } from '../context/LowBandwidthContext'
import { useAuth } from '../context/AuthContext'

const FloatingScene = lazy(() =>
  import('../components/FloatingScene').then((m) => ({ default: m.FloatingScene }))
)
const SkillUniverse = lazy(() =>
  import('../components/SkillUniverse').then((m) => ({ default: m.SkillUniverse }))
)

const STORY_BEATS = [
  {
    num: '01',
    title: 'Demonstrate ability',
    state: 'provisional',
    copy: 'Complete practical adaptive challenges in English or Kannada—code understanding, debugging, and real case reasoning.',
  },
  {
    num: '02',
    title: 'Discover skill gaps',
    state: 'unverified',
    copy: 'Compare confirmed proficiency directly against target role requirements with visible gaps—never hidden behind vague badges.',
  },
  {
    num: '03',
    title: 'Generate learning roadmap',
    state: 'provisional',
    copy: 'Topological sorting respects prerequisites while greedy weekly scheduling fits your real time budget and free resources.',
  },
  {
    num: '04',
    title: 'Earn verified proof',
    state: 'verified',
    copy: 'Sufficient confirmed evidence mints an Ed25519-signed credential with QR verification that rejects any tampering.',
  },
  {
    num: '05',
    title: 'Connect with recruiters',
    state: 'completed',
    copy: 'Employers filter on proven ability and blind-review mode—never college tier, academic marks, or gender.',
  },
]

const SHOWCASE_STAGES = [
  {
    id: 'evidence',
    label: '01 Evidence',
    title: 'Python Debugging Challenge',
    status: 'confirmed',
    detail: 'Practical evaluation · Rubric verified · Level 2 confirmed',
    meter: 2,
  },
  {
    id: 'gap',
    label: '02 Skill Graph',
    title: 'Backend Engineer · J01',
    status: 'provisional',
    detail: 'SQL prerequisite satisfied · APIs awaiting 1 follow-up',
    meter: 3,
  },
  {
    id: 'credential',
    label: '03 Passport',
    title: 'Ed25519 Skill Credential',
    status: 'verified',
    detail: 'Signed payload · Public QR link · Tamper detection active',
    meter: 4,
  },
]

function MagneticCTA({ to, href, onClick, children, className }) {
  const { config } = useMotionMode()
  const [offset, setOffset] = useState({ x: 0, y: 0 })
  const enabled = config.magneticButtons === 'full'

  const onMove = (e) => {
    if (!enabled) return
    const rect = e.currentTarget.getBoundingClientRect()
    const dx = (e.clientX - (rect.left + rect.width / 2)) * 0.16
    const dy = (e.clientY - (rect.top + rect.height / 2)) * 0.16
    setOffset({ x: Math.max(-7, Math.min(7, dx)), y: Math.max(-5, Math.min(5, dy)) })
  }

  const sharedProps = {
    onMouseMove: onMove,
    onMouseLeave: () => enabled && setOffset({ x: 0, y: 0 }),
    style: enabled
      ? { transform: `translate(${offset.x}px, ${offset.y}px)`, transition: 'transform 160ms cubic-bezier(0.22, 1, 0.36, 1)' }
      : undefined,
    className: `bb-button-ripple ${className}`,
  }

  if (href) {
    return (
      <a href={href} onClick={onClick} {...sharedProps}>
        {children}
      </a>
    )
  }

  return (
    <Link to={to} {...sharedProps}>
      {children}
    </Link>
  )
}

export default function LandingFoundation() {
  const { mode, config } = useMotionMode()
  const { lowBandwidth } = useLowBandwidth()
  const { isAuthenticated } = useAuth()
  const [activeStage, setActiveStage] = useState('credential')
  const heroRef = useRef(null)
  const { scrollYProgress } = useScroll({ target: heroRef, offset: ['start start', 'end start'] })
  const contentY = useTransform(scrollYProgress, [0, 1], [0, mode === 'immersive' ? 36 : 0])
  const contentOpacity = useTransform(scrollYProgress, [0, 0.9], [1, mode === 'immersive' ? 0.55 : 1])

  const currentStage = SHOWCASE_STAGES.find((s) => s.id === activeStage) || SHOWCASE_STAGES[2]

  return (
    <div className="w-full overflow-x-clip">
      {/* FULL-VIEWPORT EDGE-TO-EDGE CINEMATIC HERO (no enclosing box/border) */}
      <section
        ref={heroRef}
        className="relative flex min-h-[calc(100vh-4rem)] w-full flex-col items-center justify-center overflow-hidden px-4 py-16 text-center"
      >
        {/* Asymmetric Floating 3D Geometric Objects (silk ribbons run persistently via GlobalAnimatedBackground) */}
        {!lowBandwidth && mode !== 'lite' && (
          <Suspense fallback={null}>
            <FloatingScene />
          </Suspense>
        )}

        {/* Centrally Aligned Hero Typography & CTAs */}
        <motion.div
          style={{ y: contentY, opacity: contentOpacity }}
          className="relative z-10 mx-auto flex max-w-5xl flex-col items-center bb-hero-copy"
        >
          <p className="font-data text-[11px] sm:text-xs font-medium uppercase tracking-[0.18em] text-[var(--bb-ink-muted)] mb-6">
            CODEBHARAT 2026 <span className="mx-2 text-[var(--bb-lime-ink)]">·</span> Evidence-first skill platform
          </p>

          <h1
            className="font-editorial font-bold leading-[0.98] tracking-[-0.04em] text-[var(--bb-ink)]"
            style={{ fontSize: 'clamp(3rem, 8.2vw, 7.25rem)' }}
          >
            <span className="block">Ability Beyond</span>
            <span className="block mt-1">Credentials.</span>
          </h1>

          <p className="mt-7 max-w-2xl text-base sm:text-lg md:text-xl text-[var(--bb-ink-muted)] leading-relaxed">
            Discover your real abilities, verify your skills, and find your shortest path to a career.
          </p>

          {/* Primary & Secondary Actions */}
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <MagneticCTA
              to="/onboarding"
              className="bb-btn-cobalt inline-flex items-center gap-2.5 px-7 py-3.5 text-sm sm:text-base font-semibold no-underline"
            >
              <span>Start Your Journey</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </MagneticCTA>
            <MagneticCTA
              href="#skill-universe"
              className="bb-btn-titanium inline-flex items-center gap-2.5 px-7 py-3.5 text-sm sm:text-base font-semibold no-underline"
            >
              <Compass className="h-4 w-4 text-[var(--bb-plasma-cyan)]" aria-hidden="true" />
              <span>Explore Skill Universe</span>
            </MagneticCTA>
          </div>

          {/* Compact Value Indicators */}
          <div className="mt-10 flex flex-wrap items-center justify-center gap-x-6 gap-y-2.5 font-data text-xs text-[var(--bb-ink-muted)]">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-3.5 w-3.5 text-[var(--bb-emerald-ink)]" aria-hidden="true" />
              <span>Adaptive Assessments</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-3.5 w-3.5 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
              <span>Verified Skill Passport</span>
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Globe2 className="h-3.5 w-3.5 text-[var(--bb-plasma-cyan)]" aria-hidden="true" />
              <span>English &amp; Kannada</span>
            </span>
          </div>
        </motion.div>

        {/* Scroll-down indicator */}
        <a
          href="#skill-universe"
          aria-label="Scroll to Skill Universe"
          className={`absolute bottom-7 left-1/2 -translate-x-1/2 z-10 inline-flex flex-col items-center gap-1 font-data text-[10px] uppercase tracking-widest text-[var(--bb-ink-subtle)] hover:text-[var(--bb-ink)] no-underline ${
            mode === 'lite' ? '' : 'bb-scroll-cue'
          }`}
        >
          <span>Scroll</span>
          <ChevronDown className="h-4 w-4" aria-hidden="true" />
        </a>
      </section>

      {/* Content Sections — seamless transition below the full-screen hero */}
      <div className="mx-auto max-w-7xl px-4 md:px-8">
        {/* Interactive Skill Universe Ecosystem (lazy-loaded; preserved untouched) */}
        <section id="skill-universe" className="py-16 md:py-20 scroll-mt-20">
          <Suspense
            fallback={
              <div className="rounded-[16px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-8 text-center font-data text-xs text-[var(--bb-ink-muted)]">
                Loading 3D Skill Universe…
              </div>
            }
          >
            <SkillUniverse />
          </Suspense>
        </section>

        {/* Interactive 7-Scene GSAP Storytelling Showcase */}
        <section id="how-it-works" className="py-14 border-t border-[var(--bb-border)] scroll-mt-20">
          <StorytellingShowcase />
        </section>

        {/* Relocated Interactive Live Specimen Flow */}
        <section aria-label="Interactive evidence to credential preview" className="py-14 border-t border-[var(--bb-border)]">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-5 space-y-4">
              <div className="bb-label-caps">Interactive Demonstration</div>
              <h2 className="font-editorial text-3xl md:text-4xl font-bold text-[var(--bb-ink)]">
                From practical effort to cryptographic proof.
              </h2>
              <p className="text-sm md:text-base text-[var(--bb-ink-muted)] leading-relaxed">
                Select any stage to inspect how Beyond Binary keeps resume claims, provisional signals, and Ed25519-signed credentials strictly separated.
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <Link to="/passport" className="bb-btn-titanium inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold no-underline">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Open Credential Verifier</span>
                </Link>
                {isAuthenticated ? (
                  <Link to="/learner" className="inline-flex items-center gap-1.5 px-3 py-2 font-data text-xs text-[var(--bb-emerald-ink)] hover:underline no-underline">
                    <span>Open Learner Dashboard</span>
                  </Link>
                ) : (
                  <Link to="/auth" className="inline-flex items-center gap-1.5 px-3 py-2 font-data text-xs text-[var(--bb-cobalt-text)] hover:underline no-underline">
                    <span>Sign In / Create Account</span>
                  </Link>
                )}
              </div>
            </div>

            <div className="lg:col-span-7">
              <div className="rounded-[16px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-5 md:p-6 shadow-[var(--bb-shadow-depth)]">
                <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-3">
                  <div className="flex items-center gap-2">
                    <Layers className="h-4 w-4 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
                    <span className="font-data text-[11px] uppercase tracking-wider text-[var(--bb-ink-muted)]">
                      Live Specimen Flow
                    </span>
                  </div>
                  <SplitMark state="verified" size={18} />
                </div>

                <div className="mt-4 grid grid-cols-3 gap-2" role="tablist" aria-label="Evidence to credential flow">
                  {SHOWCASE_STAGES.map((st) => {
                    const selected = st.id === activeStage
                    return (
                      <button
                        key={st.id}
                        type="button"
                        role="tab"
                        aria-selected={selected}
                        onClick={() => setActiveStage(st.id)}
                        className={`rounded-[10px] border px-3 py-2.5 text-left font-data text-xs transition-colors cursor-pointer ${
                          selected
                            ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                            : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)] hover:border-[var(--bb-cobalt)]'
                        }`}
                      >
                        {st.label}
                      </button>
                    )
                  })}
                </div>

                <div
                  key={currentStage.id}
                  className="bb-reveal-card mt-4 rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-5 space-y-3"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
                        SPECIMEN · DEMONSTRATION ONLY
                      </div>
                      <h3 className="font-editorial text-2xl font-semibold mt-0.5 text-[var(--bb-ink)]">
                        {currentStage.title}
                      </h3>
                    </div>
                    <span className="bb-success-icon inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[var(--bb-lime)] text-[var(--bb-lime-on)]">
                      <CheckCircle2 className="h-4.5 w-4.5" aria-hidden="true" />
                    </span>
                  </div>

                  <p className="text-sm text-[var(--bb-ink-muted)] leading-relaxed">
                    {currentStage.detail}
                  </p>

                  <div className="flex items-center justify-between pt-3 border-t border-[var(--bb-border)]">
                    <SplitMark state={currentStage.status} showLabel size={16} />
                    <SegmentedMeter
                      value={currentStage.meter}
                      max={4}
                      state={currentStage.status === 'provisional' ? 'provisional' : 'confirmed'}
                      label={`${currentStage.title} proficiency preview`}
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Scroll-triggered 5-step interactive workflow grid */}
        <section aria-label="How evidence becomes proof" className="py-14 border-t border-[var(--bb-border)]">
          <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
            <div>
              <div className="bb-label-caps">Pipeline Architecture</div>
              <h2 className="font-editorial text-3xl md:text-4xl font-bold mt-1 text-[var(--bb-ink)]">
                Built on real algorithms &amp; evidence.
              </h2>
            </div>
            <span className="font-data text-xs text-[var(--bb-ink-subtle)]">
              05 stages · Deterministic scoring
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            {STORY_BEATS.map((beat, idx) => (
              <motion.div
                key={beat.num}
                initial={mode === 'lite' ? false : { opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.2 }}
                transition={{ duration: config.durationBase, delay: mode === 'lite' ? 0 : idx * 0.06 }}
                className="bb-interactive-card p-5 flex flex-col justify-between gap-4"
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="font-data text-xs font-semibold text-[var(--bb-cobalt-text)]">
                      {beat.num}
                    </span>
                    <SplitMark state={beat.state} size={16} />
                  </div>
                  <h3 className="font-editorial text-xl font-semibold text-[var(--bb-ink)]">
                    {beat.title}
                  </h3>
                  <p className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">
                    {beat.copy}
                  </p>
                </div>
                <div className="pt-2 border-t border-[var(--bb-border)]">
                  <SplitMark state={beat.state} showLabel size={14} />
                </div>
              </motion.div>
            ))}
          </div>
        </section>

        {/* Specimen meter row */}
        <section className="py-14 border-t border-[var(--bb-border)] grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
          <div>
            <div className="bb-label-caps mb-2">Specimen · Segmented Proficiency Scale (0–4)</div>
            <h3 className="font-editorial text-2xl md:text-3xl font-bold text-[var(--bb-ink)]">
              Missing evidence stays visible.
            </h3>
            <p className="mt-2 text-sm text-[var(--bb-ink-muted)]">
              Empty dashed slots represent untested or insufficient evidence—never disguised as mastery.
            </p>
          </div>
          <div className="space-y-3 rounded-[14px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-5">
            <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2.5">
              <span className="font-data text-xs">Confirmed example</span>
              <SegmentedMeter value={3} max={4} state="confirmed" label="Confirmed proficiency specimen" />
            </div>
            <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-2.5">
              <span className="font-data text-xs">Provisional fallback</span>
              <SegmentedMeter value={2} max={4} state="provisional" label="Provisional proficiency specimen" />
            </div>
            <div className="flex items-center justify-between pb-1">
              <span className="font-data text-xs">Untested requirement</span>
              <SegmentedMeter value={0} max={4} state="missing" label="Missing evidence specimen" />
            </div>
          </div>
        </section>

        {/* Phase 7 Arctic Intelligence Editorial Stages (below preserved Solar System) */}
        <section className="py-10 border-t border-[var(--bb-border)] space-y-10">
          <ClipWipeManifesto text="Every verified skill is earned through practical evidence—never self-reported claims or engagement points." />

          <TickerSentenceFlow />

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-5 space-y-3">
              <div className="bb-label-caps">Arctic Proof Pillars</div>
              <h3 className="font-editorial text-2xl md:text-3xl font-bold text-[var(--bb-ink)]">
                <StaggeredWordReveal text="Three-layer proof from practice to employment." />
              </h3>
              <p className="text-sm text-[var(--bb-ink-muted)]">
                Hover to pause or click any card to cycle through Beyond Binary&apos;s evidence-first workflow.
              </p>
            </div>
            <div className="lg:col-span-7">
              <ArcticCardSwap
                cards={[
                  { id: 'c1', badge: 'PILLAR 01', title: 'Claim-to-Evidence Hardening', body: 'GitHub manifests, portfolio artifacts, and project defence isolate self-reported claims from verified proof.', footer: 'Proof Graph · DFS & Topological Sort' },
                  { id: 'c2', badge: 'PILLAR 02', title: 'Rasch IRT & Role Simulations', body: 'Adaptive assessments, Parsons ordering, and static coding analysis adapt to skill gaps without exposing answer keys.', footer: 'Explainable Rubric + Confidence Band' },
                  { id: 'c3', badge: 'PILLAR 03', title: 'Blind Recruitment & Passports', body: 'HMAC-SHA256 blind aliases and Ed25519-signed Skill Passports keep hiring fair and independently verifiable.', footer: 'Zero XP Bias · Human Review Preserved' },
                ]}
              />
            </div>
          </div>

          <ScrollChapterBand
            chapters={[
              { id: 'ch1', title: 'Assess & Calibrate', body: 'Adaptive challenges and bilingual interviews measure real problem-solving depth.' },
              { id: 'ch2', title: 'Mint & Monitor Freshness', body: 'Ed25519 credentials and Proof Freshness Engine track evidence validity over time.' },
              { id: 'ch3', title: 'Match & Place Fairly', body: 'Blind ranking and consent-gated placement dashboards connect proven talent to roles.' },
            ]}
          />
        </section>
      </div>
    </div>
  )
}
