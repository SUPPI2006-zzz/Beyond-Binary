import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import ProofGraphPage from '../pages/ProofGraphPage'
import PassportPage from '../pages/PassportPage'
import AssistantPage from '../pages/AssistantPage'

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

describe('Phase 4 Original Innovations UI', () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/innovations/proof-graph/')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  topological_unlock_order: ['S01'],
                  nodes: [
                    {
                      id: 'SKILL:S01',
                      node_type: 'skill',
                      skill_id: 'S01',
                      label: 'Python',
                      category: 'Programming',
                      proof_state: 'credentialed',
                      confirmed_level: 3,
                      required_level: 2,
                      receipt_count: 2,
                      corroboration_count: 1,
                      active_credential_count: 1,
                      level_explanation: 'Assigned Level 3 backed by 2 Evidence Receipts.',
                    },
                  ],
                  edges: [],
                  blockers: [],
                  duplicate_or_conflicting_claims: [],
                  provenance_paths: { S01: ['SKILL:S01', 'RCP:RCP-1'] },
                  neighborhoods: { 'SKILL:S01': [{ node_id: 'SKILL:S01', hops: 0 }] },
                  freshness_queue: [
                    { skill_id: 'S01', skill_name: 'Python', estimated_level: 3, freshness_score: 0.94, status: 'fresh', policy_label: 'Language 180d half-life', days_until_reassessment_due: 55, needs_reassessment: false },
                  ],
                  summary: { total_focus_skills: 1, verified_skills_count: 1, unverified_claims_count: 0, receipts_count: 1, overall_freshness: 0.94, conflicts_count: 0 },
                },
              })
            ),
        })
      }
      if (u.includes('/innovations/evidence-receipts/')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: [
                  {
                    receipt_id: 'RCP-111',
                    skill_id: 'S01',
                    source_type: 'assessment',
                    proficiency_level: 3,
                    evidence_hash: 'abc123def456',
                    explanation: 'Verified Python boundary checks',
                    evaluation_source: 'deterministic_plus_ai_rubric',
                    human_review_status: 'human_approved',
                    confidence_interval: { low: 0.72, high: 0.94 },
                  },
                ],
              })
            ),
        })
      }
      if (u.includes('/credentials/')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { verified_credentials: [], skills: [] } })) })
      }
      if (u.includes('/chat/status')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { live_ai_generation_status: 'fallback' } })) })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })
  })

  it('renders interactive Proof Graph 2.0 SVG explorer, Accessible Table toggle & Receipt Compare controls', async () => {
    wrap(<ProofGraphPage />)
    await waitFor(() => expect(screen.getByText(/Selected Node Provenance Inspector/i)).toBeInTheDocument())
    expect(screen.getByRole('button', { name: /Accessible Table View/i })).toBeInTheDocument()
    expect(screen.getByText(/Assigned Level 3 backed by 2 Evidence Receipts/i)).toBeInTheDocument()
    expect(screen.getByText(/RCP-111/i)).toBeInTheDocument()
  })

  it('renders Selective Portable Proof Bundle controls & HTML download on PassportPage', async () => {
    wrap(<PassportPage />)
    await waitFor(() => expect(screen.getByText(/Download Printable HTML Dossier/i)).toBeInTheDocument())
    expect(screen.getByText(/Selective Inclusion Controls/i)).toBeInTheDocument()
  })

  it('renders Binary Evidence Copilot role switcher (Learner, Recruiter, Reviewer) on AssistantPage', async () => {
    wrap(<AssistantPage />)
    await waitFor(() => expect(screen.getByRole('button', { name: /Recruiter Copilot/i })).toBeInTheDocument())
    expect(screen.getByRole('button', { name: /Reviewer Copilot/i })).toBeInTheDocument()
  })
})
