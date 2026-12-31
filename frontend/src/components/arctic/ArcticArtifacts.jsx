import { useEffect, useState } from 'react'
import { CheckCircle2, FileCheck2, Layers, ShieldCheck, Sparkles } from 'lucide-react'
import { useMotionMode } from '../../context/MotionContext'

/** GSAP-style 3D perspective card swapper with pauseOnHover and accessible Next button. */
export function ArcticCardSwap({ cards = [], delay = 4200, className = '' }) {
  const { mode } = useMotionMode()
  const reduced = mode === 'lite' || mode === 'minimal'
  const [active, setActive] = useState(0)
  const [paused, setPaused] = useState(false)

  useEffect(() => {
    if (reduced || paused || cards.length < 2) return
    const id = window.setInterval(() => setActive((p) => (p + 1) % cards.length), delay)
    return () => clearInterval(id)
  }, [cards.length, delay, paused, reduced])

  if (!cards.length) return null

  return (
    <div
      className={`relative space-y-3 ${className}`}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
    >
      <div className="relative h-60 w-full [perspective:1100px]">
        {cards.map((card, idx) => {
          const offset = (idx - active + cards.length) % cards.length
          const isFront = offset === 0
          return (
            <div
              key={card.id || idx}
              onClick={() => setActive(idx)}
              style={{
                transform: reduced
                  ? 'none'
                  : `translate3d(${offset * 16}px, ${-offset * 10}px, ${-offset * 36}px) skewY(${isFront ? 0 : 2.5}deg)`,
                zIndex: cards.length - offset,
                opacity: offset > 2 ? 0 : 1 - offset * 0.16,
              }}
              className={`absolute inset-0 rounded-[16px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-5 shadow-[var(--bb-shadow-depth)] transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] cursor-pointer flex flex-col justify-between ${
                isFront ? 'ring-2 ring-[var(--bb-cobalt)]/40' : ''
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-data text-[10px] uppercase tracking-widest text-[var(--bb-cobalt-text)]">
                    {card.badge || `0${idx + 1}`}
                  </span>
                  <Sparkles className="h-4 w-4 text-[var(--bb-plasma-cyan)]" aria-hidden="true" />
                </div>
                <h4 className="mt-2 font-editorial text-xl font-bold text-[var(--bb-ink)]">{card.title}</h4>
                <p className="mt-1.5 text-xs md:text-sm text-[var(--bb-ink-muted)] leading-relaxed">{card.body}</p>
              </div>
              <div className="font-data text-[11px] text-[var(--bb-emerald-ink)]">{card.footer}</div>
            </div>
          )
        })}
      </div>
      <div className="flex items-center justify-between text-xs font-data text-[var(--bb-ink-muted)]">
        <span>Card {active + 1} of {cards.length}</span>
        <button
          type="button"
          onClick={() => setActive((p) => (p + 1) % cards.length)}
          className="bb-btn-titanium px-3 py-1 text-xs cursor-pointer"
        >
          Swap Next Card
        </button>
      </div>
    </div>
  )
}

/** Progressive printed credential / receipt artifact with 4 cumulative cues and animated dashed perforation. */
export function PrintedArtifactStage({
  lotId = 'RCP-2026-8841',
  credentialName = 'Verified Backend Systems',
  resultText = 'Confirmed · Level 3',
  issuedDate = '2026-12-31',
  className = '',
}) {
  const [phase, setPhase] = useState(2)
  const cues = [
    '01 · Claim & Rubric Loaded',
    '02 · Deterministic & AI Scoring Verified',
    '03 · Ed25519 Signature Minted',
    '04 · Perforated Portable Receipt Ready',
  ]

  return (
    <section className={`rounded-[18px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-5 md:p-6 ${className}`}>
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        <div className="lg:col-span-5 space-y-3">
          <div className="bb-label-caps">Progressive Printed Artifact</div>
          <h3 className="font-editorial text-2xl font-bold text-[var(--bb-ink)]">Immutable Evidence Receipt</h3>
          <div className="space-y-2">
            {cues.map((cue, idx) => (
              <button
                key={cue}
                type="button"
                onClick={() => setPhase(idx)}
                className={`w-full text-left rounded-lg border px-3 py-2 font-data text-xs transition-all cursor-pointer ${
                  idx <= phase
                    ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)]/10 text-[var(--bb-ink)]'
                    : 'border-[var(--bb-border)] text-[var(--bb-ink-subtle)]'
                }`}
              >
                {cue}
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-7 flex justify-center">
          <div
            style={{
              transform: `scale(${0.92 + phase * 0.025})`,
            }}
            className="w-full max-w-md rounded-[14px] border-2 border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-5 shadow-[var(--bb-shadow-stamp)] transition-transform duration-300"
          >
            <div className="flex items-center justify-between font-data text-[10px] uppercase tracking-widest text-[var(--bb-ink-muted)]">
              <span>BEYOND BINARY · PROOF ARTIFACT</span>
              <span className="text-[var(--bb-cobalt-text)]">{lotId}</span>
            </div>
            <div className="mt-3 font-editorial text-2xl font-bold text-[var(--bb-ink)]">{credentialName}</div>

            {/* Animated dashed perforation */}
            <div
              style={{
                opacity: phase >= 3 ? 1 : 0.35,
                transform: `translateY(${phase >= 3 ? 4 : 0}px)`,
              }}
              className="my-4 border-t-2 border-dashed border-[var(--bb-cobalt)] transition-all duration-300"
            />

            <div className="grid grid-cols-3 gap-2 font-data text-[11px]">
              <div>
                <div className="text-[var(--bb-ink-subtle)]">LOT</div>
                <div className="font-semibold text-[var(--bb-ink)]">{phase >= 0 ? lotId : 'pending'}</div>
              </div>
              <div>
                <div className="text-[var(--bb-ink-subtle)]">RESULT</div>
                <div className="font-semibold text-[var(--bb-emerald-ink)]">{phase >= 1 ? resultText : 'pending'}</div>
              </div>
              <div>
                <div className="text-[var(--bb-ink-subtle)]">ISSUED</div>
                <div className="font-semibold text-[var(--bb-ink)]">{phase >= 2 ? issuedDate : 'pending'}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

/** Exploded-view component assembly & reassembly of the 4-layer Beyond Binary Proof Stack. */
export function ExplodedProofAssembly({ className = '' }) {
  const [exploded, setExploded] = useState(true)
  const layers = [
    { id: 'claim', label: 'Layer 1 · Resume Claim', desc: 'Extracted & normalized skill claims (unverified)', icon: FileCheck2, dx: -26, dy: -16 },
    { id: 'assess', label: 'Layer 2 · Adaptive Assessment', desc: 'Rasch IRT + Parsons + static coding rubric', icon: Layers, dx: 26, dy: -8 },
    { id: 'receipt', label: 'Layer 3 · Evidence Receipt', desc: 'Immutable scoring breakdown + freshness TTL', icon: CheckCircle2, dx: -22, dy: 12 },
    { id: 'passport', label: 'Layer 4 · Ed25519 Passport', desc: 'Cryptographically signed, QR-verifiable credential', icon: ShieldCheck, dx: 22, dy: 20 },
  ]

  return (
    <section className={`rounded-[18px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-5 md:p-6 space-y-4 ${className}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="bb-label-caps">Exploded-View Proof Architecture</div>
          <h3 className="font-editorial text-xl md:text-2xl font-bold text-[var(--bb-ink)]">
            Inspect & Lock the 4-Layer Proof Stack
          </h3>
        </div>
        <button
          type="button"
          onClick={() => setExploded((v) => !v)}
          className="bb-btn-cobalt px-4 py-1.5 text-xs cursor-pointer"
        >
          {exploded ? 'Reassemble & Lock Stack' : 'Explode Proof Layers'}
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-2">
        {layers.map((layer) => {
          const Icon = layer.icon
          return (
            <div
              key={layer.id}
              style={{
                transform: exploded ? `translate3d(${layer.dx * 0.35}px, ${layer.dy * 0.45}px, 0)` : 'translate3d(0,0,0)',
              }}
              className="rounded-[12px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-4 transition-transform duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]"
            >
              <Icon className="h-5 w-5 text-[var(--bb-cobalt-text)] mb-2" aria-hidden="true" />
              <div className="font-editorial text-sm font-bold text-[var(--bb-ink)]">{layer.label}</div>
              <p className="mt-1 text-xs text-[var(--bb-ink-muted)]">{layer.desc}</p>
            </div>
          )
        })}
      </div>
    </section>
  )
}
