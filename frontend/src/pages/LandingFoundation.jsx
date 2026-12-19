import { lazy, Suspense, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion, useScroll, useTransform } from 'motion/react'
import { ArrowRight, Briefcase, CheckCircle2, ShieldCheck, Layers, UserPlus, LogIn } from 'lucide-react'
import { SplitMark } from '../components/SplitMark'
import { SegmentedMeter } from '../components/MotionPrimitives'
import { FloatingScene } from '../components/FloatingScene'
import { useMotionMode } from '../context/MotionContext'

const SilkCanvas = lazy(() => import('../components/SilkCanvas'))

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

function MagneticCTA({ to, children, className }) {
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

  return (
    <Link
      to={to}
      onMouseMove={onMove}
      onMouseLeave={() => enabled && setOffset({ x: 0, y: 0 })}
      style={enabled ? { transform: `translate(${offset.x}px, ${offset.y}px)`, transition: 'transform 160ms cubic-bezier(0.22, 1, 0.36, 1)' } : undefined}
      className={`bb-button-ripple ${className}`}
    >
      {children}
    </Link>
  )
}

export default function LandingFoundation() {
  const { mode, config } = useMotionMode()
  const [activeStage, setActiveStage] = useState('credential')
  const heroRef = useRef(null)
  const { scrollYProgress } = useScroll({ target: heroRef, offset: ['start start', 'end start'] })
  const titleY = useTransform(scrollYProgress, [0, 1], [0, mode === 'immersive' ? 28 : 0])
  const titleOpacity = useTransform(scrollYProgress, [0, 0.9], [1, mode === 'immersive' ? 0.65 : 1])

  const currentStage = SHOWCASE_STAGES.find((s) => s.id === activeStage) || SHOWCASE_STAGES[2]

  return (
    <div className="mx-auto max-w-7xl px-4 md:px-8">
      {/* Cinematic Asymmetric Hero */}
      <section
        ref={heroRef}
        className="relative overflow-hidden py-12 md:py-20 border-b border-[var(--bb-border)]"
      >
        {/* Background Scene: Silk waves + floating opaque 3D objects */}
        {config.liquidSilkBg === 'full' && (
          <Suspense fallback={null}>
            <SilkCanvas />
          </Suspense>
        )}
        <FloatingScene />

        <motion.div
          style={{ y: titleY, opacity: titleOpacity }}
          className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center"
        >
          {/* Left column: Headline, value prop, CTAs, Auth controls */}
          <div className="lg:col-span-7 bb-hero-copy space-y-6">
            <div className="flex flex-wrap items-center gap-3">
              <span className="bb-lime-chip rounded-[4px] px-2.5 py-1 text-[11px] uppercase tracking-wider">
                CodeBharat 2026
              </span>
              <span className="bb-label-caps">Evidence-First Skill Platform</span>
            </div>

            <h1 className="font-editorial text-5xl sm:text-6xl md:text-7xl font-semibold leading-[0.98] text-[var(--bb-ink)]">
              Ability beyond{' '}
              <span className="relative inline-block">
                <span className="relative z-10">credentials.</span>
                <span
                  aria-hidden="true"
                  className="absolute inset-x-0 bottom-1 h-2.5 md:h-3 -z-0 bg-[var(--bb-lime)] opacity-85"
                />
              </span>
            </h1>

            <p className="max-w-xl text-base md:text-lg text-[var(--bb-ink-muted)] leading-relaxed">
              Replace resume guesswork with adaptive multilingual assessments, prerequisite-aware roadmaps, and Ed25519-signed skill passports recruiters can verify in one scan.
            </p>

            {/* Primary entry actions */}
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <MagneticCTA
                to="/learner"
                className="inline-flex items-center gap-2 rounded-[6px] bg-[var(--bb-cobalt)] px-5 py-3 text-sm font-medium text-[var(--bb-cobalt-ink)] no-underline hover:bg-[var(--bb-cobalt-hover)]"
              >
                <span>Open learner dossier</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </MagneticCTA>
              <MagneticCTA
                to="/recruiter"
                className="inline-flex items-center gap-2 rounded-[6px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] px-5 py-3 text-sm font-medium text-[var(--bb-ink)] no-underline hover:border-[var(--bb-cobalt)]"
              >
                <Briefcase className="h-4 w-4" aria-hidden="true" />
                <span>Recruiter portal</span>
              </MagneticCTA>
            </div>

            {/* Visible Auth & Verification row */}
            <div className="flex flex-wrap items-center gap-4 pt-2 border-t border-[var(--bb-border)] max-w-xl">
              <Link
                to="/auth"
                className="inline-flex items-center gap-1.5 font-data text-xs font-medium text-[var(--bb-cobalt-text)] hover:underline no-underline"
              >
                <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Sign In</span>
              </Link>
              <Link
                to="/auth?tab=register"
                className="inline-flex items-center gap-1.5 font-data text-xs font-medium text-[var(--bb-ink)] hover:text-[var(--bb-cobalt-text)] no-underline"
              >
                <UserPlus className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Create Account</span>
              </Link>
              <Link
                to="/passport"
                className="inline-flex items-center gap-1.5 font-data text-xs text-[var(--bb-ink-muted)] hover:text-[var(--bb-ink)] no-underline"
              >
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Verify credential</span>
              </Link>
              <span className="ml-auto font-data text-[11px] text-[var(--bb-ink-subtle)]">
                Mode: {mode}
              </span>
            </div>
          </div>

          {/* Right column: Interactive Evidence-to-Credential Preview */}
          <div className="lg:col-span-5 bb-reveal-card bb-stagger-2">
            <div className="rounded-[8px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-5 shadow-[var(--bb-shadow-depth)]">
              <div className="flex items-center justify-between border-b border-[var(--bb-border)] pb-3">
                <div className="flex items-center gap-2">
                  <Layers className="h-4 w-4 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
                  <span className="font-data text-[11px] uppercase tracking-wider text-[var(--bb-ink-muted)]">
                    Live Specimen Flow
                  </span>
                </div>
                <SplitMark state="verified" size={18} />
              </div>

              {/* Interactive stage selector */}
              <div className="mt-4 grid grid-cols-3 gap-1.5" role="tablist" aria-label="Evidence to credential flow">
                {SHOWCASE_STAGES.map((st) => {
                  const selected = st.id === activeStage
                  return (
                    <button
                      key={st.id}
                      type="button"
                      role="tab"
                      aria-selected={selected}
                      onClick={() => setActiveStage(st.id)}
                      className={`rounded-[4px] border px-2 py-2 text-left font-data text-[11px] transition-colors cursor-pointer ${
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

              {/* Active stage opaque credential readout */}
              <div
                key={currentStage.id}
                className="bb-reveal-card mt-4 rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 space-y-3"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
                      SPECIMEN · DEMONSTRATION ONLY
                    </div>
                    <h2 className="font-editorial text-xl font-semibold mt-0.5 text-[var(--bb-ink)]">
                      {currentStage.title}
                    </h2>
                  </div>
                  <span className="bb-success-icon inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[var(--bb-lime)] text-[var(--bb-lime-on)]">
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                  </span>
                </div>

                <p className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">
                  {currentStage.detail}
                </p>

                <div className="flex items-center justify-between pt-2 border-t border-[var(--bb-border)]">
                  <SplitMark state={currentStage.status} showLabel size={16} />
                  <SegmentedMeter
                    value={currentStage.meter}
                    max={4}
                    state={currentStage.status === 'provisional' ? 'provisional' : 'confirmed'}
                    label={`${currentStage.title} proficiency preview`}
                  />
                </div>
              </div>

              {/* Quick metrics strip */}
              <div className="mt-4 grid grid-cols-3 gap-2 pt-3 border-t border-[var(--bb-border)] font-data">
                <div>
                  <div className="text-base font-semibold text-[var(--bb-ink)]">32</div>
                  <div className="text-[10px] uppercase text-[var(--bb-ink-subtle)]">Skills</div>
                </div>
                <div>
                  <div className="text-base font-semibold text-[var(--bb-cobalt-text)]">Ed25519</div>
                  <div className="text-[10px] uppercase text-[var(--bb-ink-subtle)]">Signed Proof</div>
                </div>
                <div>
                  <div className="text-base font-semibold text-[var(--bb-emerald-ink)]">EN / KN</div>
                  <div className="text-[10px] uppercase text-[var(--bb-ink-subtle)]">Bilingual</div>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </section>

      {/* Scroll-triggered 5-step interactive workflow grid */}
      <section aria-label="How evidence becomes proof" className="py-12 border-b border-[var(--bb-border)]">
        <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
          <div>
            <div className="bb-label-caps">Pipeline Architecture</div>
            <h2 className="font-editorial text-3xl md:text-4xl font-semibold mt-1 text-[var(--bb-ink)]">
              From practical effort to verified proof.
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
      <section className="py-12 grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
        <div>
          <div className="bb-label-caps mb-2">Specimen · Segmented Proficiency Scale (0–4)</div>
          <h3 className="font-editorial text-2xl md:text-3xl font-semibold text-[var(--bb-ink)]">
            Missing evidence stays visible.
          </h3>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)]">
            Empty dashed slots represent untested or insufficient evidence—never disguised as mastery.
          </p>
        </div>
        <div className="space-y-3 rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-5">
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
    </div>
  )
}
