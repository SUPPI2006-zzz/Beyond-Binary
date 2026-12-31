import { useEffect, useMemo, useState } from 'react'
import { Pause, Play, RotateCcw, SkipBack, SkipForward } from 'lucide-react'

const ALGO_SPECS = {
  bubble_sort: {
    label: 'Sorting (Bubble Trace)',
    time: 'O(n²) worst / O(n) best',
    space: 'O(1) auxiliary',
    buildTrace: () => {
      const arr = [29, 12, 44, 18, 7]
      const steps = [{ arr: [...arr], compare: [], swapped: false, note: 'Initial array [29, 12, 44, 18, 7]' }]
      for (let i = 0; i < arr.length; i++) {
        for (let j = 0; j < arr.length - i - 1; j++) {
          steps.push({ arr: [...arr], compare: [j, j + 1], swapped: false, note: `Compare ${arr[j]} and ${arr[j + 1]}` })
          if (arr[j] > arr[j + 1]) {
            ;[arr[j], arr[j + 1]] = [arr[j + 1], arr[j]]
            steps.push({ arr: [...arr], compare: [j, j + 1], swapped: true, note: `Swap -> [${arr.join(', ')}]` })
          }
        }
      }
      steps.push({ arr: [...arr], compare: [], swapped: false, note: `Sorted: [${arr.join(', ')}]` })
      return steps
    },
  },
  binary_search: {
    label: 'Binary Search',
    time: 'O(log n)',
    space: 'O(1)',
    buildTrace: () => {
      const arr = [5, 11, 18, 24, 33, 47, 59]
      const target = 33
      const steps = []
      let lo = 0
      let hi = arr.length - 1
      while (lo <= hi) {
        const mid = Math.floor((lo + hi) / 2)
        steps.push({ arr, compare: [mid], range: [lo, hi], swapped: false, note: `lo=${lo}, hi=${hi}, mid=${mid} (val=${arr[mid]}, target=${target})` })
        if (arr[mid] === target) {
          steps.push({ arr, compare: [mid], range: [mid, mid], swapped: true, note: `Found ${target} at index ${mid}` })
          break
        }
        if (arr[mid] < target) lo = mid + 1
        else hi = mid - 1
      }
      return steps
    },
  },
  graph_bfs: {
    label: 'Graph BFS Traversal',
    time: 'O(V + E)',
    space: 'O(V)',
    buildTrace: () => [
      { arr: [1, 0, 0, 0, 0], compare: [0], swapped: true, note: 'Visit Node S01, enqueue [S02, S03]' },
      { arr: [1, 1, 0, 0, 0], compare: [1], swapped: true, note: 'Dequeue S02, visit & enqueue [S04]' },
      { arr: [1, 1, 1, 0, 0], compare: [2], swapped: true, note: 'Dequeue S03, visit & enqueue [S05]' },
      { arr: [1, 1, 1, 1, 0], compare: [3], swapped: true, note: 'Dequeue S04, leaf reached' },
      { arr: [1, 1, 1, 1, 1], compare: [4], swapped: true, note: 'Dequeue S05, BFS complete' },
    ],
  },
  dp_fib: {
    label: 'Dynamic Programming (Memo)',
    time: 'O(n)',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [0, 1, 0, 0, 0, 0], compare: [0, 1], swapped: true, note: 'Base cases dp[0]=0, dp[1]=1' },
      { arr: [0, 1, 1, 0, 0, 0], compare: [2], swapped: true, note: 'dp[2] = dp[1] + dp[0] = 1' },
      { arr: [0, 1, 1, 2, 0, 0], compare: [3], swapped: true, note: 'dp[3] = dp[2] + dp[1] = 2' },
      { arr: [0, 1, 1, 2, 3, 0], compare: [4], swapped: true, note: 'dp[4] = dp[3] + dp[2] = 3' },
      { arr: [0, 1, 1, 2, 3, 5], compare: [5], swapped: true, note: 'dp[5] = dp[4] + dp[3] = 5' },
    ],
  },
}

