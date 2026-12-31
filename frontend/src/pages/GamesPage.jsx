import { useCallback, useEffect, useState } from 'react'
import { Gamepad2, Lightbulb, ShieldAlert, Sparkles } from 'lucide-react'
import { api } from '../services/api'

export default function GamesPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [games, setGames] = useState([])
  const [activeGame, setActiveGame] = useState(null)
  const [roundIdx, setRoundIdx] = useState(0)
  const [answer, setAnswer] = useState('')
  const [showHint, setShowHint] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const loadGames = useCallback(async (lid) => {
    setError(null)
    try {
      const res = await api.journeyGames(lid)
      const list = res.data || []
      setGames(list)
      if (list.length > 0 && !activeGame) {
        setActiveGame(list[0])
        setRoundIdx(0)
        setAnswer(list[0].rounds?.[0]?.starter_code || '')
      }
    } catch (err) {
      setError(err.message)
    }
  }, [activeGame])

  useEffect(() => {
    loadGames(learnerId)
  }, [learnerId, loadGames])

  const selectGame = (g) => {
    setActiveGame(g)
    setRoundIdx(0)
    setResult(null)
    setShowHint(false)
    setAnswer(g.rounds?.[0]?.starter_code || '')
  }

  const currentRound = activeGame?.rounds?.[roundIdx] || null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!activeGame || !currentRound || !answer.trim()) return
    setError(null)
    try {
      const res = await api.submitGame(activeGame.game_id, {
        learner_id: learnerId,
        round_id: currentRound.round_id,
        answer,
      })
      setResult(res.data)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Phase 5.5 · Interactive Learning & Skill Games</div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1 inline-flex items-center gap-3">
            <Gamepad2 className="h-8 w-8 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
            Interactive Skill Games Studio
          </h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            6 original educational mini-games prioritized against your current Proof Graph gaps. Practice safely with static/simulated feedback.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--bb-amber)] px-2.5 py-1 font-data text-[11px] text-[var(--bb-amber-ink)]">
            <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
            Games award practice XP only — never verified credentials
          </span>
          <select aria-label="Learner" value={learnerId} onChange={(e) => setLearnerId(e.target.value)} className="rounded-[4px] border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-2 font-data text-xs">
            {['L050', 'L051', 'L030', 'L016', 'L001'].map((id) => <option key={id} value={id}>{id}</option>)}
          </select>
        </div>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-3">
          <div className="bb-label-caps">Choose a Game ({games.length})</div>
          {games.map((g) => (
            <button
              key={g.game_id}
              type="button"
              onClick={() => selectGame(g)}
              className={`w-full text-left bb-dossier-card p-3.5 space-y-1 cursor-pointer transition-colors ${activeGame?.game_id === g.game_id ? 'border-[var(--bb-cobalt)] bg-[var(--bb-surface-elevated)]' : ''}`}
            >
              <div className="flex items-center justify-between gap-2 font-data text-[10px] text-[var(--bb-ink-subtle)]">
                <span>{g.category} · {g.difficulty} · {g.skill_id}</span>
                {g.recommended_for_gap && (
                  <span className="inline-flex items-center gap-0.5 text-[var(--bb-cobalt-text)] font-semibold">
                    <Sparkles className="h-3 w-3" /> Gap Match
                  </span>
                )}
              </div>
              <div className="font-editorial text-base font-semibold">{g.title}</div>
              <p className="text-xs text-[var(--bb-ink-muted)]">{g.description}</p>
            </button>
          ))}
        </div>

        <div className="lg:col-span-2">
          {activeGame && currentRound ? (
            <form onSubmit={handleSubmit} className="bb-dossier-card p-6 space-y-4">
              <div className="flex flex-wrap justify-between items-center gap-2">
                <div>
                  <div className="bb-label-caps">{activeGame.category} · Round {roundIdx + 1} of {activeGame.rounds.length}</div>
                  <h2 className="font-editorial text-2xl font-semibold">{activeGame.title}</h2>
                </div>
                <span className="rounded border border-[var(--bb-border)] px-2 py-0.5 font-data text-[11px]">
                  {activeGame.execution_mode} (No Host Execution)
                </span>
              </div>

              <div className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4 text-sm">
                {currentRound.prompt}
              </div>

              {currentRound.options ? (
                <div className="space-y-2">
                  {currentRound.options.map((opt) => (
                    <label key={opt} className="flex items-center gap-2 rounded border border-[var(--bb-border)] p-2.5 text-xs cursor-pointer hover:bg-[var(--bb-surface-elevated)]">
                      <input type="radio" name="game-opt" value={opt} checked={answer === opt} onChange={(e) => setAnswer(e.target.value)} />
                      <span>{opt}</span>
                    </label>
                  ))}
                </div>
              ) : (
                <textarea
                  rows={5}
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-3 font-data text-xs"
                />
              )}

              {showHint && (
                <div className="rounded border border-[var(--bb-amber)] bg-[var(--bb-surface-attention)] p-2.5 text-xs">
                  <strong>Hint:</strong> {currentRound.hint}
                </div>
              )}

              {result && (
                <div className={`rounded border p-3 text-xs space-y-1 ${result.passed ? 'border-[var(--bb-lime)] bg-[var(--bb-surface-attention)]' : 'border-[var(--bb-amber)]'}`}>
                  <div className="font-semibold">
                    {result.passed ? 'PASSED' : 'TRY AGAIN'} · Score {result.score}% · +{result.xp_awarded} Practice XP
                  </div>
                  <div>{result.feedback}</div>
                </div>
              )}

              <div className="flex flex-wrap gap-2">
                <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">
                  Check Answer
                </button>
                <button type="button" onClick={() => setShowHint((h) => !h)} className="bb-btn-titanium px-3 py-2 text-xs inline-flex items-center gap-1 cursor-pointer">
                  <Lightbulb className="h-3.5 w-3.5" aria-hidden="true" /> {showHint ? 'Hide Hint' : 'Show Hint'}
                </button>
                {activeGame.rounds.length > 1 && (
                  <button
                    type="button"
                    onClick={() => {
                      const next = (roundIdx + 1) % activeGame.rounds.length
                      setRoundIdx(next)
                      setResult(null)
                      setShowHint(false)
                      setAnswer(activeGame.rounds[next]?.starter_code || '')
                    }}
                    className="bb-btn-titanium px-3 py-2 text-xs cursor-pointer"
                  >
                    Next Round
                  </button>
                )}
              </div>
            </form>
          ) : (
            <div className="bb-dossier-card p-6 text-sm text-[var(--bb-ink-muted)]">Select a game to begin.</div>
          )}
        </div>
      </div>
    </div>
  )
}
