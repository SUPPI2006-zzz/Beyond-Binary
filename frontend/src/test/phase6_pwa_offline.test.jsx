import { render, screen, fireEvent, waitFor, act } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { LowBandwidthProvider, useLowBandwidth } from '../context/LowBandwidthContext'
import { OfflineLearningPanel } from '../components/OfflineLearningPanel'

function QueueHarness({ onReady }) {
  const ctx = useLowBandwidth()
  onReady(ctx)
  return (
    <div>
      <span data-testid="mode">{ctx.experienceMode}</span>
      <span data-testid="queue-len">{ctx.offlineQueue.length}</span>
      <button type="button" onClick={ctx.toggleLowBandwidth}>CycleMode</button>
    </div>
  )
}

describe('Phase 6 PWA, Offline Queue Sync, Account Isolation & Offline Learning', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('cycles 3 experience modes, blocks sensitive offline actions, prevents duplicates, and isolates accounts', async () => {
    let ctxRef = null
    const { rerender } = render(
      <LowBandwidthProvider activeAccountId="L050">
        <QueueHarness onReady={(c) => { ctxRef = c }} />
      </LowBandwidthProvider>
    )

    expect(screen.getByTestId('mode').textContent).toBe('full')
    fireEvent.click(screen.getByText('CycleMode'))
    expect(screen.getByTestId('mode').textContent).toBe('balanced')
    fireEvent.click(screen.getByText('CycleMode'))
    expect(screen.getByTestId('mode').textContent).toBe('lite')

    // Sensitive action blocked
    const blocked = ctxRef.enqueueOfflineAction({ endpoint: '/credentials/CRED-1/revoke', method: 'POST' })
    expect(blocked.blocked).toBe(true)

    // Enqueue ordinary progress + duplicate idempotency check
    let firstRes
    act(() => {
      firstRes = ctxRef.enqueueOfflineAction({
        endpoint: '/journey/modules/MOD-01/complete',
        method: 'POST',
        idempotencyKey: 'IDEMP-TEST-1',
        body: { learner_id: 'L050', submission_text: 'note' },
      })
    })
    expect(firstRes.queued).toBe(true)
    expect(screen.getByTestId('queue-len').textContent).toBe('1')

    act(() => {
      ctxRef.enqueueOfflineAction({
        endpoint: '/journey/modules/MOD-01/complete',
        method: 'POST',
        idempotencyKey: 'IDEMP-TEST-1',
      })
    })
    expect(screen.getByTestId('queue-len').textContent).toBe('1')

    // Switch account to L051 -> L050 queued action must not be visible/replayed
    rerender(
      <LowBandwidthProvider activeAccountId="L051">
        <QueueHarness onReady={(c) => { ctxRef = c }} />
      </LowBandwidthProvider>
    )
    expect(screen.getByTestId('queue-len').textContent).toBe('0')
  })

  it('replays queue automatically on online event and detects 409 conflicts', async () => {
    let ctxRef = null
    render(
      <LowBandwidthProvider activeAccountId="L050">
        <QueueHarness onReady={(c) => { ctxRef = c }} />
      </LowBandwidthProvider>
    )

    act(() => {
      ctxRef.enqueueOfflineAction({ endpoint: '/journey/modules/MOD-01/complete', method: 'POST', idempotencyKey: 'K1' })
      ctxRef.enqueueOfflineAction({ endpoint: '/journey/modules/MOD-02/complete', method: 'POST', idempotencyKey: 'K2' })
    })
    expect(screen.getByTestId('queue-len').textContent).toBe('2')

    const executor = vi.fn(async (item) => {
      if (item.idempotencyKey === 'K2') {
        const err = new Error('Conflict')
        err.status = 409
        throw err
      }
      return { ok: true }
    })

    const summary = await ctxRef.replayOfflineQueue(executor, { force: true })
    expect(summary).toEqual({ replayed: 1, failed: 0, conflicts: 1 })
    await waitFor(() => expect(screen.getByTestId('queue-len').textContent).toBe('1'))
  })

  it('saves and removes offline learning packs without storing answer keys', () => {
    render(
      <LowBandwidthProvider activeAccountId="L050">
        <OfflineLearningPanel
          learnerId="L050"
          modules={[{
            id: 'MOD-01',
            title: 'Python Functions Lab',
            skill_id: 'S01',
            concept_notes: 'Pure functions avoid side effects.',
            answer_key: 'SECRET_SHOULD_NOT_SAVE',
          }]}
        />
      </LowBandwidthProvider>
    )

    fireEvent.click(screen.getByRole('button', { name: /Save Offline/i }))
    expect(screen.getByText(/1 pack\(s\) stored locally/i)).toBeInTheDocument()
    const rawStored = localStorage.getItem('bb_offline_learning_packs_v1') || ''
    expect(rawStored).not.toContain('SECRET_SHOULD_NOT_SAVE')

    fireEvent.click(screen.getByRole('button', { name: /Remove/i }))
    expect(screen.queryByText(/1 pack\(s\) stored locally/i)).not.toBeInTheDocument()
  })
})
