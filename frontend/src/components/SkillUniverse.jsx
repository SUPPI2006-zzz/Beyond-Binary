import { Component, lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Play, Pause, RotateCcw, ZoomIn, ZoomOut, Compass,
  List, Globe, Maximize2, Minimize2, ArrowRight, Search,
} from 'lucide-react'
import { SplitMark } from './SplitMark'
import { useMotionMode } from '../context/MotionContext'
import { useTheme } from '../context/ThemeContext'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../services/api'

const SolarSystemCanvas = lazy(() => import('./SolarSystemCanvas'))

class WebGLErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }
  static getDerivedStateFromError() {
    return { hasError: true }
  }
  render() {
    if (this.state.hasError) {
      return this.props.fallback
    }
    return this.props.children
  }
}

const DEFAULT_ORBITS = [
  { rx: 3.1, rz: 2.7, tiltX: 0.14, tiltZ: -0.08, orbitSpeed: 0.24, spinSpeed: 0.55 },
  { rx: 4.1, rz: 3.6, tiltX: -0.18, tiltZ: 0.12, orbitSpeed: 0.19, spinSpeed: 0.45 },
  { rx: 5.0, rz: 4.3, tiltX: 0.22, tiltZ: 0.14, orbitSpeed: 0.15, spinSpeed: 0.4 },
  { rx: 5.9, rz: 5.1, tiltX: -0.12, tiltZ: -0.16, orbitSpeed: 0.12, spinSpeed: 0.5 },
  { rx: 6.7, rz: 5.8, tiltX: 0.16, tiltZ: 0.08, orbitSpeed: 0.1, spinSpeed: 0.35 },
  { rx: 7.5, rz: 6.4, tiltX: -0.22, tiltZ: 0.1, orbitSpeed: 0.085, spinSpeed: 0.48 },
]

const FALLBACK_NODES = [
  { id: 'S01', name: 'Python', category: 'Programming', level: 3, state: 'confirmed', deps: [] },
  { id: 'S02', name: 'JavaScript', category: 'Programming', level: 2, state: 'provisional', deps: [] },
  { id: 'S03', name: 'HTML & CSS', category: 'Web', level: 2, state: 'confirmed', deps: [] },
  { id: 'S04', name: 'Git & VCS', category: 'Tools', level: 2, state: 'confirmed', deps: [] },
  { id: 'S05', name: 'SQL', category: 'Databases', level: 1, state: 'provisional', deps: [] },
  { id: 'S06', name: 'Data Structures', category: 'DSA', level: 0, state: 'missing', deps: ['S01'] },
]

