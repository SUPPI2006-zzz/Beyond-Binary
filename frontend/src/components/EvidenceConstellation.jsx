import { motion } from 'motion/react'
import { useMotionMode } from '../context/MotionContext'
import { SplitMark } from './SplitMark'

/**
 * Evidence Constellation Assembly:
 * Visualizes real demonstrated skills connected to assessment evidence & resume claims.
 * Renders a crisp static diagram in Lite Mode.
 */
export function EvidenceConstellation({ demonstrated = [], resumeClaims = [] }) {
  const { mode, config } = useMotionMode()
  const isLite = mode === 'lite'

  const nodes = [
    ...demonstrated.map((s) => ({
      id: `demo-${s.skill_id}`,
      skill_id: s.skill_id,
      name: s.name || s.skill_id,
      kind: s.evidence_count >= 2 ? 'confirmed' : 'provisional',
      level: s.estimated_level,
      confidence: s.confidence,
      evidenceCount: s.evidence_count,
    })),
    ...resumeClaims
      .filter((rc) => !demonstrated.some((d) => d.skill_id === rc.skill_id))
      .slice(0, 6)
      .map((rc) => ({
        id: `claim-${rc.skill_id}`,
        skill_id: rc.skill_id,
        name: rc.name || rc.skill_id,
        kind: 'unverified',
        level: 0,
        confidence: 0,
        evidenceCount: 0,
      })),
  ].slice(0, 10)

  if (nodes.length === 0) {
    return (
      <div className="border border-dashed border-[var(--bb-border-strong)] rounded-[4px] p-6 text-center text-sm text-[var(--bb-ink-muted)]">
        No skill evidence or resume claims recorded yet for this learner. Upload a resume or start an adaptive assessment to assemble the constellation.
      </div>
    )
  }

  const cx = 240
  const cy = 120
  const radius = 84

  return (
    <div className="border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] rounded-[4px] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <span className="bb-label-caps">Evidence Constellation · Live Graph</span>
        <div className="flex flex-wrap items-center gap-3 text-[11px]">
          <SplitMark state="confirmed" showLabel label="Confirmed" size={14} />
          <SplitMark state="provisional" showLabel label="Provisional" size={14} />
          <SplitMark state="unverified" showLabel label="Resume claim" size={14} />
        </div>
      </div>

      <svg
        viewBox="0 0 480 240"
        className="w-full h-auto max-h-[260px]"
        role="img"
        aria-label="Evidence constellation linking demonstrated skills and unverified resume claims"
      >
        {/* Connection lines */}
        {nodes.map((node, idx) => {
          const angle = (idx / nodes.length) * Math.PI * 2 - Math.PI / 2
          const nx = cx + Math.cos(angle) * radius * 1.45
          const ny = cy + Math.sin(angle) * radius
          const stroke =
            node.kind === 'confirmed'
              ? 'var(--bb-emerald)'
              : node.kind === 'provisional'
                ? 'var(--bb-violet)'
                : 'var(--bb-border-strong)'
          return isLite ? (
            <line
              key={`l-${node.id}`}
              x1={cx}
              y1={cy}
              x2={nx}
              y2={ny}
              stroke={stroke}
              strokeWidth={node.kind === 'unverified' ? 1 : 2}
              strokeDasharray={node.kind === 'unverified' ? '4 4' : undefined}
            />
          ) : (
            <motion.line
              key={`l-${node.id}`}
              x1={cx}
              y1={cy}
              x2={nx}
              y2={ny}
              stroke={stroke}
              strokeWidth={node.kind === 'unverified' ? 1 : 2}
              strokeDasharray={node.kind === 'unverified' ? '4 4' : undefined}
              initial={{ pathLength: 0, opacity: 0 }}
              animate={{ pathLength: 1, opacity: 1 }}
              transition={{ duration: config.durationSlow, delay: idx * 0.05 }}
            />
          )
        })}

        {/* Center hub */}
        <circle cx={cx} cy={cy} r="28" fill="var(--bb-surface)" stroke="var(--bb-border-strong)" strokeWidth="1.5" />
        <text x={cx} y={cy - 3} textAnchor="middle" fill="var(--bb-ink)" fontSize="9" fontFamily="var(--bb-font-mono)">
          PROFILE
        </text>
        <text x={cx} y={cy + 9} textAnchor="middle" fill="var(--bb-ink-muted)" fontSize="8" fontFamily="var(--bb-font-mono)">
          {demonstrated.length} EV
        </text>

        {/* Skill nodes */}
        {nodes.map((node, idx) => {
          const angle = (idx / nodes.length) * Math.PI * 2 - Math.PI / 2
          const nx = cx + Math.cos(angle) * radius * 1.45
          const ny = cy + Math.sin(angle) * radius
          const fill =
            node.kind === 'confirmed'
              ? 'var(--bb-emerald)'
              : node.kind === 'provisional'
                ? 'var(--bb-violet)'
                : 'var(--bb-surface-muted)'
          return (
            <g key={node.id}>
              <circle cx={nx} cy={ny} r="13" fill={fill} stroke="var(--bb-ink)" strokeWidth="1" />
              <text
                x={nx}
                y={ny + 3}
                textAnchor="middle"
                fill={node.kind === 'unverified' ? 'var(--bb-ink)' : '#FFFFFF'}
                fontSize="8"
                fontFamily="var(--bb-font-mono)"
                fontWeight="600"
              >
                {node.skill_id}
              </text>
              <text
                x={nx}
                y={ny + 24}
                textAnchor="middle"
                fill="var(--bb-ink-muted)"
                fontSize="8"
                fontFamily="var(--bb-font-sans)"
              >
                {node.kind === 'unverified' ? 'Claim' : `L${node.level}`}
              </text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}
