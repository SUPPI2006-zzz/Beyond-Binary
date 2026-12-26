import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import RecruiterPage from '../pages/RecruiterPage'
import LearnerPage from '../pages/LearnerPage'
import PlacementPage from '../pages/PlacementPage'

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

describe('Phase 5 Advanced Recruitment, Learner Inbox & Placement Officer UI', () => {
  beforeEach(() => {
    globalThis.ResizeObserver = class {
      observe() {}
      unobserve() {}
      disconnect() {}
    }
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/recruiters/REC01/dashboard')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  kpis: { active_jobs_count: 2, applications_total: 1, shortlisted_count: 1, upcoming_schedules_count: 1, pending_offers_count: 0 },
                  conversion_rates: { shortlist_rate_pct: 100 },
                  applications: [{ application_id: 'APP-1', posting_title: 'Backend Demo', candidate_id: 'CAND-L050', pipeline_stage: 'shortlisted' }],
                },
              })
            ),
        })
      }
      if (u.includes('/recruitment-inbox')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  applications_count: 1,
                  pending_offers_count: 1,
                  upcoming_interviews_count: 1,
                  applications: [
                    {
                      application_id: 'APP-1',
                      title: 'Junior Python Role',
                      location: 'Hubballi',
                      work_mode: 'hybrid',
                      status: 'submitted',
                      pipeline_stage: 'offer',
                      schedules: [{ schedule_id: 'SCH-1', scheduled_for: '2027-05-01T10:00:00Z', duration_minutes: 30, format: 'text_multilingual', status: 'proposed' }],
                      offer: { offer_id: 'OFR-1', salary_offered: 420000, currency: 'INR', start_date: '2027-06-01', status: 'extended' },
                      messages: [{ message_id: 'MSG-1', sender_role: 'recruiter', body: 'Welcome to final round' }],
                    },
                  ],
                },
              })
            ),
        })
      }
      if (u.includes('/placement/dashboard')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  cohort_analytics: { consenting_students_count: 1, non_consenting_excluded_count: 4, average_confirmed_readiness_pct: 80, verified_credentials_total: 2 },
                  department_analytics: [{ department: 'Computer Science', students_count: 1, average_readiness_pct: 80 }],
                  training_recommendations: ['Prioritize SQL workshops'],
                  student_records: [{ learner_id: 'L050', institution_name: 'HIT', department: 'Computer Science', target_role: 'J01', confirmed_readiness_pct: 80, verified_skills_count: 3 }],
                  skill_heatmap: [],
                },
              })
            ),
        })
      }
      if (u.includes('/placement/consent/')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { learner_id: 'L050', consent_granted: true } })) })
      }
      if (u.includes('/learners/') && u.includes('/skills')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { skills: [] } })) })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })
  })

  it('renders Recruiter Control Centre KPIs & Kanban/Table Pipeline on RecruiterPage', async () => {
    wrap(<RecruiterPage />)
    await waitFor(() => expect(screen.getByText(/Recruitment Pipeline \(1 Applications\)/i)).toBeInTheDocument())
    expect(screen.getByRole('button', { name: /Kanban Pipeline View/i })).toBeInTheDocument()
    expect(screen.getByText(/CAND-L050/i)).toBeInTheDocument()
  })

  it('renders Learner Recruitment Inbox with Interview Confirm & Offer Accept on LearnerPage', async () => {
    wrap(<LearnerPage />)
    await waitFor(() => expect(screen.getByText(/Learner Recruitment Inbox/i)).toBeInTheDocument())
    expect(screen.getByText(/Welcome to final round/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Accept Offer/i })).toBeInTheDocument()
  })

  it('renders Placement Officer department analytics & CSV export on PlacementPage', async () => {
    wrap(<PlacementPage />)
    await waitFor(() => expect(screen.getByText(/Export Consent-Gated CSV/i)).toBeInTheDocument())
    expect(screen.getByText(/Cohort Placement Training Recommendations/i)).toBeInTheDocument()
  })
})
