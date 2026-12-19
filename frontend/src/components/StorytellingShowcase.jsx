import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import gsap from 'gsap'
import { useGSAP } from '@gsap/react'
import {
  Play, Pause, RotateCcw, ChevronLeft, ChevronRight,
  FileText, Cpu, Target, GitBranch, ShieldCheck, Briefcase, ArrowRight,
} from 'lucide-react'
import { useMotionMode } from '../context/MotionContext'

gsap.registerPlugin(useGSAP)

const SCENES = [
  {
    id: 0,
    num: '01',
    title: 'Resume Arrival',
    tag: 'Parsing & Hygiene',
    icon: FileText,
    summary: 'A resume arrives as PDF, DOCX, TXT, or plain text. Beyond Binary scans structure and isolates technical mentions without judging college tier or marks.',
    visual: 'resume',
  },
  {
    id: 1,
    num: '02',
    title: 'Skill Extraction',
    tag: 'Unverified Claims',
    icon: Cpu,
    summary: 'Matched taxonomy skills separate from the document into unverified claim nodes. Mentioning Python never grants a verified skill level automatically.',
    visual: 'extract',
  },
  {
    id: 2,
    num: '03',
    title: 'Adaptive Assessment',
    tag: 'English & Kannada',
    icon: Target,
    summary: 'Practical challenges adapt difficulty in real time—code reading, debugging, and scenario reasoning evaluated against structured rubrics.',
    visual: 'assess',
  },
  {
    id: 3,
    num: '04',
    title: 'Skill Gap Analysis',
    tag: 'Prerequisite Graph',
    icon: GitBranch,
    summary: 'Demonstrated proficiency maps directly against target role requirements. Acid Lime shows confirmed mastery; Amber flags real remaining gaps.',
    visual: 'gap',
  },
  {
    id: 4,
    num: '05',
    title: 'Personalized Roadmap',
    tag: 'Topological + Greedy',
    icon: GitBranch,
    summary: 'Missing skills sort into prerequisite order and pack into realistic weekly modules matched to your time budget and free learning resources.',
    visual: 'roadmap',
  },
  {
    id: 5,
    num: '06',
    title: 'Digital Skill Passport',
    tag: 'Ed25519 Signed',
    icon: ShieldCheck,
    summary: 'Confirmed evidence converges into a SHA-256 digest and Ed25519 digital signature with a public QR verification link that detects any tampering.',
    visual: 'passport',
  },
  {
    id: 6,
    num: '07',
    title: 'Recruiter Discovery',
    tag: 'Blind-Review Ready',
    icon: Briefcase,
    summary: 'Employers filter on proven ability and active credentials rather than resumes or academic scores—keeping hiring fair and evidence-first.',
    visual: 'recruiter',
  },
]

