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
  { rx: 3.2, rz: 2.8, tiltX: 0.12, tiltZ: -0.06, orbitSpeed: 0.25, spinSpeed: 0.55 },
  { rx: 4.1, rz: 3.6, tiltX: -0.14, tiltZ: 0.1, orbitSpeed: 0.20, spinSpeed: 0.48 },
  { rx: 5.0, rz: 4.4, tiltX: 0.18, tiltZ: 0.12, orbitSpeed: 0.16, spinSpeed: 0.44 },
  { rx: 5.9, rz: 5.2, tiltX: -0.1, tiltZ: -0.12, orbitSpeed: 0.13, spinSpeed: 0.5 },
  { rx: 6.8, rz: 6.0, tiltX: 0.15, tiltZ: 0.08, orbitSpeed: 0.105, spinSpeed: 0.38 },
  { rx: 7.7, rz: 6.8, tiltX: -0.18, tiltZ: 0.09, orbitSpeed: 0.088, spinSpeed: 0.42 },
  { rx: 8.6, rz: 7.6, tiltX: 0.11, tiltZ: -0.1, orbitSpeed: 0.072, spinSpeed: 0.36 },
  { rx: 9.5, rz: 8.4, tiltX: -0.12, tiltZ: 0.07, orbitSpeed: 0.06, spinSpeed: 0.4 },
]