const EXTENDED_LANGUAGES = [
  { id: 'LANG-TS', name: 'TypeScript', category: 'Languages', level: 0, state: 'missing', deps: ['S02'] },
  { id: 'LANG-JAVA', name: 'Java', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-C', name: 'C', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-CPP', name: 'C++', category: 'Languages', level: 0, state: 'missing', deps: ['LANG-C'] },
  { id: 'LANG-CS', name: 'C#', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-GO', name: 'Go (Golang)', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-RUST', name: 'Rust', category: 'Languages', level: 0, state: 'missing', deps: ['LANG-C'] },
  { id: 'LANG-KT', name: 'Kotlin', category: 'Languages', level: 0, state: 'missing', deps: ['LANG-JAVA'] },
  { id: 'LANG-SWIFT', name: 'Swift', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-PHP', name: 'PHP', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-RUBY', name: 'Ruby', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-DART', name: 'Dart', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-R', name: 'R', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-SCALA', name: 'Scala', category: 'Languages', level: 0, state: 'missing', deps: ['LANG-JAVA'] },
  { id: 'LANG-BASH', name: 'Bash / Shell', category: 'Languages', level: 0, state: 'missing', deps: [] },
  { id: 'LANG-SOL', name: 'Solidity', category: 'Languages', level: 0, state: 'missing', deps: ['S02'] },
]

function mergeWithLanguages(baseNodes) {
  const existingNames = new Set(baseNodes.map((n) => (n.name || '').trim().toLowerCase()))
  const extras = EXTENDED_LANGUAGES.filter((l) => !existingNames.has(l.name.toLowerCase()))
  return [...baseNodes, ...extras]
}

function enrichNodes(raw) {
  return raw.map((s, idx) => {
    const orbit = DEFAULT_ORBITS[idx % DEFAULT_ORBITS.length]
    const ringBonus = Math.floor(idx / DEFAULT_ORBITS.length) * 0.9
    return {
      ...s,
      rx: orbit.rx + ringBonus,
      rz: orbit.rz + ringBonus * 0.85,
      tiltX: orbit.tiltX,
      tiltZ: orbit.tiltZ,
      orbitSpeed: Math.max(0.05, orbit.orbitSpeed - ringBonus * 0.015),
      spinSpeed: orbit.spinSpeed,
      initialAngle: (idx / Math.max(raw.length, 1)) * Math.PI * 2,
    }
  })
}

export function SkillUniverse() {
  const { mode } = useMotionMode()
  const { theme } = useTheme()
  const { isAuthenticated, profile } = useAuth()
  const isDark = theme === 'dark'

  const [rawNodes, setRawNodes] = useState(() => mergeWithLanguages(FALLBACK_NODES))
  const [sourceLabel, setSourceLabel] = useState('Taxonomy demonstration preview')
  const [selected, setSelected] = useState(null)
  const [viewMode, setViewMode] = useState(mode === 'lite' ? 'list' : '3d')
  const [paused, setPaused] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [autoRotate, setAutoRotate] = useState(true)
  const [showOrbits, setShowOrbits] = useState(false)
  const [showLabels, setShowLabels] = useState(false)
  const [expanded, setExpanded] = useState(false)
  const [resetSignal, setResetSignal] = useState(0)
  const [zoomSignal, setZoomSignal] = useState(null)
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [searchQuery, setSearchQuery] = useState('')

  useEffect(() => {
    if (mode === 'lite') setViewMode('list')
  }, [mode])

  useEffect(() => {
    let active = true
    const loadData = async () => {
      try {
        const res = await apiRequest('/skills')
        if (!active || !res?.data?.length) return
        const sample = res.data

        let learnerSkillMap = null
        if (isAuthenticated && profile?.learner_id) {
          try {
            const pRes = await apiRequest(`/learners/${profile.learner_id}/skills`)
            const records = pRes?.data?.demonstrated_skills || pRes?.data?.skills || pRes?.data || []
            if (Array.isArray(records)) {
              learnerSkillMap = Object.fromEntries(
                records.map((r) => [r.skill_id || r.id, r])
              )
            }
          } catch {
            learnerSkillMap = {}
          }
        }

        const mapped = sample.map((s, idx) => {
          const sid = s.skill_id || s.id
          if (learnerSkillMap !== null) {
            const rec = learnerSkillMap[sid]
            const confirmedLevel = Number(rec?.confirmed_level ?? rec?.demonstrated_level ?? rec?.proficiency_level ?? 0)
            const provisionalLevel = Number(rec?.provisional_level ?? 0)
            const state = confirmedLevel > 0 ? 'confirmed' : provisionalLevel > 0 ? 'provisional' : 'missing'
            return {
              id: sid,
              name: s.name || s.skill_name || sid,
              category: s.category || 'Core',
              level: confirmedLevel || provisionalLevel || 0,
              evidenceCount: Number(rec?.evidence_count ?? 0),
              state,
              deps: s.prerequisites || [],
            }
          }

          return {
            id: sid,
            name: s.name || s.skill_name || sid,
            category: s.category || 'Core',
            level: idx % 4 === 0 ? 3 : idx % 3 === 0 ? 2 : idx % 2 === 0 ? 1 : 0,
            evidenceCount: 0,
            state: idx % 4 === 0 ? 'confirmed' : idx % 3 === 0 ? 'provisional' : 'missing',
            deps: s.prerequisites || (idx > 2 ? [sample[0].skill_id || sample[0].id] : []),
          }
        })

        if (!active) return
        const combined = mergeWithLanguages(mapped)
        setRawNodes(combined)
        setSelected(combined[0])
        setSourceLabel(
          learnerSkillMap !== null
            ? 'Your authenticated persisted skill profile + languages'
            : 'Full taxonomy + programming languages (unassessed demo state)'
        )
      } catch {
        // Retain honest labeled fallback preview
      }
    }
    loadData()
    return () => { active = false }
  }, [isAuthenticated, profile])

  const categories = useMemo(() => {
    const set = new Set(['All'])
    rawNodes.forEach((n) => set.add(n.category || 'Core'))
    return Array.from(set)
  }, [rawNodes])

  const filteredNodes = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    const base = rawNodes.filter((n) => {
      const catOk = categoryFilter === 'All' || (n.category || 'Core') === categoryFilter
      const qOk = !q || n.name.toLowerCase().includes(q) || n.id.toLowerCase().includes(q)
      return catOk && qOk
    })
    return enrichNodes(base)
  }, [rawNodes, categoryFilter, searchQuery])

  const activeNode = useMemo(() => {
    if (selected === 'CORE') return 'CORE'
    if (selected && filteredNodes.some((n) => n.id === selected.id)) {
      return filteredNodes.find((n) => n.id === selected.id)
    }
    return filteredNodes[0] || null
  }, [selected, filteredNodes])

  const listFallback = (
    <div className="p-5 space-y-3 overflow-y-auto max-h-[460px]">
      <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">
        Accessible Skill List View · No continuous WebGL loop
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {filteredNodes.map((n) => (
          <button
            key={n.id}
            type="button"
            onClick={() => setSelected(n)}
            className={`text-left rounded-[12px] border p-3.5 transition-colors cursor-pointer ${
              activeNode !== 'CORE' && activeNode?.id === n.id
                ? 'border-[var(--bb-cobalt)] bg-[var(--bb-surface-elevated)]'
                : 'border-[var(--bb-border)] bg-[var(--bb-surface)] hover:border-[var(--bb-cobalt)]'
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-data text-xs font-semibold text-[var(--bb-cobalt-text)]">{n.id}</span>
              <SplitMark state={n.state === 'missing' ? 'missing' : n.state} showLabel size={14} />
            </div>
            <div className="font-editorial text-lg font-semibold mt-1 text-[var(--bb-ink)]">{n.name}</div>
            <div className="font-data text-[11px] text-[var(--bb-ink-subtle)] mt-0.5">
              {n.category} · Level {n.level}/4
            </div>
          </button>
        ))}
      </div>
    </div>
  )

  return (
    <div
      className={`rounded-[18px] border border-[var(--bb-border)] overflow-hidden bg-[var(--bb-surface)] shadow-[var(--bb-shadow-depth)] ${
        expanded ? 'fixed inset-4 z-50 flex flex-col' : ''
      }`}
    >
      {/* Header & Interactive Toolbar */}
      <div className="border-b border-[var(--bb-border)] bg-[var(--bb-bg)] px-5 py-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="bb-label-caps">Interactive WebGL Solar System · {sourceLabel}</div>
          <h2 className="font-editorial text-2xl md:text-3xl font-bold mt-0.5 text-[var(--bb-ink)]">
            Skill Universe
          </h2>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {viewMode === '3d' && (
            <>
              <button
                type="button"
                onClick={() => setPaused((p) => !p)}
                aria-label={paused ? 'Resume orbital motion' : 'Pause orbital motion'}
                className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
              >
                {paused ? <Play className="h-3.5 w-3.5" aria-hidden="true" /> : <Pause className="h-3.5 w-3.5" aria-hidden="true" />}
              </button>
              <button
                type="button"
                onClick={() => setSpeed((s) => (s === 1 ? 2 : s === 2 ? 0.5 : 1))}
                aria-label="Cycle simulation speed"
                className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] px-2.5 py-2 font-data text-[11px] text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
              >
                {speed}×
              </button>
              <button
                type="button"
                onClick={() => setShowOrbits((o) => !o)}
                aria-label="Toggle orbital paths"
                className={`rounded-[8px] border px-2.5 py-2 font-data text-[11px] cursor-pointer ${
                  showOrbits
                    ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                    : 'border-[var(--bb-border)] bg-[var(--bb-surface)] text-[var(--bb-ink)]'
                }`}
              >
                Orbits
              </button>
              <button
                type="button"
                onClick={() => setShowLabels((l) => !l)}
                aria-label="Toggle skill labels"
                className={`rounded-[8px] border px-2.5 py-2 font-data text-[11px] cursor-pointer ${
                  showLabels
                    ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                    : 'border-[var(--bb-border)] bg-[var(--bb-surface)] text-[var(--bb-ink)]'
                }`}
              >
                Labels
              </button>
              <button
                type="button"
                onClick={() => setAutoRotate((r) => !r)}
                aria-label="Toggle auto-rotate"
                className={`rounded-[8px] border px-2.5 py-2 font-data text-[11px] inline-flex items-center gap-1 cursor-pointer ${
                  autoRotate
                    ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                    : 'border-[var(--bb-border)] bg-[var(--bb-surface)] text-[var(--bb-ink)]'
                }`}
              >
                <Compass className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Orbit</span>
              </button>
              <button
                type="button"
                onClick={() => setZoomSignal({ dir: 'in', n: Date.now() })}
                aria-label="Zoom in"
                className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
              >
                <ZoomIn className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => setZoomSignal({ dir: 'out', n: Date.now() })}
                aria-label="Zoom out"
                className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
              >
                <ZoomOut className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => setResetSignal((s) => s + 1)}
                aria-label="Reset camera view"
                className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </>
          )}

          <button
            type="button"
            onClick={() => setViewMode((v) => (v === '3d' ? 'list' : '3d'))}
            className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] px-2.5 py-2 font-data text-[11px] inline-flex items-center gap-1.5 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
          >
            {viewMode === '3d' ? <List className="h-3.5 w-3.5" aria-hidden="true" /> : <Globe className="h-3.5 w-3.5" aria-hidden="true" />}
            <span>{viewMode === '3d' ? 'List View' : '3D View'}</span>
          </button>

          <button
            type="button"
            onClick={() => setExpanded((e) => !e)}
            aria-label={expanded ? 'Exit expanded view' : 'Expand view'}
            className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface)] p-2 text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)] cursor-pointer"
          >
            {expanded ? <Minimize2 className="h-3.5 w-3.5" aria-hidden="true" /> : <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      {/* Category Filter + Search Bar */}
      <div className="border-b border-[var(--bb-border)] bg-[var(--bb-surface)] px-5 py-2.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategoryFilter(cat)}
              className={`rounded-[6px] border px-2.5 py-1 font-data text-[11px] cursor-pointer transition-colors ${
                categoryFilter === cat
                  ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                  : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink-muted)] hover:border-[var(--bb-cobalt)]'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <label className="relative flex items-center">
          <Search className="h-3.5 w-3.5 text-[var(--bb-ink-subtle)] absolute left-2.5" aria-hidden="true" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter skills…"
            aria-label="Filter skills"
            className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] pl-8 pr-3 py-1 text-xs text-[var(--bb-ink)] focus:border-[var(--bb-cobalt)] focus:outline-none"
          />
        </label>
      </div>

      {/* Main 3D Viewport + Side Inspector */}
      <div className={`grid grid-cols-1 lg:grid-cols-12 ${expanded ? 'flex-1 min-h-0' : ''}`}>
        <div className={`lg:col-span-8 relative bg-[#04060D] ${expanded ? 'min-h-[420px] h-full' : 'h-[62vh] min-h-[500px] max-h-[720px]'}`}>
          {viewMode === '3d' ? (
            <WebGLErrorBoundary fallback={listFallback}>
              <Suspense
                fallback={
                  <div className="flex h-full items-center justify-center font-data text-xs text-[var(--bb-ink-muted)]">
                    Loading WebGL 3D Skill Solar System…
                  </div>
                }
              >
                <SolarSystemCanvas
                  nodes={filteredNodes}
                  selectedId={activeNode === 'CORE' ? 'CORE' : activeNode?.id || null}
                  onSelectNode={(n) => setSelected(n)}
                  onSelectCore={() => setSelected('CORE')}
                  paused={paused}
                  speed={speed}
                  autoRotate={autoRotate}
                  showOrbits={showOrbits}
                  showLabels={showLabels}
                  resetSignal={resetSignal}
                  zoomSignal={zoomSignal}
                  isDark={isDark}
                  isImmersive={mode === 'immersive'}
                />
              </Suspense>
            </WebGLErrorBoundary>
          ) : (
            listFallback
          )}

          {viewMode === '3d' && (
            <div className="pointer-events-none absolute bottom-3 left-3 rounded-[6px] border border-[var(--bb-border)] bg-[var(--bb-bg)]/90 px-2.5 py-1 font-data text-[10px] text-[var(--bb-ink-muted)]">
              Drag to rotate · Scroll to zoom · Select a skill
            </div>
          )}
        </div>

        {/* Detail Inspector Panel */}
        <div className="lg:col-span-4 border-t lg:border-t-0 lg:border-l border-[var(--bb-border)] bg-[var(--bb-surface)] p-5 flex flex-col justify-between gap-4">
          <div className="space-y-4">
            <label className="block space-y-1 text-xs">
              <span className="bb-label-caps">Select Planet / Language ({filteredNodes.length})</span>
              <select
                value={activeNode === 'CORE' ? 'CORE' : activeNode?.id || ''}
                onChange={(e) => {
                  const val = e.target.value
                  if (val === 'CORE') {
                    setSelected('CORE')
                  } else {
                    const match = filteredNodes.find((n) => n.id === val)
                    if (match) setSelected(match)
                  }
                }}
                className="w-full rounded-[8px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs text-[var(--bb-ink)] focus:border-[var(--bb-cobalt)] focus:outline-none"
              >
                <option value="CORE">Central Energy Core (Overview)</option>
                {filteredNodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.name} — {n.category} ({n.id})
                  </option>
                ))}
              </select>
            </label>

          {activeNode === 'CORE' ? (
            <div className="space-y-3">
              <div className="bb-lime-chip inline-block rounded-[4px] px-2 py-0.5 text-[10px] uppercase">
                Central Energy Core
              </div>
              <h3 className="font-editorial text-2xl font-bold text-[var(--bb-ink)]">
                Skill Identity Summary
              </h3>
              <p className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">
                Public demonstration view combining taxonomy skills, prerequisite links, and Ed25519 credential states. Sign in to inspect your personal persisted profile.
              </p>
              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-[var(--bb-border)] font-data text-xs">
                <div className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2.5">
                  <div className="text-[10px] uppercase text-[var(--bb-ink-subtle)]">Visible Skills</div>
                  <div className="text-base font-semibold text-[var(--bb-ink)]">{filteredNodes.length}</div>
                </div>
                <div className="rounded-[8px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-2.5">
                  <div className="text-[10px] uppercase text-[var(--bb-ink-subtle)]">Confirmed</div>
                  <div className="text-base font-semibold text-[var(--bb-emerald-ink)]">
                    {filteredNodes.filter((n) => n.state === 'confirmed').length}
                  </div>
                </div>
              </div>
            </div>
          ) : activeNode ? (
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="font-data text-xs font-semibold text-[var(--bb-cobalt-text)]">{activeNode.id}</span>
                <SplitMark state={activeNode.state === 'missing' ? 'missing' : activeNode.state} showLabel size={16} />
              </div>
              <h3 className="font-editorial text-2xl font-bold text-[var(--bb-ink)]">
                {activeNode.name}
              </h3>
              <div className="font-data text-[11px] text-[var(--bb-ink-subtle)]">
                Category: {activeNode.category || 'Core'} · Specimen Level: {activeNode.level} / 4
              </div>
              <p className="text-xs text-[var(--bb-ink-muted)] leading-relaxed">
                {activeNode.state === 'confirmed'
                  ? 'Confirmed specimen skill orbiting the central Energy Core with Acid Lime illumination.'
                  : activeNode.state === 'provisional'
                    ? 'Provisional signal awaiting additional practical assessment evidence.'
                    : 'Unassessed skill. Complete an adaptive challenge to confirm proficiency.'}
              </p>
              <div className="pt-2 border-t border-[var(--bb-border)] font-data text-xs">
                <span className="text-[var(--bb-ink-subtle)]">Prerequisites:</span>{' '}
                {(activeNode.deps || []).length > 0 ? activeNode.deps.join(', ') : 'None (root skill)'}
              </div>
              <div className="flex flex-wrap gap-2 pt-2">
                <Link
                  to={`/assessment?skill_id=${encodeURIComponent(activeNode.id)}`}
                  className="bb-btn-cobalt inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold no-underline"
                >
                  <span>Start Assessment</span>
                  <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
                <Link
                  to={`/roadmap?skill_id=${encodeURIComponent(activeNode.id)}`}
                  className="bb-btn-titanium inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold no-underline"
                >
                  <span>View Roadmap</span>
                </Link>
              </div>
            </div>
          ) : (
            <div className="text-xs text-[var(--bb-ink-muted)]">Select a planet or the central core to inspect details.</div>
          )}
          </div>

          {/* Legend */}
          <div className="pt-3 border-t border-[var(--bb-border)] flex flex-wrap gap-3 font-data text-[10px] text-[var(--bb-ink-muted)]">
            <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-[#CCFF00]" /> Confirmed</span>
            <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-[#0047FF]" /> Provisional</span>
            <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-[#38D9FF]" /> Prerequisite</span>
          </div>
        </div>
      </div>
    </div>
  )
}