function SceneVisual({ visual }) {
  if (visual === 'resume') {
    return (
      <div className="relative mx-auto max-w-sm rounded-[14px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-5 shadow-[var(--bb-shadow-depth)] overflow-hidden">
        <div className="bb-scan-line pointer-events-none absolute inset-x-0 top-0 h-1 bg-[var(--bb-plasma-cyan)] shadow-[0_0_14px_#38D9FF]" />
        <div className="bb-stagger-item font-data text-[10px] uppercase tracking-wider text-[var(--bb-ink-subtle)]">
          Fictional Sample Resume · PDF
        </div>
        <div className="bb-stagger-item mt-2 h-3 w-2/3 rounded bg-[var(--bb-border-strong)]" />
        <div className="bb-stagger-item mt-2 h-2.5 w-full rounded bg-[var(--bb-border)]" />
        <div className="bb-stagger-item mt-1.5 h-2.5 w-5/6 rounded bg-[var(--bb-border)]" />
        <div className="mt-4 flex flex-wrap gap-2">
          {['Python', 'SQL', 'APIs', 'Git'].map((sk) => (
            <span
              key={sk}
              className="bb-stagger-item rounded-[6px] border border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)]/15 px-2.5 py-1 font-data text-xs font-medium text-[var(--bb-ink)]"
            >
              {sk}
            </span>
          ))}
        </div>
      </div>
    )
  }

  if (visual === 'extract') {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          {['Python', 'SQL', 'REST APIs', 'Debugging'].map((sk) => (
            <div
              key={sk}
              className="bb-stagger-item rounded-[10px] border border-[var(--bb-amber)] bg-[var(--bb-surface-elevated)] p-3 text-center"
            >
              <div className="font-data text-xs font-semibold text-[var(--bb-ink)]">{sk}</div>
              <div className="mt-1 font-data text-[10px] text-[var(--bb-amber-ink)]">resume_claimed</div>
            </div>
          ))}
        </div>
        <div className="rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-bg)] px-4 py-2.5 font-data text-[11px] text-[var(--bb-ink-muted)] text-center">
          Strictly unverified until demonstrated in a practical assessment →
        </div>
      </div>
    )
  }

  if (visual === 'assess') {
    return (
      <div className="space-y-3">
        <div className="bb-stagger-item flex items-center justify-between rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-bg)] px-4 py-2 font-data text-xs">
          <span>Challenge: Debug SQL Join</span>
          <span className="rounded bg-[var(--bb-cobalt)] px-2 py-0.5 text-[10px] text-white">Level 2 → 3</span>
        </div>
        <div className="grid grid-cols-3 gap-2">
          {['Correctness', 'Reasoning', 'Edge Cases'].map((r) => (
            <div key={r} className="bb-stagger-item rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3">
              <div className="font-data text-[10px] uppercase text-[var(--bb-ink-subtle)]">Rubric</div>
              <div className="text-xs font-semibold mt-1 text-[var(--bb-ink)]">{r}</div>
              <div className="mt-2 h-1.5 w-full rounded bg-[var(--bb-border)] overflow-hidden">
                <div className="h-full w-4/5 bg-[var(--bb-lime)]" />
              </div>
            </div>
          ))}
        </div>
      </div>
    )
  }

  if (visual === 'gap') {
    return (
      <div className="space-y-3">
        <svg viewBox="0 0 420 96" className="w-full h-24" aria-hidden="true">
          <path className="bb-draw-path" d="M 40 48 C 120 48, 120 18, 210 18" fill="none" stroke="#CCFF00" strokeWidth="2.2" />
          <path className="bb-draw-path" d="M 40 48 C 120 48, 120 48, 210 48" fill="none" stroke="#38D9FF" strokeWidth="2.2" />
          <path className="bb-draw-path" d="M 40 48 C 120 48, 120 78, 210 78" fill="none" stroke="#FFB547" strokeWidth="2.2" />
          <circle cx="40" cy="48" r="14" fill="#101522" stroke="#0047FF" strokeWidth="2" />
          <text x="40" y="52" textAnchor="middle" fill="#E8EDF5" fontSize="9" fontFamily="monospace">J01</text>
          <rect x="210" y="6" width="170" height="24" rx="6" fill="#171E2E" stroke="#CCFF00" strokeWidth="1.2" />
          <text x="224" y="22" fill="#CCFF00" fontSize="10" fontFamily="monospace">Python · Confirmed</text>
          <rect x="210" y="36" width="170" height="24" rx="6" fill="#171E2E" stroke="#38D9FF" strokeWidth="1.2" />
          <text x="224" y="52" fill="#38D9FF" fontSize="10" fontFamily="monospace">SQL · In Progress</text>
          <rect x="210" y="66" width="170" height="24" rx="6" fill="#171E2E" stroke="#FFB547" strokeWidth="1.2" />
          <text x="224" y="82" fill="#FFB547" fontSize="10" fontFamily="monospace">APIs · Gap: +2 levels</text>
        </svg>
      </div>
    )
  }

  if (visual === 'roadmap') {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {[
          { wk: 'Week 01', skill: 'SQL Joins & Indexing', hrs: '4h · Free docs' },
          { wk: 'Week 02', skill: 'REST API Design', hrs: '5h · Mini-project' },
          { wk: 'Week 03', skill: 'Reassessment Gate', hrs: 'Check evidence' },
        ].map((item) => (
          <div key={item.wk} className="bb-stagger-item rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3.5">
            <div className="font-data text-[10px] font-semibold text-[var(--bb-cobalt-text)]">{item.wk}</div>
            <div className="text-sm font-semibold mt-1 text-[var(--bb-ink)]">{item.skill}</div>
            <div className="font-data text-[10px] text-[var(--bb-ink-subtle)] mt-1">{item.hrs}</div>
          </div>
        ))}
      </div>
    )
  }

  if (visual === 'passport') {
    return (
      <div className="mx-auto max-w-md rounded-[14px] border-2 border-[var(--bb-lime)] bg-[#101522] p-5 text-[#E8EDF5] space-y-3 shadow-[0_0_28px_rgba(204,255,0,0.16)]">
        <div className="flex items-center justify-between border-b border-[#242E42] pb-2">
          <span className="font-data text-[10px] uppercase tracking-wider text-[#CCFF00]">Demo Skill Passport</span>
          <span className="font-data text-[10px] text-[#38D9FF]">Ed25519</span>
        </div>
        <div className="bb-stagger-item font-editorial text-xl font-bold">Python · Level 3 / 4</div>
        <div className="bb-stagger-item rounded-[6px] bg-[#0B0B0B] p-2.5 font-data text-[10px] text-[#96A2B8] break-all">
          SHA-256: 9f84b2...e31c (Fictional specimen — not an issued credential)
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-2.5">
      {[
        { id: 'CAND-A', match: '92%', status: 'Verified Credential', accent: 'var(--bb-lime)' },
        { id: 'CAND-B', match: '78%', status: 'Practical Evidence', accent: 'var(--bb-plasma-cyan)' },
      ].map((c) => (
        <div
          key={c.id}
          className="bb-stagger-item flex items-center justify-between rounded-[10px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] px-4 py-3"
        >
          <div>
            <div className="font-data text-xs font-semibold text-[var(--bb-ink)]">{c.id} · Blind Review</div>
            <div className="font-data text-[10px] text-[var(--bb-ink-muted)]">{c.status}</div>
          </div>
          <span className="font-data text-base font-bold" style={{ color: c.accent }}>
            {c.match}
          </span>
        </div>
      ))}
    </div>
  )
}

