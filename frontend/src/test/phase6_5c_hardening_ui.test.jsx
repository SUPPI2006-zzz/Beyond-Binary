import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ExtendedInnovationsPanel } from '../components/ExtendedInnovationsPanel'
import { api } from '../services/api'

describe('Phase 6.5C ExtendedInnovationsPanel UI', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('renders all 9 extended intelligence buttons and displays API result on click', async () => {
    const spy = vi.spyOn(api, 'digitalTwin').mockResolvedValue({
      data: { learner_id: 'L050', twin_confidence: 0.88, readiness_index: 76 },
    })

    render(
      <MemoryRouter>
        <ExtendedInnovationsPanel learnerId="L050" targetRoleId="J01" />
      </MemoryRouter>
    )

    expect(screen.getByText('Skill Digital Twin')).toBeTruthy()
    expect(screen.getByText('Career Path Optimizer')).toBeTruthy()
    expect(screen.getByText('Skill Transfer Map')).toBeTruthy()
    expect(screen.getByText('Mistake Library')).toBeTruthy()
    expect(screen.getByText('Confidence-Aware Proof')).toBeTruthy()
    expect(screen.getByText('Explain My Ranking')).toBeTruthy()
    expect(screen.getByText('Freshness Forecast (30/60/90d)')).toBeTruthy()
    expect(screen.getByText('Conflict Resolver')).toBeTruthy()
    expect(screen.getByText('Fairness Evaluation Lab')).toBeTruthy()

    fireEvent.click(screen.getByText('Skill Digital Twin'))
    await waitFor(() => {
      expect(spy).toHaveBeenCalledWith('L050')
      expect(screen.getByText(/"twin_confidence": 0.88/)).toBeTruthy()
    })
  })
})
