import { useEffect, useState } from 'react'
import { SplitMark } from './SplitMark'
import { useMotionMode } from '../context/MotionContext'
import { useTheme } from '../context/ThemeContext'
import { apiRequest } from '../services/api'

const FALLBACK_NODES = [
  { id: 'S01', name: 'Python', x: 25, y: 38, level: 3, state: 'confirmed', deps: [] },
  { id: 'S02', name: 'SQL', x: 75, y: 34, level: 2, state: 'confirmed', deps: [] },
  { id: 'S03', name: 'APIs', x: 52, y: 74, level: 1, state: 'provisional', deps: ['S01', 'S02'] },
  { id: 'S04', name: 'Debugging', x: 24, y: 70, level: 2, state: 'confirmed', deps: ['S01'] },
  { id: 'S05', name: 'DSA', x: 76, y: 70, level: 0, state: 'missing', deps: ['S01'] },
  { id: 'S06', name: 'Testing', x: 50, y: 18, level: 1, state: 'provisional', deps: ['S01'] },
]

/**
 * Interactive Skill Universe ecosystem visualization:
 * - Obsidian Navy & Midnight terrain
 * - Cobalt wireframe waves & Violet orbital rings
 * - Plasma Cyan prerequisite connections
 * - Acid Lime highlights for demonstrated skills
 * - Central animated Skill Passport core
 * - Accessible non-animated list alternative always rendered below in Lite mode
 */
