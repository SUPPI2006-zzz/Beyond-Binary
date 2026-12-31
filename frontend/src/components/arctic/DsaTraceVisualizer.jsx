import { useEffect, useMemo, useState } from 'react'
import { Pause, Play, RotateCcw, SkipBack, SkipForward } from 'lucide-react'

const ALGO_SPECS = {
  bubble_sort: {
    label: 'Bubble Sort',
    time: 'O(n²) worst / O(n) best',
    space: 'O(1)',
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
  selection_sort: {
    label: 'Selection Sort',
    time: 'O(n²)',
    space: 'O(1)',
    buildTrace: () => {
      const arr = [34, 15, 28, 9, 21]
      const steps = [{ arr: [...arr], compare: [], swapped: false, note: 'Initial array [34, 15, 28, 9, 21]' }]
      for (let i = 0; i < arr.length - 1; i++) {
        let minIdx = i
        for (let j = i + 1; j < arr.length; j++) {
          steps.push({ arr: [...arr], compare: [minIdx, j], swapped: false, note: `Scan min=${arr[minIdx]} vs ${arr[j]}` })
          if (arr[j] < arr[minIdx]) minIdx = j
        }
        if (minIdx !== i) {
          ;[arr[i], arr[minIdx]] = [arr[minIdx], arr[i]]
          steps.push({ arr: [...arr], compare: [i, minIdx], swapped: true, note: `Place min at index ${i} -> [${arr.join(', ')}]` })
        }
      }
      return steps
    },
  },
  insertion_sort: {
    label: 'Insertion Sort',
    time: 'O(n²) worst / O(n) nearly sorted',
    space: 'O(1)',
    buildTrace: () => {
      const arr = [22, 11, 31, 8, 17]
      const steps = [{ arr: [...arr], compare: [0], swapped: false, note: 'Start with prefix [22]' }]
      for (let i = 1; i < arr.length; i++) {
        const key = arr[i]
        let j = i - 1
        while (j >= 0 && arr[j] > key) {
          arr[j + 1] = arr[j]
          steps.push({ arr: [...arr], compare: [j, j + 1], swapped: true, note: `Shift ${arr[j]} right for key=${key}` })
          j--
        }
        arr[j + 1] = key
        steps.push({ arr: [...arr], compare: [j + 1], swapped: true, note: `Insert ${key} at index ${j + 1}` })
      }
      return steps
    },
  },
  merge_sort: {
    label: 'Merge Sort',
    time: 'O(n log n)',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [38, 27, 43, 3, 9, 82], compare: [0, 1, 2], swapped: false, note: 'Divide left [38, 27, 43] and right [3, 9, 82]' },
      { arr: [27, 38, 43, 3, 9, 82], compare: [0, 1], swapped: true, note: 'Merge sorted left half [27, 38, 43]' },
      { arr: [27, 38, 43, 3, 9, 82], compare: [3, 4, 5], swapped: false, note: 'Right half already sorted [3, 9, 82]' },
      { arr: [3, 9, 27, 38, 43, 82], compare: [0, 1, 2, 3, 4, 5], swapped: true, note: 'Two-pointer merge -> [3, 9, 27, 38, 43, 82]' },
    ],
  },
  quick_sort: {
    label: 'Quick Sort',
    time: 'O(n log n) avg / O(n²) worst',
    space: 'O(log n) stack',
    buildTrace: () => [
      { arr: [19, 7, 25, 12, 14], compare: [4], swapped: false, note: 'Choose pivot = 14 (last element)' },
      { arr: [7, 12, 14, 19, 25], compare: [2], swapped: true, note: 'Partition around 14 -> [7, 12] | 14 | [19, 25]' },
      { arr: [7, 12, 14, 19, 25], compare: [0, 1], swapped: false, note: 'Left partition [7, 12] sorted; right [19, 25] sorted' },
    ],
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
        steps.push({ arr, compare: [mid], swapped: false, note: `lo=${lo}, hi=${hi}, mid=${mid} (val=${arr[mid]}, target=${target})` })
        if (arr[mid] === target) {
          steps.push({ arr, compare: [mid], swapped: true, note: `Found ${target} at index ${mid}` })
          break
        }
        if (arr[mid] < target) lo = mid + 1
        else hi = mid - 1
      }
      return steps
    },
  },
  arrays_linked_list: {
    label: 'Arrays & Linked Lists',
    time: 'Array O(1) index / List O(1) head insert',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [10, 20, 30, 40], compare: [0], swapped: false, note: 'Head -> 10 -> 20 -> 30 -> 40 -> null' },
      { arr: [10, 20, 25, 30, 40], compare: [2], swapped: true, note: 'Rewire node 20.next -> 25 -> 30 (O(1) after pointer found)' },
      { arr: [10, 20, 25, 30, 40], compare: [4], swapped: false, note: 'Traverse to tail node 40' },
    ],
  },
  stack_queue: {
    label: 'Stacks & Queues',
    time: 'O(1) push/pop/enqueue/dequeue',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [12], compare: [0], swapped: true, note: 'Push/Enqueue 12 -> [12]' },
      { arr: [12, 24], compare: [1], swapped: true, note: 'Push/Enqueue 24 -> [12, 24]' },
      { arr: [12, 24, 36], compare: [2], swapped: true, note: 'Push/Enqueue 36 -> [12, 24, 36]' },
      { arr: [12, 24], compare: [1], swapped: false, note: 'Stack Pop removes 36 (LIFO) | Queue Dequeue removes 12 (FIFO)' },
    ],
  },
  trees_bst: {
    label: 'Trees & BST',
    time: 'O(h) search/insert (O(log n) balanced)',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [50, 30, 70, 20, 40], compare: [0], swapped: false, note: 'Root = 50; search/insert key = 35' },
      { arr: [50, 30, 70, 20, 40], compare: [1], swapped: false, note: '35 < 50 -> go left to 30' },
      { arr: [50, 30, 70, 20, 40], compare: [4], swapped: false, note: '35 > 30 -> go right to 40' },
      { arr: [50, 30, 70, 20, 40, 35], compare: [5], swapped: true, note: '35 < 40 -> attach 35 as left child of 40' },
    ],
  },
  heaps_pq: {
    label: 'Heaps & Priority Queue',
    time: 'O(log n) push/pop, O(1) peek',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [10, 18, 22, 30, 5], compare: [4], swapped: false, note: 'Insert 5 at leaf index 4; parent index 1 has 18' },
      { arr: [10, 5, 22, 30, 18], compare: [1, 4], swapped: true, note: 'Sift-up: swap 5 and 18' },
      { arr: [5, 10, 22, 30, 18], compare: [0, 1], swapped: true, note: 'Sift-up: swap 5 and 10 -> min-heap invariant restored' },
    ],
  },
  hash_table: {
    label: 'Hash Tables (Probing)',
    time: 'O(1) expected lookup/insert',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [0, 14, 0, 27, 0], compare: [1], swapped: false, note: 'hash(21) % 5 = 1 -> slot 1 occupied by 14 (collision)' },
      { arr: [0, 14, 21, 27, 0], compare: [2], swapped: true, note: 'Linear probe (1+1)%5 = 2 -> empty! Store 21 at slot 2' },
    ],
  },
  graph_bfs: {
    label: 'Graph BFS',
    time: 'O(V + E)',
    space: 'O(V)',
    buildTrace: () => [
      { arr: [1, 0, 0, 0, 0], compare: [0], swapped: true, note: 'Visit S01, enqueue [S02, S03]' },
      { arr: [1, 1, 0, 0, 0], compare: [1], swapped: true, note: 'Dequeue S02, enqueue [S04]' },
      { arr: [1, 1, 1, 0, 0], compare: [2], swapped: true, note: 'Dequeue S03, enqueue [S05]' },
      { arr: [1, 1, 1, 1, 1], compare: [3, 4], swapped: true, note: 'Visit S04 & S05 -> BFS level order complete' },
    ],
  },
  graph_dfs: {
    label: 'Graph DFS',
    time: 'O(V + E)',
    space: 'O(V) recursion stack',
    buildTrace: () => [
      { arr: [1, 0, 0, 0, 0], compare: [0], swapped: true, note: 'Push S01 onto stack, visit S01' },
      { arr: [1, 1, 0, 0, 0], compare: [1], swapped: true, note: 'Dive deep to neighbor S02' },
      { arr: [1, 1, 0, 1, 0], compare: [3], swapped: true, note: 'Dive deep to S04 (leaf) -> backtrack to S01' },
      { arr: [1, 1, 1, 1, 1], compare: [2, 4], swapped: true, note: 'Explore branch S03 -> S05 -> DFS complete' },
    ],
  },
  recursion_backtracking: {
    label: 'Recursion & Backtracking',
    time: 'O(2^n) / O(n!) state space',
    space: 'O(n) call stack',
    buildTrace: () => [
      { arr: [1, 0, 0], compare: [0], swapped: true, note: 'Choose item 0 -> recurse depth=1' },
      { arr: [1, 1, 0], compare: [1], swapped: true, note: 'Constraint violated at depth=2 -> prune & backtrack' },
      { arr: [1, 0, 1], compare: [2], swapped: true, note: 'Undo choice 1, try item 2 -> valid solution [1, 0, 1]' },
    ],
  },
  greedy: {
    label: 'Greedy Scheduling',
    time: 'O(n log n) sort + O(n) scan',
    space: 'O(1)',
    buildTrace: () => [
      { arr: [2, 5, 6, 8], compare: [0], swapped: true, note: 'Sort tasks by earliest finish time: [2, 5, 6, 8]' },
      { arr: [2, 5, 6, 8], compare: [0, 1], swapped: true, note: 'Pick task ending at 2; task ending at 5 overlaps -> skip' },
      { arr: [2, 5, 6, 8], compare: [2, 3], swapped: true, note: 'Pick compatible task ending at 6, then 8 -> optimal 3 tasks' },
    ],
  },
  dp_fib: {
    label: 'Dynamic Programming',
    time: 'O(n)',
    space: 'O(n)',
    buildTrace: () => [
      { arr: [0, 1, 0, 0, 0, 0], compare: [0, 1], swapped: true, note: 'Base cases dp[0]=0, dp[1]=1' },
      { arr: [0, 1, 1, 0, 0, 0], compare: [2], swapped: true, note: 'dp[2] = dp[1] + dp[0] = 1' },
      { arr: [0, 1, 1, 2, 0, 0], compare: [3], swapped: true, note: 'dp[3] = dp[2] + dp[1] = 2' },
      { arr: [0, 1, 1, 2, 3, 5], compare: [4, 5], swapped: true, note: 'dp[4]=3, dp[5]=5' },
    ],
  },
}

/** Interactive DSA Execution Trace Visualizer covering 16 algorithms & data structures. */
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
          <div className="bb-label-caps">Phase 7.5B · Real Algorithm Execution Trace (16 Topics)</div>
          <h2 className="font-editorial text-xl font-bold text-[var(--bb-ink)]">{spec.label}</h2>
        </div>
        <select
          aria-label="Select DSA Visualization"
          value={algoKey}
          onChange={(e) => selectAlgo(e.target.value)}
          className="rounded border border-[var(--bb-border-strong)] bg-[var(--bb-surface-elevated)] px-3 py-1.5 font-data text-xs"
        >
          {Object.entries(ALGO_SPECS).map(([k, v]) => (
            <option key={k} value={k}>
              {v.label}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {['bubble_sort', 'selection_sort', 'insertion_sort', 'merge_sort', 'quick_sort', 'binary_search', 'graph_bfs', 'graph_dfs', 'heaps_pq', 'dp_fib'].map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => selectAlgo(k)}
            className={`px-2 py-1 text-[11px] rounded cursor-pointer ${algoKey === k ? 'bb-btn-cobalt' : 'bb-btn-titanium'}`}
          >
            {ALGO_SPECS[k].label}
          </button>
        ))}
      </div>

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