const PLANET_WORLDS = [
  {
    id: 'P01',
    name: 'Programming Languages',
    category: 'Languages',
    level: 2,
    state: 'provisional',
    deps: [],
    topics: [
      { id: 'S01', name: 'Python' },
      { id: 'S02', name: 'JavaScript' },
      { id: 'LANG-TS', name: 'TypeScript' },
      { id: 'LANG-JAVA', name: 'Java' },
      { id: 'LANG-C', name: 'C' },
      { id: 'LANG-CPP', name: 'C++' },
      { id: 'LANG-CS', name: 'C#' },
      { id: 'LANG-GO', name: 'Go (Golang)' },
      { id: 'LANG-RUST', name: 'Rust' },
      { id: 'LANG-KT', name: 'Kotlin' },
    ],
  },
  {
    id: 'P02',
    name: 'Web Development',
    category: 'Web',
    level: 2,
    state: 'confirmed',
    deps: ['P01'],
    topics: [
      { id: 'S03', name: 'HTML & CSS' },
      { id: 'WEB-REACT', name: 'React' },
      { id: 'WEB-RESP', name: 'Responsive Design' },
      { id: 'S08', name: 'REST APIs & JSON' },
      { id: 'WEB-NODE', name: 'Node.js' },
      { id: 'WEB-STATE', name: 'State Management' },
      { id: 'WEB-AUTH', name: 'Authentication' },
      { id: 'WEB-A11Y', name: 'Web Accessibility' },
      { id: 'WEB-PERF', name: 'Web Performance' },
      { id: 'WEB-DEPLOY', name: 'Frontend Deployment' },
    ],
  },
  {
    id: 'P03',
    name: 'Data & Databases',
    category: 'Data',
    level: 1,
    state: 'provisional',
    deps: ['P01'],
    topics: [
      { id: 'S05', name: 'SQL' },
      { id: 'DB-PG', name: 'PostgreSQL' },
      { id: 'DB-MODEL', name: 'Data Modeling' },
      { id: 'DB-INDEX', name: 'Query Indexing' },
      { id: 'S14', name: 'Pandas' },
      { id: 'S12', name: 'Data Cleaning' },
      { id: 'S10', name: 'Excel & Spreadsheets' },
      { id: 'S11', name: 'Statistics' },
      { id: 'S13', name: 'Data Visualization' },
      { id: 'DB-ETL', name: 'ETL Pipelines' },
    ],
  },
  {
    id: 'P04',
    name: 'AI & Machine Learning',
    category: 'AI / ML',
    level: 0,
    state: 'missing',
    deps: ['P01', 'P03'],
    topics: [
      { id: 'S15', name: 'Machine Learning Basics' },
      { id: 'AI-SUP', name: 'Supervised Learning' },
      { id: 'AI-FEAT', name: 'Feature Engineering' },
      { id: 'AI-EVAL', name: 'Model Evaluation' },
      { id: 'AI-NN', name: 'Neural Networks' },
      { id: 'AI-NLP', name: 'NLP Fundamentals' },
      { id: 'AI-RAG', name: 'Embeddings & RAG' },
      { id: 'AI-PROMPT', name: 'Prompt Engineering' },
      { id: 'AI-FAIR', name: 'AI Fairness & Ethics' },
      { id: 'AI-SKLEARN', name: 'Scikit-learn Workflows' },
    ],
  },
  {
    id: 'P05',
    name: 'Algorithms & Core CS',
    category: 'Core CS',
    level: 1,
    state: 'provisional',
    deps: ['P01'],
    topics: [
      { id: 'S06', name: 'Data Structures' },
      { id: 'CS-ARR', name: 'Arrays & Strings' },
      { id: 'CS-HASH', name: 'Hash Maps' },
      { id: 'CS-LIST', name: 'Linked Lists' },
      { id: 'CS-STACK', name: 'Stacks & Queues' },
      { id: 'CS-TREE', name: 'Trees & Graphs' },
      { id: 'CS-SORT', name: 'Sorting & Searching' },
      { id: 'CS-DP', name: 'Dynamic Programming' },
      { id: 'S07', name: 'Debugging' },
      { id: 'CS-SYS', name: 'System Design Basics' },
    ],
  },
  {
    id: 'P06',
    name: 'Cloud & DevOps',
    category: 'Cloud',
    level: 1,
    state: 'confirmed',
    deps: ['P02'],
    topics: [
      { id: 'S04', name: 'Git & Version Control' },
      { id: 'OPS-LINUX', name: 'Linux Fundamentals' },
      { id: 'OPS-BASH', name: 'Bash / Shell Scripting' },
      { id: 'OPS-DOCKER', name: 'Docker & Containers' },
      { id: 'OPS-CICD', name: 'CI/CD Pipelines' },
      { id: 'OPS-CLOUD', name: 'Cloud Compute' },
      { id: 'OPS-NET', name: 'Networking Basics' },
      { id: 'OPS-LOG', name: 'Monitoring & Logs' },
      { id: 'OPS-IAC', name: 'Infrastructure as Code' },
      { id: 'OPS-LB', name: 'Load Balancing' },
    ],
  },
  {
    id: 'P07',
    name: 'Cybersecurity',
    category: 'Security',
    level: 0,
    state: 'missing',
    deps: ['P02', 'P06'],
    topics: [
      { id: 'SEC-THREAT', name: 'Threat Modeling' },
      { id: 'SEC-OWASP', name: 'OWASP Top 10' },
      { id: 'SEC-CRYPT', name: 'Encryption & Hashing' },
      { id: 'SEC-ED25519', name: 'Ed25519 Signatures' },
      { id: 'SEC-NET', name: 'Network Security' },
      { id: 'SEC-IAM', name: 'IAM & RBAC' },
      { id: 'SEC-VAL', name: 'Input Validation' },
      { id: 'SEC-SCAN', name: 'Vulnerability Scanning' },
      { id: 'SEC-IR', name: 'Incident Response' },
      { id: 'SEC-PRIV', name: 'Privacy by Design' },
    ],
  },
  {
    id: 'P08',
    name: 'Product & Career Skills',
    category: 'Career',
    level: 2,
    state: 'confirmed',
    deps: [],
    topics: [
      { id: 'CAR-REQ', name: 'Requirement Gathering' },
      { id: 'CAR-MAP', name: 'Process Mapping' },
      { id: 'S16', name: 'Written Communication' },
      { id: 'S17', name: 'Explaining Ideas Clearly' },
      { id: 'CAR-UX', name: 'UI/UX Wireframing' },
      { id: 'CAR-USAB', name: 'Usability Testing' },
      { id: 'S09', name: 'Software Testing' },
      { id: 'S18', name: 'Agile Teamwork' },
      { id: 'S19', name: 'Time Management' },
      { id: 'CAR-PORT', name: 'Portfolio Storytelling' },
    ],
  },
]

