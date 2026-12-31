import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, X } from 'lucide-react'

const COMMAND_ITEMS = [
  { label: 'Skill Universe (Home)', path: '/', tag: 'Core' },
  { label: 'Learner Dossier & Resume Intelligence', path: '/learner', tag: 'Learner' },
  { label: 'Journey Hub, 13 Tracks & Claims Dashboard', path: '/journey', tag: 'Learning' },
  { label: 'Educational Game Arcade & 8 Experiment Labs', path: '/games', tag: 'Interactive' },
  { label: 'Adaptive Assessment & Coding Playground', path: '/assess', tag: 'Assessment' },
  { label: 'Multilingual AI Interview Studio', path: '/interview', tag: 'Interview' },
  { label: 'AI Career Mentor & Exam-Aware Planner', path: '/mentor', tag: 'Mentor' },
  { label: 'Beyond Binary Proof Graph & 18 Innovations', path: '/proof-graph', tag: 'Evidence' },
  { label: 'Digital Skill Passport & Portable Proof Bundle', path: '/passport', tag: 'Credential' },
  { label: 'Recruiter Control Centre & Blind Ranking', path: '/recruiter', tag: 'Hiring' },
  { label: 'Placement Officer Cohort Dashboard', path: '/placement', tag: 'Campus' },
  { label: 'Binary AI Hybrid RAG Assistant', path: '/assistant', tag: 'Copilot' },
  { label: 'Privacy, Consent & Data Controls', path: '/privacy', tag: 'Privacy' },
]

/** Searchable Ctrl+K / Cmd+K Command Palette preserving keyboard focus & router history. */
export function CommandPalette() {
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const inputRef = useRef(null)

  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen((v) => !v)
      } else if (e.key === 'Escape') {
        setOpen(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => {
    if (open) {
      setTimeout(() => inputRef.current?.focus(), 20)
    }
  }, [open])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return COMMAND_ITEMS
    return COMMAND_ITEMS.filter((i) => i.label.toLowerCase().includes(q) || i.tag.toLowerCase().includes(q))
  }, [query])

  if (!open) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Quick Navigation Command Palette"
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/45 px-4 pt-20 backdrop-blur-sm"
      onClick={() => setOpen(false)}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-lg rounded-[16px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface)] p-4 shadow-[var(--bb-shadow-depth)] space-y-3"
      >
        <div className="flex items-center gap-2 border-b border-[var(--bb-border)] pb-2.5">
          <Search className="h-4 w-4 text-[var(--bb-ink-muted)]" aria-hidden="true" />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to any Beyond Binary workspace..."
            className="flex-1 bg-transparent text-sm text-[var(--bb-ink)] focus:outline-none"
          />
          <button type="button" aria-label="Close palette" onClick={() => setOpen(false)} className="text-[var(--bb-ink-muted)] cursor-pointer">
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="max-h-72 overflow-y-auto space-y-1">
          {filtered.map((item) => (
            <button
              key={item.path}
              type="button"
              onClick={() => {
                setOpen(false)
                setQuery('')
                navigate(item.path)
              }}
              className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-[var(--bb-surface-elevated)] cursor-pointer"
            >
              <span className="font-medium text-[var(--bb-ink)]">{item.label}</span>
              <span className="font-data text-[10px] uppercase tracking-wider text-[var(--bb-cobalt-text)]">{item.tag}</span>
            </button>
          ))}
          {filtered.length === 0 && (
            <div className="py-4 text-center text-xs text-[var(--bb-ink-muted)]">No matching workspace found.</div>
          )}
        </div>
      </div>
    </div>
  )
}
