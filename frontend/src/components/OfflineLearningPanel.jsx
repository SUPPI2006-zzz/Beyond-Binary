import { Download, RefreshCw, Trash2, WifiOff } from 'lucide-react'
import { useLowBandwidth } from '../context/LowBandwidthContext'

export function OfflineLearningPanel({ learnerId = 'L050', modules = [] }) {
  const {
    isOnline,
    offlineQueue,
    replayOfflineQueue,
    removeQueueItem,
    clearOfflineQueue,
    syncingQueue,
    lastSyncAt,
    offlinePacks,
    saveOfflinePack,
    removeOfflinePack,
    offlineStorageBytes,
  } = useLowBandwidth()

  const downloadModule = (mod) => {
    saveOfflinePack({
      id: mod.id,
      kind: 'learning_module',
      title: mod.title,
      skill_id: mod.skill_id,
      notes: mod.concept_notes || mod.description || '',
      worked_example: mod.worked_example || null,
      practice_prompt: mod.checkpoint?.prompt || null,
    })
  }

  return (
    <section className="bb-dossier-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--bb-border)] pb-3">
        <div>
          <div className="bb-label-caps">Phase 6 · Offline Learning & Sync Queue ({learnerId})</div>
          <h2 className="font-editorial text-xl font-semibold">Offline Packs & Synchronization</h2>
        </div>
        <div className="flex flex-wrap items-center gap-2 font-data text-xs">
          <span className={`px-2 py-0.5 rounded border ${isOnline ? 'border-[var(--bb-lime)]' : 'border-[var(--bb-amber)]'}`}>
            {isOnline ? 'Online' : 'Offline Mode'}
          </span>
          <span className="text-[var(--bb-ink-muted)]">
            Storage: {(offlineStorageBytes / 1024).toFixed(1)} KB
          </span>
          {lastSyncAt && (
            <span className="text-[var(--bb-ink-subtle)]">
              Last sync: {new Date(lastSyncAt).toLocaleTimeString()}
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="space-y-2">
          <div className="bb-label-caps">Downloadable Lessons ({modules.slice(0, 4).length})</div>
          {modules.slice(0, 4).map((m) => {
            const saved = offlinePacks.some((p) => p.id === m.id)
            return (
              <div key={m.id} className="flex items-center justify-between gap-2 rounded border border-[var(--bb-border)] p-2.5 text-xs">
                <div>
                  <div className="font-semibold">{m.title}</div>
                  <div className="font-data text-[10px] text-[var(--bb-ink-subtle)]">{m.skill_id} · Notes & Practice (Keys Excluded)</div>
                </div>
                {saved ? (
                  <button type="button" onClick={() => removeOfflinePack(m.id)} className="bb-btn-titanium px-2 py-1 text-[11px] inline-flex items-center gap-1 cursor-pointer">
                    <Trash2 className="h-3 w-3" aria-hidden="true" /> Remove
                  </button>
                ) : (
                  <button type="button" onClick={() => downloadModule(m)} className="bb-btn-cobalt px-2 py-1 text-[11px] inline-flex items-center gap-1 cursor-pointer">
                    <Download className="h-3 w-3" aria-hidden="true" /> Save Offline
                  </button>
                )}
              </div>
            )
          })}
          {offlinePacks.length > 0 && (
            <div className="font-data text-[11px] text-[var(--bb-ink-muted)]">
              {offlinePacks.length} pack(s) stored locally for offline study.
            </div>
          )}
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <div className="bb-label-caps">Pending Sync Queue ({offlineQueue.length})</div>
            <div className="flex gap-1.5">
              <button
                type="button"
                disabled={syncingQueue || !isOnline || offlineQueue.length === 0}
                onClick={() => void replayOfflineQueue(undefined, { force: true })}
                className="bb-btn-titanium px-2 py-1 text-[11px] inline-flex items-center gap-1 cursor-pointer disabled:opacity-50"
              >
                <RefreshCw className="h-3 w-3" aria-hidden="true" /> {syncingQueue ? 'Syncing…' : 'Sync Now'}
              </button>
              {offlineQueue.length > 0 && (
                <button type="button" onClick={clearOfflineQueue} className="bb-btn-titanium px-2 py-1 text-[11px] cursor-pointer">
                  Clear
                </button>
              )}
            </div>
          </div>
          {offlineQueue.length === 0 ? (
            <div className="rounded border border-[var(--bb-border)] p-3 text-xs text-[var(--bb-ink-muted)] inline-flex items-center gap-2 w-full">
              <WifiOff className="h-3.5 w-3.5" aria-hidden="true" /> No pending offline updates.
            </div>
          ) : (
            <div className="space-y-1.5 max-h-40 overflow-y-auto">
              {offlineQueue.map((item) => (
                <div key={item.id} className="rounded border border-[var(--bb-border)] p-2 text-[11px] font-data flex items-center justify-between gap-2">
                  <div>
                    <div>{item.method || 'POST'} {item.endpoint}</div>
                    <div className="text-[10px] text-[var(--bb-ink-subtle)]">
                      Status: {item.status} {item.lastError ? `· ${item.lastError}` : ''}
                    </div>
                  </div>
                  <button type="button" onClick={() => removeQueueItem(item.id)} className="text-[var(--bb-coral)] underline cursor-pointer">
                    Dismiss
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