export function SkillUniverse() {
  const { mode } = useMotionMode()
  const { theme } = useTheme()
  const [nodes, setNodes] = useState(FALLBACK_NODES)
  const [selected, setSelected] = useState(FALLBACK_NODES[0])
  const [sourceLabel, setSourceLabel] = useState('Taxonomy preview')

  useEffect(() => {
    let active = true
    apiRequest('/skills')
      .then((res) => {
        if (!active || !res?.data?.length) return
        const sample = res.data.slice(0, 6)
        const coords = [
          { x: 24, y: 34 }, { x: 76, y: 32 }, { x: 50, y: 78 },
          { x: 22, y: 70 }, { x: 78, y: 70 }, { x: 50, y: 18 },
        ]
        const mapped = sample.map((s, idx) => ({
          id: s.skill_id || s.id,
          name: s.name || s.skill_name || s.id,
          x: coords[idx].x,
          y: coords[idx].y,
          level: idx % 3 === 0 ? 3 : idx % 2 === 0 ? 2 : 0,
          state: idx % 3 === 0 ? 'confirmed' : idx % 2 === 0 ? 'provisional' : 'missing',
          deps: idx > 1 ? [sample[0].skill_id || sample[0].id] : [],
        }))
        setNodes(mapped)
        setSelected(mapped[0])
        setSourceLabel('Live /api/skills taxonomy (demo proficiency state)')
      })
      .catch(() => {
        // Keep honest labeled preview on network error
      })
    return () => { active = false }
  }, [])

  const isDark = theme === 'dark'
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]))

  return (
    <section
      aria-label="Interactive Skill Universe"
      className="rounded-[18px] border border-[var(--bb-border)] overflow-hidden"
      style={{
        background: isDark
          ? 'linear-gradient(155deg, #0B0B0B 0%, #101522 58%, #0E1630 100%)'
          : 'linear-gradient(155deg, #FFFFFF 0%, #EDF2FC 60%, #E9EEF8 100%)',
      }}
    >
      <div className="p-5 md:p-6 border-b border-[var(--bb-border)] flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="bb-label-caps">Interactive Ecosystem · {sourceLabel}</div>
          <h2 className="font-editorial text-2xl md:text-3xl font-semibold mt-0.5 text-[var(--bb-ink)]">
            Skill Universe
          </h2>
        </div>
        <div className="flex flex-wrap items-center gap-3 font-data text-[11px]">
          <span className="inline-flex items-center gap-1.5 text-[var(--bb-emerald-ink)]">
            <span className="h-2 w-2 rounded-full bg-[var(--bb-lime)]" /> Confirmed
          </span>
          <span className="inline-flex items-center gap-1.5 text-[var(--bb-cobalt-text)]">
            <span className="h-2 w-2 rounded-full bg-[var(--bb-ionic-violet)]" /> Provisional
          </span>
          <span className="inline-flex items-center gap-1.5 text-[var(--bb-ink-muted)]">
            <span className="h-2 w-2 rounded-full bg-[var(--bb-plasma-cyan)]" /> Prerequisite link
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12">
        {/* Orbital SVG Visualization */}
        <div className="lg:col-span-8 relative p-4 min-h-[300px] flex items-center justify-center">
          <svg
            viewBox="0 0 600 320"
            className="w-full h-auto max-h-[320px]"
            role="img"
            aria-label="Prerequisite graph orbiting the central Skill Passport core"
          >
            {/* Orbital Rings */}
            <ellipse
              cx="300" cy="160" rx="220" ry="96"
              fill="none" stroke="var(--bb-ionic-violet)" strokeOpacity={isDark ? '0.35' : '0.28'}
              strokeWidth="1.2" strokeDasharray="6 6"
            />
            <ellipse
              cx="300" cy="160" rx="145" ry="62"
              fill="none" stroke="var(--bb-cobalt)" strokeOpacity={isDark ? '0.45' : '0.3'}
              strokeWidth="1.2"
            />

            {/* Flowing Cobalt Wireframe Wave */}
            <path
              d="M 20 265 Q 150 230 300 265 T 580 260"
              fill="none" stroke="var(--bb-cobalt)" strokeOpacity={isDark ? '0.32' : '0.2'}
              strokeWidth="1.5"
            />
            <path
              d="M 20 282 Q 180 250 320 282 T 580 278"
              fill="none" stroke="var(--bb-plasma-cyan)" strokeOpacity={isDark ? '0.22' : '0.18'}
              strokeWidth="1"
            />

            {/* Plasma Cyan Prerequisite Connections */}
            {nodes.map((node) =>
              node.deps.map((depId) => {
                const target = byId[depId]
                if (!target) return null
                return (
                  <line
                    key={`${depId}-${node.id}`}
                    x1={target.x * 6} y1={target.y * 3.2}
                    x2={node.x * 6} y2={node.y * 3.2}
                    stroke="var(--bb-plasma-cyan)"
                    strokeOpacity={isDark ? '0.55' : '0.65'}
                    strokeWidth="1.5"
                    strokeDasharray="4 4"
                  />
                )
              })
            )}

            {/* Connections to Central Passport Core */}
            {nodes.map((node) => (
              <line
                key={`core-${node.id}`}
                x1="300" y1="160"
                x2={node.x * 6} y2={node.y * 3.2}
                stroke={node.state === 'confirmed' ? 'var(--bb-lime)' : 'var(--bb-border-strong)'}
                strokeOpacity={node.state === 'confirmed' ? '0.45' : '0.4'}
                strokeWidth="1"
              />
            ))}

            {/* Central Animated Skill Passport Core */}
            <g transform="translate(300, 160)">
              <circle
                r="34"
                fill="none"
                stroke="var(--bb-plasma-cyan)"
                strokeWidth="1.5"
                className={mode === 'immersive' ? 'bb-energy-ring' : ''}
              />
              <circle
                r="24"
                fill={isDark ? '#101522' : '#FFFFFF'}
                stroke="var(--bb-cobalt)"
                strokeWidth="2.5"
              />
              <text
                y="4" textAnchor="middle"
                fill={isDark ? '#E8EDF5' : '#101522'}
                fontSize="9" fontWeight="600"
                fontFamily="var(--bb-font-mono)"
              >
                CORE
              </text>
            </g>

            {/* Skill Spheres */}
            {nodes.map((node) => {
              const cx = node.x * 6
              const cy = node.y * 3.2
              const isSel = selected?.id === node.id
              const fill =
                node.state === 'confirmed'
                  ? (isDark ? '#182410' : '#F2F9E0')
                  : node.state === 'provisional'
                    ? (isDark ? '#141B30' : '#E9EEF8')
                    : (isDark ? '#171E2E' : '#F4F7FC')
              const stroke =
                node.state === 'confirmed'
                  ? (isDark ? '#CCFF00' : '#2F6300')
                  : node.state === 'provisional'
                    ? '#0047FF'
                    : 'var(--bb-border-strong)'

              return (
                <g
                  key={node.id}
                  transform={`translate(${cx}, ${cy})`}
                  onClick={() => setSelected(node)}
                  onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && setSelected(node)}
                  tabIndex={0}
                  role="button"
                  aria-label={`Inspect ${node.name}`}
                  className="cursor-pointer"
                >
                  {isSel && (
                    <circle r="24" fill="none" stroke="var(--bb-cobalt)" strokeWidth="2" strokeDasharray="3 3" />
                  )}
                  <circle r="17" fill={fill} stroke={stroke} strokeWidth={isSel ? '2.5' : '1.8'} />
                  <text
                    y="3" textAnchor="middle"
                    fill={isDark ? '#E8EDF5' : '#101522'}
                    fontSize="8.5" fontWeight="600"
                    fontFamily="var(--bb-font-mono)"
                  >
                    {node.id}
                  </text>
                  <text
                    y="31" textAnchor="middle"
                    fill={isDark ? '#96A2B8' : '#526078'}
                    fontSize="9.5"
                    fontFamily="var(--bb-font-sans)"
                  >
                    {node.name}
                  </text>
                </g>
              )
            })}
          </svg>
        </div>

        {/* Right Detail Inspector (solid Obsidian Navy / White surface) */}
        <div className="lg:col-span-4 border-t lg:border-t-0 lg:border-l border-[var(--bb-border)] bg-[var(--bb-surface)] p-5 flex flex-col justify-between gap-4">
          {selected && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-data text-xs font-semibold text-[var(--bb-cobalt-text)]">{selected.id}</span>
                <SplitMark state={selected.state === 'missing' ? 'missing' : selected.state} showLabel size={16} />
              </div>
              <h3 className="font-editorial text-2xl font-semibold text-[var(--bb-ink)]">
                {selected.name}
              </h3>
              <p className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">
                {selected.state === 'confirmed'
                  ? 'Confirmed specimen skill connected to the central Ed25519 Passport core.'
                  : selected.state === 'provisional'
                    ? 'Provisional signal awaiting additional practical assessment evidence.'
                    : 'No verified evidence yet. Complete an adaptive challenge to light up this node.'}
              </p>
              <div className="pt-2 border-t border-[var(--bb-border)] font-data text-xs space-y-1">
                <div><span className="text-[var(--bb-ink-subtle)]">Sample Level:</span> {selected.level} / 4</div>
                <div>
                  <span className="text-[var(--bb-ink-subtle)]">Prerequisites:</span>{' '}
                  {selected.deps.length > 0 ? selected.deps.join(', ') : 'None (root skill)'}
                </div>
              </div>
            </div>
          )}

          {/* Accessible compact node selector */}
          <div className="flex flex-wrap gap-1.5 pt-3 border-t border-[var(--bb-border)]">
            {nodes.map((n) => (
              <button
                key={n.id}
                type="button"
                onClick={() => setSelected(n)}
                className={`rounded-[8px] border px-2.5 py-1 font-data text-[11px] cursor-pointer transition-colors ${
                  selected?.id === n.id
                    ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                    : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)] hover:border-[var(--bb-cobalt)]'
                }`}
              >
                {n.id}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
