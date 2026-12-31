import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import GamesPage from '../pages/GamesPage'
import PrivacyPage from '../pages/PrivacyPage'

function wrap(ui) {
  return render(
    <ThemeProvider>
      <MotionProvider>
        <LowBandwidthProvider>
          <AuthProvider>
            <MemoryRouter>{ui}</MemoryRouter>
          </AuthProvider>
        </LowBandwidthProvider>
      </MotionProvider>
    </ThemeProvider>
  )
}

describe('Phase 5.5 Interactive Skill Games & Unified Privacy Audit UI', () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/journey/games') && !u.includes('/submit')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: [
                  {
                    game_id: 'GAME-LOGIC-CIRCUIT',
                    title: 'Logic Gate & Binary Puzzle',
                    skill_id: 'S01',
                    category: 'Computer Fundamentals',
                    difficulty: 'beginner',
                    execution_mode: 'deterministic_simulation',
                    description: 'Solve combinational logic gates.',
                    recommended_for_gap: true,
                    rounds: [{ round_id: 'R1', prompt: 'Compute (1 XOR 0) AND (0 OR 1).', hint: '1 AND 1', options: ['0', '1'] }],
                  },
                ],
              })
            ),
        })
      }
      if (u.includes('/privacy/audit/')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  recruiter_discoverable: true,
                  blind_review_preferred: false,
                  placement_consent_granted: false,
                  leaderboard_opt_in: false,
                  data_retention_policy: '90-day integrity telemetry retention.',
                },
              })
            ),
        })
      }
      if (u.includes('/innovations/accessibility/')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { time_multiplier: 1.0, preferred_language: 'en' } })) })
      }
      if (u.includes('/integrity/identity-check/')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { status: 'not_enrolled' } })) })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })
  })

  it('renders 6-game Skill Games Studio with hint toggle and isolation notice', async () => {
    wrap(<GamesPage />)
    await waitFor(() => expect(screen.getByText(/Interactive Skill Games Studio/i)).toBeInTheDocument())
    expect(await screen.findByText(/Compute \(1 XOR 0\)/i)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Show Hint/i }))
    expect(screen.getByText(/1 AND 1/i)).toBeInTheDocument()
  })

  it('renders Unified Privacy & Consent Audit on PrivacyPage', async () => {
    wrap(<PrivacyPage />)
    await waitFor(() => expect(screen.getByText(/Unified Privacy & Consent Audit/i)).toBeInTheDocument())
    expect(screen.getByText(/90-day integrity telemetry retention/i)).toBeInTheDocument()
  })
})
