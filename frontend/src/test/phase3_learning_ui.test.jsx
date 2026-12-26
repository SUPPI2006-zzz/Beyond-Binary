import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider } from '../context/AuthContext'
import JourneyHubPage from '../pages/JourneyHubPage'
import InterviewPage from '../pages/InterviewPage'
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

describe('Phase 3 Unified Learning Ecosystem & Multilingual AI Interviews UI', () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/journey/') && u.includes('/planner')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  learner_id: 'L050',
                  adaptive_difficulty_tier: 'intermediate',
                  daily_goal_minutes: 72,
                  overdue_rescheduled_count: 1,
                  resume_activity: { module_id: 'MOD-CF-LAB', title: 'Electronics & Combinational Circuit Logic Lab', status: 'in_progress' },
                  revision_reminders: [],
                  weekly_schedule: [
                    { day: 'Day 1 (Focus)', allocated_minutes: 35, tasks: [{ module_id: 'MOD-CF-LAB', title: 'Electronics & Combinational Circuit Logic Lab', track_id: 'PATH-01', difficulty: 'intermediate', estimated_minutes: 35, reasons: ['Closes S01 gap'] }] },
                  ],
                },
              })
            ),
        })
      }
      if (u.includes('/journey/modules') && !u.includes('/complete')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: [],
                meta: {
                  tracks: [
                    { track_id: 'PATH-01', name: 'Computer Fundamentals' },
                    { track_id: 'PATH-08', name: 'Digital Literacy' },
                  ],
                },
              })
            ),
        })
      }
      if (u.includes('/journey/') && u.includes('/progress')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  completed_count: 1,
                  total_modules: 2,
                  track_summary: [
                    { track_id: 'PATH-01', name: 'Computer Fundamentals', completed: 0, total: 1, pct: 0 },
                    { track_id: 'PATH-08', name: 'Digital Literacy', completed: 1, total: 1, pct: 100 },
                  ],
                  modules: [
                    {
                      module_id: 'MOD-CF-LAB',
                      track_id: 'PATH-01',
                      track_name: 'Computer Fundamentals',
                      skill_id: 'S01',
                      title: 'Electronics & Combinational Circuit Logic Lab',
                      module_type: 'virtual_lab',
                      level: 'intermediate',
                      estimated_minutes: 35,
                      status: 'not_started',
                      score: null,
                      attempts_count: 0,
                      content: {
                        summary: 'Circuit verification lab',
                        objectives: ['Verify Half-Adder outputs'],
                        lab_spec: {
                          lab_type: 'electronics_circuit',
                          execution_mode: 'deterministic_simulation',
                          scenario: 'Half-Adder A=1, B=1',
                          fields: [{ key: 'half_adder_sum', label: 'Half-Adder Sum bit', placeholder: '0' }],
                        },
                      },
                    },
                  ],
                },
              })
            ),
        })
      }
      if (u.includes('/engagement/L050')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  xp: 40,
                  current_streak_days: 2,
                  league: 'bronze',
                  social_features_enabled: true,
                  weekly_challenge: { title: 'Complete 3 activities', completed: 1, target: 3, pct: 33.3 },
                  badges: [{ id: 'first_spark', title: 'First Spark', earned: true }],
                },
              })
            ),
        })
      }
      if (u.includes('/interviews/history/')) {
        return Promise.resolve({
          ok: true,
          text: () =>
            Promise.resolve(
              JSON.stringify({
                data: {
                  learner_id: 'L050',
                  total_sessions: 1,
                  completed_sessions: 1,
                  latest_improvement_delta: 0.5,
                  repeated_mistakes: [{ area: 'Edge case testing', occurrences: 2 }],
                  sessions: [
                    {
                      session_id: 'INT-111111111111',
                      interview_type: 'campus_placement_mock',
                      language: 'en',
                      difficulty: 'intermediate',
                      status: 'completed',
                      turns_count: 3,
                      average_rubric_score: 3.1,
                      receipt_id: 'RCP-ABC',
                      report: {
                        average_rubric_score: 3.1,
                        estimated_proficiency_level: 3,
                        confidence: 0.74,
                        receipt_id: 'RCP-ABC',
                        dimension_scores: { technical_correctness: 3.2, answer_relevance: 3.0, logical_reasoning: 3.1, problem_solving_ability: 3.0, communication_clarity: 3.2 },
                      },
                    },
                  ],
                },
              })
            ),
        })
      }
      if (u.includes('/chat/status')) {
        return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: { live_ai_generation_status: 'fallback' } })) })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })
  })

  it('renders Adaptive Weekly Planner, 13-Track filter & Virtual Lab modal on JourneyHubPage', async () => {
    wrap(<JourneyHubPage />)
    await waitFor(() => expect(screen.getByText(/Adaptive Weekly Learning Planner/i)).toBeInTheDocument())
    expect(screen.getByText(/13 Learning Tracks, Virtual Labs & Checkpoints/i)).toBeInTheDocument()
    expect(screen.getByText(/First Spark/i)).toBeInTheDocument()

    const openBtn = await screen.findByRole('button', { name: /Open Virtual Lab/i })
    fireEvent.click(openBtn)
    expect(await screen.findByText(/No Host Execution/i)).toBeInTheDocument()
    expect(screen.getByText(/Half-Adder Sum bit/i)).toBeInTheDocument()
  })

  it('renders 8 interview types, voice consent & improvement history on InterviewPage', async () => {
    wrap(<InterviewPage />)
    await waitFor(() => expect(screen.getByText(/Interview History & Measurable Improvement/i)).toBeInTheDocument())
    expect(screen.getByRole('option', { name: /Campus Placement Mock/i })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: /Project Defence/i })).toBeInTheDocument()
    expect(screen.getByText(/Explicit optional voice consent/i)).toBeInTheDocument()
    expect(screen.getByText(/Edge case testing/i)).toBeInTheDocument()
  })

  it('renders Phase 3 learning companion suggested prompts on AssistantPage', async () => {
    wrap(<AssistantPage />)
    await waitFor(() => expect(screen.getByText(/Explain my recent interview feedback and mistakes/i)).toBeInTheDocument())
    expect(screen.getByText(/How should I plan my weekly study schedule/i)).toBeInTheDocument()
  })
})