/** Interactive DSA Execution Trace Visualizer with Play/Pause, Step Forward/Back, Speed, and Big-O info. */
export function DsaTraceVisualizer() {
  const [algoKey, setAlgoKey] = useState('bubble_sort')
  const [stepIdx, setStepIdx] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speedMs, setSpeedMs] = useState(650)

  const spec = ALGO_SPECS[algoKey]
  const trace = useMemo(() => spec.buildTrace(), [spec])
  const current = trace[Math.min(stepIdx, trace.length - 1)]
  const maxVal = Math.max(1, ...current.arr)

  useEffect(() => {
    if (!playing) return
    const id = window.setInterval(() => {
      setStepIdx((prev) => {
        if (prev >= trace.length - 1) {
          setPlaying(false)
          return prev
        }
        return prev + 1
      })
    }, speedMs)
    return () => window.clearInterval(id)
  }, [playing, speedMs, trace.length])

  const selectAlgo = (k) => {
    setPlaying(false)
    setAlgoKey(k)
    setStepIdx(0)
  }

  return (
    <section className="bb-dossier-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="bb-label-caps">Phase 7.5 · Real Algorithm Execution Trace</div>
          <h2 className="font-editorial text-xl font-bold text-[var(--bb-ink)]">{spec.label}</h2>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(ALGO_SPECS).map(([k, v]) => (
            <button
              key={k}
              type="button"
              onClick={() => selectAlgo(k)}
              className={`px-2.5 py-1 text-xs rounded cursor-pointer ${algoKey === k ? 'bb-btn-cobalt' : 'bb-btn-titanium'}`}
            >
              {v.label.split(' ')[0]}
            </button>
          ))}
        </div>
      </div>

      {/* Bar / Node State Trace */}
      <div className="flex items-end justify-center gap-2 h-36 rounded-[12px] border border-[var(--bb-border)] bg-[var(--bb-surface-elevated)] p-4">
        {current.arr.map((val, idx) => {
          const active = current.compare?.includes(idx)
          return (
            <div key={idx} className="flex flex-col items-center gap-1 flex-1 max-w-[56px]">
              <div
                style={{ height: `${Math.max(18, Math.round((val / maxVal) * 86))}px` }}
                className={`w-full rounded-t transition-all duration-200 flex items-end justify-center pb-1 font-data text-[11px] font-semibold ${
                  active
                    ? current.swapped
                      ? 'bg-[var(--bb-emerald)] text-white'
                      : 'bg-[var(--bb-cobalt)] text-[var(--bb-cobalt-ink)]'
                    : 'bg-[var(--bb-surface-muted)] text-[var(--bb-ink)]'
                }`}
              >
                {val}
              </div>
              <span className="font-data text-[10px] text-[var(--bb-ink-subtle)]">[{idx}]</span>
            </div>
          )
        })}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="font-data text-xs text-[var(--bb-ink)]">{current.note}</div>
        <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">
          Time: <strong>{spec.time}</strong> · Space: <strong>{spec.space}</strong>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 pt-1 border-t border-[var(--bb-border)]">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            aria-label="Step Backward"
            disabled={stepIdx === 0}
            onClick={() => {
              setPlaying(false)
              setStepIdx((p) => Math.max(0, p - 1))
            }}
            className="bb-btn-titanium p-1.5 disabled:opacity-40 cursor-pointer"
          >
            <SkipBack className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setPlaying((p) => !p)}
            className="bb-btn-cobalt inline-flex items-center gap-1 px-3 py-1 text-xs cursor-pointer"
          >
            {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
            {playing ? 'Pause' : 'Play Trace'}
          </button>
          <button
            type="button"
            aria-label="Step Forward"
            disabled={stepIdx >= trace.length - 1}
            onClick={() => {
              setPlaying(false)
              setStepIdx((p) => Math.min(trace.length - 1, p + 1))
            }}
            className="bb-btn-titanium p-1.5 disabled:opacity-40 cursor-pointer"
          >
            <SkipForward className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            aria-label="Restart Trace"
            onClick={() => {
              setPlaying(false)
              setStepIdx(0)
            }}
            className="bb-btn-titanium p-1.5 cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>
        <div className="flex items-center gap-2 font-data text-[11px] text-[var(--bb-ink-muted)]">
          <span>Step {stepIdx + 1}/{trace.length}</span>
          <select
            aria-label="Trace speed"
            value={speedMs}
            onChange={(e) => setSpeedMs(Number(e.target.value))}
            className="rounded border border-[var(--bb-border)] bg-[var(--bb-surface)] px-2 py-0.5 text-xs"
          >
            <option value={1000}>0.5x</option>
            <option value={650}>1x</option>
            <option value={300}>2x</option>
          </select>
        </div>
      </div>
    </section>
  )
}
