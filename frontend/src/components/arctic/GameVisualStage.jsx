import { Activity, Cpu, Database, GitBranch, Layers, ShieldCheck, TrendingUp } from 'lucide-react'

/** Subject-specific interactive stage for each of the 14 educational games. */
export function GameVisualStage({ game, round, result }) {
  if (!game) return null
  const gid = String(game.game_id || '').toLowerCase()

  const category =
    gid.includes('graph') || gid.includes('cyber') || gid.includes('career')
      ? 'network'
      : gid.includes('sql') || gid.includes('finance') || gid.includes('data')
      ? 'tabular'
      : gid.includes('circuit')
      ? 'circuit'
      : gid.includes('rag') || gid.includes('interview')
      ? 'semantic'
      : 'logic'

  return (
    <div className="rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-3.5 space-y-2">
      <div className="flex items-center justify-between text-[11px] font-data text-[var(--bb-cobalt-text)]">
        <span className="inline-flex items-center gap-1.5 uppercase tracking-wider">
          {category === 'network' && <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />}
          {category === 'tabular' && <Database className="h-3.5 w-3.5" aria-hidden="true" />}
          {category === 'circuit' && <Cpu className="h-3.5 w-3.5" aria-hidden="true" />}
          {category === 'semantic' && <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />}
          {category === 'logic' && <Layers className="h-3.5 w-3.5" aria-hidden="true" />}
          {game.title} · Subject Stage ({category})
        </span>
        <span className={result?.passed ? 'text-[var(--bb-emerald-ink)] font-semibold' : 'text-[var(--bb-ink-subtle)]'}>
          {result ? (result.passed ? 'ROUND PASSED' : 'NEEDS REVISION') : `ROUND ${round?.round_id || 'R1'}`}
        </span>
      </div>

      {category === 'network' && (
        <svg viewBox="0 0 320 64" className="w-full h-14" aria-hidden="true">
          <line x1="40" y1="32" x2="160" y2="16" stroke="var(--bb-border-strong)" strokeWidth="2" />
          <line x1="40" y1="32" x2="160" y2="48" stroke="var(--bb-border-strong)" strokeWidth="2" />
          <line x1="160" y1="16" x2="280" y2="32" stroke={result?.passed ? 'var(--bb-emerald-ink)' : 'var(--bb-cobalt)'} strokeWidth="2.5" />
          <line x1="160" y1="48" x2="280" y2="32" stroke="var(--bb-border-strong)" strokeWidth="2" />
          {[
            [40, 32, 'IN'],
            [160, 16, 'N1'],
            [160, 48, 'N2'],
            [280, 32, 'OUT'],
          ].map(([cx, cy, lbl]) => (
            <g key={lbl}>
              <circle cx={cx} cy={cy} r="11" fill="var(--bb-surface)" stroke="var(--bb-cobalt)" strokeWidth="2" />
              <text x={cx} y={cy + 3.5} textAnchor="middle" fontSize="8" fill="var(--bb-ink)" fontFamily="monospace">{lbl}</text>
            </g>
          ))}
        </svg>
      )}

      {category === 'circuit' && (
        <div className="flex items-center justify-around rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] py-2 font-data text-[11px]">
          <span className="rounded px-2 py-0.5 bg-[var(--bb-cobalt)]/15 text-[var(--bb-cobalt-text)]">A = 1</span>
          <span>──► [ AND / XOR GATE ] ──►</span>
          <span className={`rounded px-2 py-0.5 font-semibold ${result?.passed ? 'bg-[var(--bb-emerald)]/20 text-[var(--bb-emerald-ink)]' : 'bg-[var(--bb-surface-muted)]'}`}>
            Q = {result?.passed ? '1' : '?'}
          </span>
        </div>
      )}

      {(category === 'tabular' || category === 'semantic' || category === 'logic') && (
        <div className="grid grid-cols-3 gap-2 font-data text-[10px]">
          <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] px-2 py-1.5">
            <div className="text-[var(--bb-ink-subtle)]">DOMAIN</div>
            <div className="font-semibold text-[var(--bb-ink)] truncate">{game.domain || 'Applied CS'}</div>
          </div>
          <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] px-2 py-1.5">
            <div className="text-[var(--bb-ink-subtle)]">DIFFICULTY</div>
            <div className="font-semibold text-[var(--bb-cobalt-text)] uppercase">{game.difficulty || 'medium'}</div>
          </div>
          <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] px-2 py-1.5 inline-flex items-center gap-1">
            <ShieldCheck className="h-3.5 w-3.5 text-[var(--bb-emerald-ink)] shrink-0" aria-hidden="true" />
            <span>Practice Only</span>
          </div>
        </div>
      )}

      {!result && (
        <div className="flex items-center gap-1.5 text-[10px] font-data text-[var(--bb-ink-muted)]">
          <Activity className="h-3 w-3 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
          <span>Interactive round active — submit answer or inspect hint to advance.</span>
        </div>
      )}
    </div>
  )
}
