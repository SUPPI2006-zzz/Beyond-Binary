import { useState } from 'react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence } from 'motion/react'
import { ChevronDown, ChevronUp, Download, ExternalLink, Layers } from 'lucide-react'
import { useMotionMode } from '../context/MotionContext'
import { SplitMark } from './SplitMark'
import { VelocityTiltCard } from './InteractiveControls'

/**
 * Physical credential-inspired Skill Passport with:
 * - Solid opaque double-rule die-cut surfaces (zero frosted glass)
 * - Velocity tilt in Immersive desktop mode
 * - Explicit 3D Exploded Layer Separation & Reassembly (Identity, Skill, Signature, QR)
 * - Conventional flat expandable details panel (never requires a 3D gesture)
 */
export function SkillPassportCard({ credential }) {
  const { mode, config } = useMotionMode()
  const [expanded, setExpanded] = useState(false)
  const [exploded, setExploded] = useState(false)

  const signed = credential.signed_credential || {}
  const status = credential.revoked ? 'revoked' : 'verified'
  const canExplode = mode !== 'lite'

  return (
    <VelocityTiltCard className="bb-perspective" maxDeg={6}>
      <article className="bb-dossier-card bb-double-rule p-5 md:p-6 bg-[var(--bb-surface-elevated)]">
        {/* Top stamp header */}
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-dashed border-[var(--bb-border-strong)] pb-4">
          <div>
            <div className="bb-label-caps">Beyond Binary · Skill Passport Seal</div>
            <h3 className="font-editorial text-2xl font-semibold mt-1 text-[var(--bb-ink)]">
              {signed.skill_name || credential.skill_id}
            </h3>
            <div className="font-data text-xs text-[var(--bb-ink-subtle)] mt-1">
              SERIAL: {credential.credential_id}
            </div>
          </div>
          <div className="flex flex-col items-end gap-1.5">
            <SplitMark state={status} showLabel label={credential.revoked ? 'Revoked' : 'Verified & Active'} size={24} />
            <span className="font-data text-[11px] px-2 py-0.5 border border-[var(--bb-border-strong)] bg-[var(--bb-surface)]">
              LEVEL {credential.proficiency_level} / 4
            </span>
          </div>
        </div>

        {/* Exploded 3D layer separation toggle */}
        <AnimatePresence mode="wait" initial={false}>
          {exploded && canExplode ? (
            <motion.div
              key="exploded"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: config.durationBase }}
              className="mt-4 space-y-2.5 bb-preserve-3d"
            >
              {[
                { label: 'Layer 01 · Identity', val: `${credential.learner_id} · ${signed.issuer_id || 'beyond-binary-issuer'}`, z: 0 },
                { label: 'Layer 02 · Demonstrated Skill', val: `${signed.skill_name || credential.skill_id} — Level ${credential.proficiency_level}/4 (${signed.evidence_count ?? 0} confirmed records)`, z: 10 },
                { label: 'Layer 03 · Ed25519 Signature', val: `Key ${credential.public_key_id} · ${(signed.signature || '').slice(0, 28)}…`, z: 20 },
                { label: 'Layer 04 · Public QR Verification', val: credential.verification_url, z: 30 },
              ].map((layer, i) => (
                <motion.div
                  key={layer.label}
                  initial={{ y: 12, rotateX: -12, opacity: 0 }}
                  animate={{ y: 0, rotateX: 0, opacity: 1, x: i * 4 }}
                  transition={{ duration: config.durationBase, delay: i * 0.06 }}
                  style={{ boxShadow: 'var(--bb-shadow-stamp)' }}
                  className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] px-3 py-2 text-xs font-data"
                >
                  <div className="bb-label-caps text-[10px]">{layer.label}</div>
                  <div className="mt-0.5 break-all">{layer.val}</div>
                </motion.div>
              ))}
            </motion.div>
          ) : (
            <motion.div
              key="assembled"
              initial={mode === 'lite' ? false : { opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={mode === 'lite' ? undefined : { opacity: 0 }}
              transition={{ duration: config.durationFast }}
              className="mt-4 grid grid-cols-1 sm:grid-cols-12 gap-4 items-center"
            >
              <div className="sm:col-span-8 space-y-2 text-xs">
                <div className="flex justify-between border-b border-[var(--bb-border)] pb-1">
                  <span className="text-[var(--bb-ink-muted)]">Learner ID</span>
                  <span className="font-data font-medium">{credential.learner_id}</span>
                </div>
                <div className="flex justify-between border-b border-[var(--bb-border)] pb-1">
                  <span className="text-[var(--bb-ink-muted)]">Issuer</span>
                  <span className="font-data">{signed.issuer_id || 'beyond-binary-issuer'}</span>
                </div>
                <div className="flex justify-between border-b border-[var(--bb-border)] pb-1">
                  <span className="text-[var(--bb-ink-muted)]">Evidence records</span>
                  <span className="font-data">{signed.evidence_count ?? '—'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--bb-ink-muted)]">Issued (UTC)</span>
                  <span className="font-data">{(signed.issued_at || '').slice(0, 10) || '—'}</span>
                </div>
              </div>
              <div className="sm:col-span-4 flex flex-col items-center gap-1.5">
                <img
                  src={credential.qr_png_url}
                  alt={`QR code to verify credential ${credential.credential_id}`}
                  className="h-24 w-24 border border-[var(--bb-border-strong)] bg-white p-1"
                />
                <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">Scan to verify</span>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Actions */}
        <div className="mt-4 pt-3 border-t border-[var(--bb-border)] flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to={`/verify/${credential.credential_id}`}
              className="bb-button-ripple inline-flex items-center gap-1.5 rounded-[4px] bg-[var(--bb-violet)] px-3 py-1.5 text-xs font-medium text-[var(--bb-violet-ink)] no-underline"
            >
              <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Open public verifier</span>
            </Link>
            <a
              href={credential.download_url}
              download={`${credential.credential_id}.json`}
              className="bb-button-ripple inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--bb-border-strong)] px-3 py-1.5 text-xs font-medium text-[var(--bb-ink)] no-underline hover:bg-[var(--bb-surface)]"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Download JSON</span>
            </a>
            {canExplode && (
              <button
                type="button"
                onClick={() => setExploded((v) => !v)}
                className="bb-button-ripple inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-border-strong)] px-2.5 py-1.5 text-xs font-medium cursor-pointer hover:bg-[var(--bb-surface)]"
              >
                <Layers className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{exploded ? 'Reassemble' : 'Explode layers'}</span>
              </button>
            )}
          </div>
          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex items-center gap-1 text-xs font-data text-[var(--bb-ink-muted)] cursor-pointer hover:text-[var(--bb-ink)]"
          >
            <span>{expanded ? 'Hide details' : 'Signature details'}</span>
            {expanded ? <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" /> : <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />}
          </button>
        </div>

        {/* Conventional expandable panel (never requires 3D gesture) */}
        {expanded && (
          <div className="mt-3 rounded-[4px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-3 font-data text-[11px] space-y-1 break-all">
            <div><strong>Algorithm:</strong> {signed.algorithm || 'Ed25519'} · <strong>Key ID:</strong> {credential.public_key_id}</div>
            <div><strong>Evidence Digest:</strong> {signed.evidence_digest}</div>
            <div><strong>Signature:</strong> {signed.signature}</div>
          </div>
        )}
      </article>
    </VelocityTiltCard>
  )
}
