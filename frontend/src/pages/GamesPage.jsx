import { useCallback, useEffect, useState } from 'react'
import { FlaskConical, Gamepad2, Lightbulb, RotateCcw, ShieldAlert, Sparkles } from 'lucide-react'
import { api } from '../services/api'
import { TextPressure } from '../components/arctic/ArcticTextMotions'
import { AnimatedProgressRing, TiltGlowCard } from '../components/arctic/ArcticMicrointeractions'
import { DsaTraceVisualizer } from '../components/arctic/DsaTraceVisualizer'
import { LabInstrumentPanel } from '../components/arctic/LabInstrumentPanel'
import { GameVisualStage } from '../components/arctic/GameVisualStage'

export default function GamesPage() {
  const [learnerId, setLearnerId] = useState('L050')
  const [tab, setTab] = useState('arcade')
  const [difficulty, setDifficulty] = useState('all')
  const [variantSeed, setVariantSeed] = useState(null)
  const [games, setGames] = useState([])
  const [activeGame, setActiveGame] = useState(null)
  const [roundIdx, setRoundIdx] = useState(0)
  const [answer, setAnswer] = useState('')
  const [showHint, setShowHint] = useState(false)
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])

  const [labs, setLabs] = useState([])
  const [activeLab, setActiveLab] = useState(null)
  const [labParams, setLabParams] = useState({})
  const [labOutput, setLabOutput] = useState(null)
  const [labSavedMsg, setLabSavedMsg] = useState('')
  const [error, setError] = useState(null)

  const loadGames = useCallback(async (lid, diff, seed) => {
    setError(null)
    try {
      const qs = new URLSearchParams({ learner_id: lid })
      if (diff && diff !== 'all') qs.set('difficulty', diff)
      if (seed !== null && seed !== undefined) qs.set('variant_seed', String(seed))
      const [gRes, hRes] = await Promise.all([
        api.journeyGames(`${lid}${diff && diff !== 'all' ? `&difficulty=${diff}` : ''}${seed !== null && seed !== undefined ? `&variant_seed=${seed}` : ''}`),
        api.gameHistory(lid).catch(() => ({ data: [] })),
      ])
      const list = gRes.data || []
      setGames(list)
      setHistory(hRes.data || [])
      if (list.length > 0) {
        setActiveGame((prev) => {
          const match = prev ? list.find((x) => x.game_id === prev.game_id) : null
          const nextG = match || list[0]
          setRoundIdx(0)
          setAnswer(nextG.rounds?.[0]?.starter_code || '')
          return nextG
        })
      }
    } catch (err) {
      setError(err.message)
    }
  }, [])

  const loadLabs = useCallback(async () => {
    try {
      const res = await api.listExperimentLabs()
      const list = res.data || []
      setLabs(list)
      if (list.length > 0) {
        setActiveLab(list[0])
        setLabParams({ ...(list[0].default_params || {}) })
      }
    } catch (err) {
      setError(err.message)
    }
  }, [])

  useEffect(() => {
    loadGames(learnerId, difficulty, variantSeed)
  }, [learnerId, difficulty, variantSeed, loadGames])

  useEffect(() => {
    loadLabs()
  }, [loadLabs])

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
      const hRes = await api.gameHistory(learnerId).catch(() => ({ data: [] }))
      setHistory(hRes.data || [])
    } catch (err) {
      setError(err.message)
    }
  }

  const handleResetGame = async () => {
    if (!activeGame) return
    await api.resetGameHistory(learnerId, activeGame.game_id).catch(() => {})
    setRoundIdx(0)
    setResult(null)
    setShowHint(false)
    setAnswer(activeGame.rounds?.[0]?.starter_code || '')
    const hRes = await api.gameHistory(learnerId).catch(() => ({ data: [] }))
    setHistory(hRes.data || [])
  }

  const handleRunLab = async (e) => {
    e.preventDefault()
    if (!activeLab) return
    setError(null)
    setLabSavedMsg('')
    try {
      const res = await api.runExperimentLab(activeLab.lab_id, labParams)
      setLabOutput(res.data)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleSaveLab = async () => {
    if (!activeLab) return
    try {
      const res = await api.saveExperimentLab(activeLab.lab_id, learnerId, labParams)
      setLabOutput(res.data)
      setLabSavedMsg(`Saved (${res.data.saved_id})`)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleResetLab = async () => {
    if (!activeLab) return
    try {
      const res = await api.resetExperimentLab(activeLab.lab_id, learnerId)
      setLabParams({ ...(res.data?.default_params || activeLab.default_params || {}) })
      setLabOutput(null)
      setLabSavedMsg('Reset to default parameters.')
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 md:px-8 space-y-8">
      <div className="border-b border-[var(--bb-border)] pb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="bb-label-caps">Phase 5.5B · Educational Game Arcade & Experiment Labs</div>
          <div className="mt-1 font-editorial text-xl md:text-2xl tracking-wider text-[var(--bb-cobalt-text)]">
            <TextPressure text="ARCTIC ARCADE" />
          </div>
          <h1 className="font-editorial text-4xl md:text-5xl font-semibold mt-1 inline-flex items-center gap-3">
            <Gamepad2 className="h-8 w-8 text-[var(--bb-cobalt-text)]" aria-hidden="true" />
            Interactive Skill Games Studio
          </h1>
          <p className="mt-2 text-sm text-[var(--bb-ink-muted)] max-w-2xl">
            14 original educational mini-games prioritized against your Proof Graph gaps plus 8 mathematical Experiment Laboratories.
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

      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={() => setTab('arcade')} className={`px-3.5 py-2 text-xs font-medium rounded-[4px] cursor-pointer inline-flex items-center gap-1.5 ${tab === 'arcade' ? 'bb-btn-cobalt' : 'bb-btn-titanium'}`}>
          <Gamepad2 className="h-3.5 w-3.5" aria-hidden="true" /> Educational Game Arcade ({games.length})
        </button>
        <button type="button" onClick={() => setTab('labs')} className={`px-3.5 py-2 text-xs font-medium rounded-[4px] cursor-pointer inline-flex items-center gap-1.5 ${tab === 'labs' ? 'bb-btn-cobalt' : 'bb-btn-titanium'}`}>
          <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" /> Experiment Laboratories ({labs.length})
        </button>
      </div>

      {error && <div role="alert" className="rounded-[4px] border border-[var(--bb-coral)] bg-[var(--bb-surface-attention)] p-3 text-sm">{error}</div>}

      {tab === 'arcade' ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="bb-label-caps">Choose a Game ({games.length})</div>
              <div className="flex items-center gap-1.5">
                <select aria-label="Difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2 py-1 font-data text-[11px]">
                  <option value="all">All Levels</option>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
                <button type="button" onClick={() => setVariantSeed((s) => (s ? s + 1 : 7))} className="bb-btn-titanium px-2 py-1 text-[11px] cursor-pointer">
                  Variant
                </button>
              </div>
            </div>
            <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
              {games.map((g) => (
                <button
                  key={g.game_id}
                  type="button"
                  onClick={() => selectGame(g)}
                  className={`w-full text-left bb-dossier-card p-3 space-y-1 cursor-pointer transition-colors ${activeGame?.game_id === g.game_id ? 'border-[var(--bb-cobalt)] bg-[var(--bb-surface-elevated)]' : ''}`}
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
          </div>

          <div className="lg:col-span-2 space-y-6">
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

                <GameVisualStage game={activeGame} round={currentRound} result={result} />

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
                  <button type="button" onClick={handleResetGame} className="bb-btn-titanium px-3 py-2 text-xs inline-flex items-center gap-1 cursor-pointer">
                    <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" /> Retry / Reset
                  </button>
                </div>
              </form>
            ) : (
              <div className="bb-dossier-card p-6 text-sm text-[var(--bb-ink-muted)]">Select a game to begin.</div>
            )}

            <div className="bb-dossier-card p-4 space-y-2">
              <div className="bb-label-caps">Recent Practice History ({history.length})</div>
              {history.length === 0 ? (
                <p className="text-xs text-[var(--bb-ink-muted)]">No rounds recorded yet for {learnerId}.</p>
              ) : (
                <div className="space-y-1 max-h-40 overflow-y-auto font-data text-[11px]">
                  {history.slice(0, 8).map((h) => (
                    <div key={h.id} className="flex justify-between border-b border-[var(--bb-border)] py-1">
                      <span>{h.game_id} · {h.details?.round_id}</span>
                      <span>{h.details?.passed ? 'PASSED' : 'RETRY'} · {h.details?.score}% (+{h.details?.xp_awarded} XP)</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="space-y-2">
            <div className="bb-label-caps">Experiment Laboratories ({labs.length})</div>
            {labs.map((lab) => (
              <button
                key={lab.lab_id}
                type="button"
                onClick={() => { setActiveLab(lab); setLabParams({ ...(lab.default_params || {}) }); setLabOutput(null); setLabSavedMsg('') }}
                className={`w-full text-left bb-dossier-card p-3 space-y-1 cursor-pointer ${activeLab?.lab_id === lab.lab_id ? 'border-[var(--bb-cobalt)] bg-[var(--bb-surface-elevated)]' : ''}`}
              >
                <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">{lab.domain}</div>
                <div className="font-editorial text-base font-semibold">{lab.title}</div>
                <p className="text-xs text-[var(--bb-ink-muted)]">{lab.description}</p>
              </button>
            ))}
          </div>

          <div className="lg:col-span-2">
            {activeLab && (
              <form onSubmit={handleRunLab} className="bb-dossier-card p-6 space-y-4">
                <div className="flex flex-wrap justify-between items-center gap-2">
                  <div>
                    <div className="bb-label-caps">{activeLab.domain} · {activeLab.simulation_type}</div>
                    <h2 className="font-editorial text-2xl font-semibold">{activeLab.title}</h2>
                  </div>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {(activeLab.controls || []).map((ctrl) => (
                    <label key={ctrl.key} className="block text-xs space-y-1">
                      <span className="font-medium text-[var(--bb-ink-muted)]">{ctrl.label}</span>
                      {ctrl.type === 'select' ? (
                        <select
                          value={labParams[ctrl.key] ?? ''}
                          onChange={(e) => setLabParams((p) => ({ ...p, [ctrl.key]: e.target.value }))}
                          className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data text-xs"
                        >
                          {(ctrl.options || []).map((opt) => <option key={String(opt)} value={opt}>{String(opt)}</option>)}
                        </select>
                      ) : (
                        <input
                          type={ctrl.type === 'number' ? 'number' : 'text'}
                          min={ctrl.min}
                          max={ctrl.max}
                          step={ctrl.step}
                          value={labParams[ctrl.key] ?? ''}
                          onChange={(e) => setLabParams((p) => ({ ...p, [ctrl.key]: e.target.value }))}
                          className="w-full rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-2.5 py-1.5 font-data text-xs"
                        />
                      )}
                    </label>
                  ))}
                </div>
                <div className="flex flex-wrap gap-2">
                  <button type="submit" className="bb-btn-cobalt px-4 py-2 text-xs font-medium cursor-pointer">Run Simulation</button>
                  <button type="button" onClick={handleSaveLab} className="bb-btn-titanium px-3 py-2 text-xs cursor-pointer">Save Experiment</button>
                  <button type="button" onClick={handleResetLab} className="bb-btn-titanium px-3 py-2 text-xs cursor-pointer">Reset Parameters</button>
                </div>
                {labSavedMsg && <div className="font-data text-xs text-[var(--bb-cobalt-text)]">{labSavedMsg}</div>}
                {labOutput && (
                  <div className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] p-4 space-y-2 text-xs">
                    <div className="font-semibold">{labOutput.explanation}</div>
                    <pre className="font-data text-[11px] overflow-x-auto">{JSON.stringify(labOutput.outputs, null, 2)}</pre>
                  </div>
                )}
                <LabInstrumentPanel lab={activeLab} params={labParams} output={labOutput} />
              </form>
            )}
          </div>
        </div>
      )}

      <TiltGlowCard className="rounded-[16px]">
        <div className="flex items-center justify-between px-1 pb-2">
          <span className="font-data text-[11px] text-[var(--bb-ink-muted)]">Interactive DSA Trace &amp; Round Progress</span>
          <AnimatedProgressRing value={roundIdx + 1} max={Math.max(1, activeGame?.rounds?.length || 1)} label="Round progress" />
        </div>
        <DsaTraceVisualizer />
      </TiltGlowCard>
    </div>
  )
}