export function StorytellingShowcase() {
  const { mode } = useMotionMode()
  const containerRef = useRef(null)
  const [activeIdx, setActiveIdx] = useState(0)
  const [playing, setPlaying] = useState(false)

  useEffect(() => {
    if (!playing || mode === 'lite') return
    const id = setInterval(() => {
      setActiveIdx((prev) => (prev + 1) % SCENES.length)
    }, 3400)
    return () => clearInterval(id)
  }, [playing, mode])

  useGSAP(
    () => {
      if (mode === 'lite' || !containerRef.current) return
      const tl = gsap.timeline()

      tl.from('.bb-stagger-item', {
        y: 12,
        opacity: 0,
        duration: 0.42,
        stagger: 0.06,
        ease: 'power2.out',
        clearProps: 'transform,opacity',
      })

      const scan = containerRef.current.querySelector('.bb-scan-line')
      if (scan) {
        gsap.fromTo(
          scan,
          { y: 0 },
          { y: 155, duration: 1.8, ease: 'power1.inOut', repeat: -1, yoyo: true }
        )
      }

      const paths = containerRef.current.querySelectorAll('.bb-draw-path')
      paths.forEach((p) => {
        const len = p.getTotalLength ? p.getTotalLength() : 220
        gsap.fromTo(
          p,
          { strokeDasharray: len, strokeDashoffset: len },
          { strokeDashoffset: 0, duration: 0.9, ease: 'power2.out', stagger: 0.1 }
        )
      })
    },
    { scope: containerRef, dependencies: [activeIdx, mode] }
  )

  const scene = SCENES[activeIdx]
  const Icon = scene.icon

  return (
    <section
      ref={containerRef}
      aria-label="See How Beyond Binary Works"
      className="rounded-[18px] border border-[var(--bb-border)] bg-[var(--bb-surface)] overflow-hidden shadow-[var(--bb-shadow-depth)]"
    >
      {/* Header + Playback Controls */}
      <div className="border-b border-[var(--bb-border)] bg-[var(--bb-bg)] px-5 py-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="bb-label-caps">GSAP Interactive Walkthrough · Fictional Demonstration Data</div>
          <h2 className="font-editorial text-2xl md:text-3xl font-bold mt-0.5 text-[var(--bb-ink)]">
            See How Beyond Binary Works
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setActiveIdx((i) => (i - 1 + SCENES.length) % SCENES.length)}
            aria-label="Previous scene"
            className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => setPlaying((p) => !p)}
            className="rounded-[8px] border border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] px-3 py-1.5 font-data text-xs font-medium text-white inline-flex items-center gap-1.5 cursor-pointer"
          >
            {playing ? <Pause className="h-3.5 w-3.5" aria-hidden="true" /> : <Play className="h-3.5 w-3.5" aria-hidden="true" />}
            <span>{playing ? 'Pause' : 'Play'}</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveIdx((i) => (i + 1) % SCENES.length)}
            aria-label="Next scene"
            className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
          >
            <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => { setPlaying(false); setActiveIdx(0) }}
            aria-label="Replay walkthrough"
            className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* 7-Step Track */}
      <div className="border-b border-[var(--bb-border)] bg-[var(--bb-surface)] px-4 py-2.5 flex gap-1.5 overflow-x-auto">
        {SCENES.map((s) => {
          const active = s.id === activeIdx
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => { setPlaying(false); setActiveIdx(s.id) }}
              className={`shrink-0 rounded-[8px] border px-3 py-1.5 font-data text-[11px] transition-colors cursor-pointer ${
                active
                  ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                  : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)] hover:border-[var(--bb-cobalt)]'
              }`}
            >
              {s.num} {s.title}
            </button>
          )
        })}
      </div>

      {/* Active Scene Stage */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 p-6 md:p-8 items-center min-h-[260px]">
        <div className="lg:col-span-5 space-y-3">
          <div className="inline-flex items-center gap-2 font-data text-xs font-semibold text-[var(--bb-cobalt-text)]">
            <Icon className="h-4 w-4" aria-hidden="true" />
            <span>Scene {scene.num} · {scene.tag}</span>
          </div>
          <h3 className="font-editorial text-2xl md:text-3xl font-bold text-[var(--bb-ink)]">
            {scene.title}
          </h3>
          <p className="text-sm text-[var(--bb-ink-muted)] leading-relaxed">
            {scene.summary}
          </p>
          {activeIdx === SCENES.length - 1 && (
            <div className="pt-2">
              <Link to="/learner" className="bb-btn-cobalt inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold no-underline">
                <span>Try the real platform</span>
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>
          )}
        </div>

        <div className="lg:col-span-7">
          <SceneVisual visual={scene.visual} />
        </div>
      </div>
    </section>
  )
}
