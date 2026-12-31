import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import GamesPage from '../pages/GamesPage'
import VerifyPage from '../pages/VerifyPage'
import { verifyEd25519InBrowser } from '../utils/ed25519Verify'
import { MotionProvider } from '../context/MotionContext'

function okJson(payload) {
  return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify(payload)) })
}

describe('Phase 5.5B Gap Closure UI & WebCrypto Verification', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('switches between Educational Game Arcade and Experiment Laboratories on GamesPage', async () => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/journey/games/history')) return okJson({ data: [] })
      if (u.includes('/journey/games')) {
        return okJson({
          data: [{
            game_id: 'GAME-GRAPH-EXPLORER',
            title: 'Graph Explorer',
            skill_id: 'S06',
            category: 'Graph Algorithms',
            difficulty: 'intermediate',
            execution_mode: 'deterministic_simulation',
            description: 'Shortest path traversal.',
            recommended_for_gap: true,
            rounds: [{ round_id: 'R1', prompt: 'Enter shortest path', hint: 'A->B->D', starter_code: 'A->B->D' }],
          }],
        })
      }
      if (u.includes('/journey/experiments/LAB-DIGITAL-LOGIC/run')) {
        return okJson({
          data: {
            lab_id: 'LAB-DIGITAL-LOGIC',
            outputs: { sum: 1, carry: 0 },
            explanation: 'Half-Adder: Sum = 1, Carry = 0.',
          },
        })
      }
      if (u.includes('/journey/experiments')) {
        return okJson({
          data: [{
            lab_id: 'LAB-DIGITAL-LOGIC',
            title: 'Digital Logic & Half-Adder Circuit Lab',
            domain: 'Electronics & Digital Logic',
            simulation_type: 'mathematical_deterministic_simulation',
            description: 'Compute Half-Adder outputs.',
            default_params: { a: 1, b: 0, gate: 'HALF_ADDER' },
            controls: [{ key: 'gate', label: 'Circuit Mode', type: 'select', options: ['HALF_ADDER', 'XOR'] }],
          }],
        })
      }
      return okJson({ data: {} })
    })

    render(
      <MemoryRouter>
        <GamesPage />
      </MemoryRouter>
    )

    await waitFor(() => expect(screen.getAllByText(/Graph Explorer/i).length).toBeGreaterThan(0))
    fireEvent.click(screen.getByRole('button', { name: /Experiment Laboratories/i }))
    await waitFor(() => expect(screen.getAllByText(/Digital Logic & Half-Adder Circuit Lab/i).length).toBeGreaterThan(0))
    fireEvent.click(screen.getByRole('button', { name: /Run Simulation/i }))
    await waitFor(() => expect(screen.getByText(/Half-Adder: Sum = 1, Carry = 0/i)).toBeInTheDocument())
  })

  it('renders short verification code and WebCrypto verify control on VerifyPage', async () => {
    globalThis.fetch = vi.fn(() => okJson({
      data: {
        valid: true,
        status: 'valid_and_active',
        signature_valid: true,
        skill_name: 'Python',
        skill_id: 'S01',
        proficiency_level: 3,
        learner_id: 'L050',
        issuer_id: 'ISSUER-BB',
        public_key_id: 'KEY-01',
        evidence_count: 2,
        issued_at: '2026-12-31T00:00:00Z',
        short_verification_code: 'BB-1234ABCD',
        canonical_payload: '{"credential_id":"CRED-1234abcd00000000"}',
        signature: 'AAAA',
      },
    }))

    render(
      <MotionProvider>
        <MemoryRouter initialEntries={['/verify/CRED-1234abcd00000000']}>
          <Routes>
            <Route path="/verify/:credentialId" element={<VerifyPage />} />
          </Routes>
        </MemoryRouter>
      </MotionProvider>
    )

    await waitFor(() => expect(screen.getByText(/BB-1234ABCD/i)).toBeInTheDocument())
    expect(screen.getByRole('button', { name: /Verify Ed25519 in Browser/i })).toBeInTheDocument()

    const fallbackCheck = await verifyEd25519InBrowser({
      canonicalPayload: '{}',
      signatureB64: 'AAAA',
      publicKeyPem: 'INVALID',
    })
    expect(fallbackCheck).toHaveProperty('verified', false)
  })
})
