import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import JourneyHubPage from '../pages/JourneyHubPage'
import LearnerPage from '../pages/LearnerPage'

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

describe('Phase 1 Claim-to-Evidence Dashboard & Resume Intelligence UI', () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/resumes/ocr-capabilities')) {
        return Promise.resolve({
          ok: true,
          text: () => Promise.resolve(JSON.stringify({ data: { live_ocr_ready: false, fallback_mode_supported: true } })),
        })
      }
      if (u.includes('/claims/dashboard/')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  claims: [
                    {
                      skill_id: 'S01',
                      skill_name: 'Python',
                      classification: 'unverified_claim',
                      confidence: 0.2,
                      assessed_level: 0,
                      independently_verified: false,
                    },
                  ],
                  artifacts: [
                    {
                      artifact_id: 'ART-1',
                      artifact_type: 'certificate',
                      title: 'Pending Cloud Cert',
                      verification_status: 'pending',
                      verification_mode: 'external_metadata_check',
                      corroboration_score: 0.25,
                      claimed_skills: ['S22'],
                      role_relevance_cosine: 0.42,
                      details: {
                        explainable_decision: 'Uploaded certificate awaits manual verification.',
                        duplicate_detected: false,
                        editable_payload: { title: 'Pending Cloud Cert', issuer: 'OpenCloud', skill_ids: ['S22'] },
                      },
                    },
                  ],
                  outstanding_tasks: [
                    {
                      task_id: 'TASK-CLM-S01',
                      priority: 'high',
                      title: 'Verify Python (S01) beyond self-report',
                      supporting_evidence: 'Extracted from resume excerpt and required by target role J01.',
                      route: '/assessment',
                    },
                  ],
                  freshness: { overall_freshness: 0.92 },
                  receipts_count: 1,
                  active_credentials_count: 1,
                  provenance_graph: {
                    chains: [{ skill_id: 'S01', dfs_nodes: ['RESUME:S01', 'SKILL:S01'] }],
                  },
                },
              })
            ),
        })
      }
      if (u.includes('/claims/project-defence/')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: [
                  {
                    defence_id: 'DEF-1',
                    project_title: 'Attendance SQL API',
                    status: 'completed',
                    receipt_id: 'RCP-123',
                    ai_evaluation: { ai_generated: true, average_score: 3.5 },
                    human_review: null,
                  },
                ],
              })
            ),
        })
      }
      if (u.includes('/skill-gap/analyze')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: { confirmed_readiness: 60, provisional_readiness: 70, requirements_satisfied: 3, total_requirements: 5, skills: [] },
              })
            ),
        })
      }
      if (u.includes('/learners/') && u.includes('/job-matches')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { job_matches: [] } })) })
      }
      if (u.includes('/journey/') && u.includes('/progress')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { completed_count: 0, total_modules: 0, modules: [] } })) })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })
  })

  it('renders JourneyHubPage Unified Claim-to-Evidence Dashboard, Priority Queue & Defence History', async () => {
    wrap(<JourneyHubPage />)
    await waitFor(() => {
      expect(screen.getByText(/Min-Heap Priority Queue/i)).toBeInTheDocument()
      expect(screen.getByText(/Uploaded certificate awaits manual verification/i)).toBeInTheDocument()
      expect(screen.getByText(/Attendance SQL API/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/OCR Fallback Transcript Mode Ready/i)).toBeInTheDocument()
    expect(screen.getByText(/Claim-to-Evidence Graph DFS Provenance/i)).toBeInTheDocument()
  })

  it('renders LearnerPage OCR capability status badge and upload prompt', async () => {
    wrap(<LearnerPage />)
    await waitFor(() => {
      expect(screen.getByText(/OCR Transcript Fallback Mode Ready/i)).toBeInTheDocument()
      expect(screen.getByText(/Upload PDF \/ DOCX \/ TXT \/ Image/i)).toBeInTheDocument()
    })
  })
})