function enrichNodes(raw) {
  return raw.map((s, idx) => {
    const orbit = DEFAULT_ORBITS[idx % DEFAULT_ORBITS.length]
    return {
      ...s,
      rx: orbit.rx,
      rz: orbit.rz,
      tiltX: orbit.tiltX,
      tiltZ: orbit.tiltZ,
      orbitSpeed: orbit.orbitSpeed,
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

  const [rawNodes, setRawNodes] = useState(PLANET_WORLDS)
  const [sourceLabel, setSourceLabel] = useState('8 Skill Planets · 10 topics each (80 total)')
  const [selected, setSelected] = useState(PLANET_WORLDS[0])
  const [selectedTopicId, setSelectedTopicId] = useState(PLANET_WORLDS[0].topics[0].id)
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

        const updated = PLANET_WORLDS.map((planet) => {
          if (learnerSkillMap === null) return planet
          const levels = planet.topics.map((t) => {
            const rec = learnerSkillMap[t.id]
            return Number(rec?.confirmed_level ?? rec?.demonstrated_level ?? rec?.proficiency_level ?? 0)
          })
          const confirmedCount = levels.filter((lvl) => lvl > 0).length
          const maxLvl = Math.max(0, ...levels)
          return {
            ...planet,
            level: maxLvl,
            state: confirmedCount >= 2 ? 'confirmed' : confirmedCount >= 1 ? 'provisional' : 'missing',
          }
        })

        if (!active) return
        setRawNodes(updated)
        setSelected((prev) => prev || updated[0])
        setSourceLabel(
          learnerSkillMap !== null
            ? 'Your authenticated profile · 8 Planets · 10 topics each'
            : '8 Skill Planets · 10 topics each (80 total)'
        )
      } catch {
        // Keep honest 8-planet demonstration view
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
      const topicMatch = (n.topics || []).some((t) => t.name.toLowerCase().includes(q) || t.id.toLowerCase().includes(q))
      const qOk = !q || n.name.toLowerCase().includes(q) || n.id.toLowerCase().includes(q) || topicMatch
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
            onClick={() => {
              setSelected(n)
              setSelectedTopicId(n.topics?.[0]?.id || n.id)
            }}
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
                  onSelectNode={(n) => {
                    setSelected(n)
                    setSelectedTopicId(n.topics?.[0]?.id || n.id)
                  }}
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
              <span className="bb-label-caps">Select Planet ({filteredNodes.length} of 8)</span>
              <select
                value={activeNode === 'CORE' ? 'CORE' : activeNode?.id || ''}
                onChange={(e) => {
                  const val = e.target.value
                  if (val === 'CORE') {
                    setSelected('CORE')
                  } else {
                    const match = filteredNodes.find((n) => n.id === val)
                    if (match) {
                      setSelected(match)
                      setSelectedTopicId(match.topics?.[0]?.id || match.id)
                    }
                  }
                }}
                className="w-full rounded-[8px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs text-[var(--bb-ink)] focus:border-[var(--bb-cobalt)] focus:outline-none"
              >
                <option value="CORE">Central Energy Core (Overview)</option>
                {filteredNodes.map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.name} ({(n.topics || []).length} topics)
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
                <span className="font-data text-xs font-semibold text-[var(--bb-cobalt-text)]">
                  {activeNode.id} · {(activeNode.topics || []).length} Topics
                </span>
                <SplitMark state={activeNode.state === 'missing' ? 'missing' : activeNode.state} showLabel size={16} />
              </div>
              <h3 className="font-editorial text-2xl font-bold text-[var(--bb-ink)]">
                {activeNode.name}
              </h3>

              {/* 10 Topics inside this planet */}
              <div className="space-y-1.5">
                <div className="font-data text-[10px] uppercase tracking-wider text-[var(--bb-ink-subtle)]">
                  10 Topics on this Planet
                </div>
                <div className="grid grid-cols-2 gap-1.5 max-h-[210px] overflow-y-auto pr-1">
                  {(activeNode.topics || []).map((topic) => {
                    const isPicked = selectedTopicId === topic.id
                    return (
                      <button
                        key={topic.id}
                        type="button"
                        onClick={() => setSelectedTopicId(topic.id)}
                        className={`text-left rounded-[6px] border px-2.5 py-1.5 text-[11px] font-medium cursor-pointer transition-colors ${
                          isPicked
                            ? 'border-[var(--bb-cobalt)] bg-[var(--bb-cobalt)] text-white'
                            : 'border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] text-[var(--bb-ink)] hover:border-[var(--bb-cobalt)]'
                        }`}
                      >
                        {topic.name}
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="pt-2 border-t border-[var(--bb-border)] font-data text-xs">
                <span className="text-[var(--bb-ink-subtle)]">Prerequisites:</span>{' '}
                {(activeNode.deps || []).length > 0 ? activeNode.deps.join(', ') : 'None (root planet)'}
              </div>
              <div className="flex flex-wrap gap-2 pt-1">
                <Link
                  to={`/assessment?skill_id=${encodeURIComponent(selectedTopicId || activeNode.id)}`}
                  className="bb-btn-cobalt inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold no-underline"
                >
                  <span>Assess Topic</span>
                  <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
                <Link
                  to={`/roadmap?skill_id=${encodeURIComponent(selectedTopicId || activeNode.id)}`}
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
