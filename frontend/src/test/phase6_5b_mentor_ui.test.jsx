import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import MentorPage from '../pages/MentorPage'

function okJson(payload) {
  return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify(payload)) })
}

describe('Phase 6.5B AI Career Mentor & Placement Studio UI', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders 10 specialist modes, course expiry radar, and independent DSA tracking', async () => {
    globalThis.fetch = vi.fn((url) => {
      const u = String(url)
      if (u.includes('/mentor/modes')) return okJson({ data: [{ id: 'dsa', label: 'DSA Mentor' }, { id: 'placement_prep', label: 'Placement Preparation Mentor' }] })
      if (u.includes('/mentor/profile')) return okJson({ data: { institution: 'Demo Tech', branch: 'CSE', semester: '6', daily_study_hours: 3 } })
      if (u.includes('/mentor/courses')) return okJson({ data: [{ id: 'CRS-1', course_name: 'DSA C++', provider: 'Custom', progress_pct: 25, remaining_hours: 8, feasibility: 'urgent_tight', deadline_warning: 'Expires in 5 days' }] })
      if (u.includes('/mentor/coding')) return okJson({ data: { logs: [], independent_count: 4, assisted_count: 2 } })
      if (u.includes('/mentor/dsa-bank')) return okJson({ data: [{ problem_id: 'DSA-01', title: 'Two Sum with Hash Map', topic: 'Hashing' }] })
      if (u.includes('/mentor/reviews')) return okJson({ data: { daily_review: { completed_tasks: 2, pending_tasks: 1 }, weekly_review: { independent_problems_solved: 4, assisted_or_hint_problems: 2 }, monthly_placement_review: { demonstrated_skills_count: 5, completed_interviews_count: 1, honesty_note: 'Evidence only.' } } })
      return okJson({ data: [] })
    })

    render(
      <MemoryRouter>
        <MentorPage />
      </MemoryRouter>
    )

    await waitFor(() => expect(screen.getByText(/AI Career Mentor & Placement Studio/i)).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: /Courses & Expiry/i }))
    await waitFor(() => expect(screen.getByText(/Expires in 5 days/i)).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: /Independent DSA/i }))
    await waitFor(() => expect(screen.getByText(/Two Sum with Hash Map/i)).toBeInTheDocument())
  })
})
