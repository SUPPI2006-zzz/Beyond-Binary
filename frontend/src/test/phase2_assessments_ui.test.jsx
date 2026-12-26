import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import AssessmentPage from '../pages/AssessmentPage'
import AdminPage from '../pages/AdminPage'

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

describe('Phase 2 Adaptive Assessment, Playground & Reviewer Calibration UI', () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/assessments/coding-problems')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  languages: { python: { label: 'Python 3' }, sql: { label: 'SQL' } },
                  problems: [
                    {
                      problem_id: 'PROB-PY-EVEN',
                      title: 'Sum Even Values Safely',
                      language: 'python',
                      skill_id: 'S01',
                      description: 'Sum even integers cleanly.',
                      sample_input: '[1,2,4]',
                      sample_output: '6',
                      starter_code: 'def total_even(nums): return 0',
                    },
                  ],
                },
              })
            ),
        })
      }
      if (u.includes('/innovations/accessibility/')) {
        return Promise.resolve({
          ok: true,
          text: () => Promise.resolve(JSON.stringify({ data: { time_multiplier: 1.5, screen_reader_mode: true } })),
        })
      }
      if (u.includes('/innovations/reviewer-calibration')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  standardized_rubric: { 0: 'None', 4: 'Deep' },
                  reviewers: [{ reviewer_id: 'REV-A', probes_evaluated: 2, mean_absolute_error: 0.5, reliability_score: 87.5, calibration_status: 'calibrated' }],
                  inter_rater_agreement_pct: 100.0,
                  discrepancies: [],
                  available_anchor_probes: [{ probe_id: 'FP01', probe_set: 'en', answer_text: 'Sample', reference_response: 'Ref' }],
                  total_calibrations: 2,
                },
              })
            ),
        })
      }
      if (u.includes('/admin/')) {
        return Promise.resolve({
          ok: false,
          status: 401,
          text: () => Promise.resolve(JSON.stringify({ error: { message: 'Authentication required.' } })),
        })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })
  })

  it('renders AssessmentPage with Accessibility Engine, Variant Seed & Coding Playground', async () => {
    wrap(<AssessmentPage />)
    await waitFor(() => {
      expect(screen.getByText(/Timer 1.5x/i)).toBeInTheDocument()
      expect(screen.getByText(/Static Code, SQL & Complexity Inspector/i)).toBeInTheDocument()
    })
    expect(screen.getByLabelText(/Variant seed/i)).toBeInTheDocument()
    expect(screen.getByText(/Opt-in to session focus telemetry/i)).toBeInTheDocument()
  })

  it('renders AdminPage Reviewer Calibration Dashboard cleanly alongside CEO MFA gate', async () => {
    wrap(<AdminPage />)
    await waitFor(() => {
      expect(screen.getByText(/Reviewer Calibration Dashboard/i)).toBeInTheDocument()
      expect(screen.getByText(/Agreement: 100%/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/Administrator Access Denied/i)).toBeInTheDocument()
  })
})
