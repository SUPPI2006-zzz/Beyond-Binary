import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import ProofGraphPage from '../pages/ProofGraphPage'
import JourneyHubPage from '../pages/JourneyHubPage'
import InterviewPage from '../pages/InterviewPage'
import PlacementPage from '../pages/PlacementPage'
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

function mockApiPayload(url) {
  if (url.includes('/innovations/proof-graph')) {
    return {
      data: {
        topological_unlock_order: ['S01'],
        nodes: [],
        blockers: [],
        freshness_queue: [],
        summary: {
          total_focus_skills: 1,
          verified_skills_count: 1,
          unverified_claims_count: 0,
          receipts_count: 1,
          overall_freshness: 0.95,
        },
      },
    }
  }
  if (url.includes('/journey/') && url.includes('/next-action')) {
    return { data: { recommended_actions: [] } }
  }
  if (url.includes('/journey/') && url.includes('/progress')) {
    return { data: { completed_count: 0, total_modules: 0, modules: [] } }
  }
  if (url.includes('/claims/classified/')) {
    return { data: { claims: [], artifacts: [] } }
  }
  if (url.includes('/engagement/L')) {
    return { data: { xp: 0, current_streak_days: 0, league: 'bronze' } }
  }
  if (url.includes('/placement/dashboard')) {
    return {
      data: {
        cohort_analytics: {
          consenting_students_count: 0,
          non_consenting_excluded_count: 5,
          average_confirmed_readiness_pct: 0,
        },
        skill_heatmap: [],
        student_records: [],
      },
    }
  }
  if (url.includes('/placement/consent/')) {
    return { data: { learner_id: 'L050', consent_granted: false } }
  }
  if (url.includes('/innovations/accessibility/')) {
    return {
      data: {
        time_multiplier: 1.0,
        dyslexia_font: false,
        high_contrast: false,
        screen_reader_mode: false,
        text_first_no_audio: true,
        reduced_cognitive_load: false,
        preferred_language: 'en',
      },
    }
  }
  if (url.includes('/interviews/history/')) {
    return { data: { learner_id: 'L050', completed_sessions: 0, total_sessions: 0, latest_improvement_delta: null, repeated_mistakes: [], sessions: [] } }
  }
  if (url.includes('/integrity/identity-check/')) {
    return { data: { status: 'not_enrolled', consent_granted: false } }
  }
  return { data: [] }
}

describe('Beyond Binary 2.0 Frontend Pages', () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn((url) =>
      Promise.resolve({
        ok: true,
        text: () => Promise.resolve(JSON.stringify(mockApiPayload(String(url)))),
      })
    )
  })

  it('renders Proof Graph & Readiness Simulator page cleanly', async () => {
    wrap(<ProofGraphPage />)
    await waitFor(() => {
      expect(screen.getByText(/Topological Proof DAG/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/Proof Graph & Readiness Simulator/i)).toBeInTheDocument()
  })

  it('renders Journey Hub with XP vs Skill Evidence guardrail', async () => {
    wrap(<JourneyHubPage />)
    await waitFor(() => {
      expect(screen.getByText(/Your Consistency/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/XP & streaks NEVER count as verified skill evidence/i)).toBeInTheDocument()
  })

  it('renders Multilingual AI Interview page', async () => {
    wrap(<InterviewPage />)
    await waitFor(() => {
      expect(screen.getByText(/Interview History & Measurable Improvement/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/Evidence-Anchored AI Interview/i)).toBeInTheDocument()
  })

  it('renders Placement Officer Dashboard with consent notice', async () => {
    wrap(<PlacementPage />)
    await waitFor(() => {
      expect(screen.getByText(/Non-Consenting Excluded/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/Campus Readiness & Drives/i)).toBeInTheDocument()
  })

  it('renders Privacy & Accessibility Engine page', async () => {
    wrap(<PrivacyPage />)
    await waitFor(() => {
      expect(screen.getByText(/not_enrolled/i)).toBeInTheDocument()
    })
    expect(screen.getByText(/Accessibility-First Assessment Engine/i)).toBeInTheDocument()
  })
})
