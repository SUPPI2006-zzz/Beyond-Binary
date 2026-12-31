import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { MotionProvider } from '../context/MotionContext'
import {
  AnimatedCounter,
  AnimatedProgressRing,
  MorphingCheckmark,
  SpringAccordion,
  TiltGlowCard,
} from '../components/arctic/ArcticMicrointeractions'
import { DsaTraceVisualizer } from '../components/arctic/DsaTraceVisualizer'
import { LabInstrumentPanel } from '../components/arctic/LabInstrumentPanel'
import { GameVisualStage } from '../components/arctic/GameVisualStage'
import { CommandPalette } from '../components/CommandPalette'

describe('Phase 7.5 Microinteractions, DSA Trace, Lab Instrument & Command Palette', () => {
  it('steps forward/backward and switches algorithms in DsaTraceVisualizer', () => {
    render(<DsaTraceVisualizer />)
    expect(screen.getByRole('heading', { name: 'Bubble Sort' })).toBeTruthy()
    expect(screen.getByText(/Time:/)).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Step Forward' }))
    expect(screen.getByText(/Step 2\//)).toBeTruthy()

    const select = screen.getByLabelText('Select DSA Visualization')
    expect(select.querySelectorAll('option').length).toBe(16)
    fireEvent.change(select, { target: { value: 'quick_sort' } })
    expect(screen.getByRole('heading', { name: 'Quick Sort' })).toBeTruthy()

    fireEvent.change(select, { target: { value: 'heaps_pq' } })
    expect(screen.getByRole('heading', { name: 'Heaps & Priority Queue' })).toBeTruthy()
  })

  it('renders TiltGlowCard, AnimatedProgressRing, MorphingCheckmark, SpringAccordion, and LabInstrumentPanel', () => {
    render(
      <MotionProvider>
        <TiltGlowCard>
          <AnimatedProgressRing value={2} max={4} />
          <AnimatedCounter value={85} suffix="%" />
          <MorphingCheckmark active />
          <SpringAccordion title="Rubric Details">Deterministic check</SpringAccordion>
          <LabInstrumentPanel lab={{ title: 'Spring Lab' }} params={{ mass: 2, k: 12 }} output={{ simulation_label: 'Simulated' }} />
          <GameVisualStage game={{ game_id: 'graph-explorer', title: 'Graph Explorer', domain: 'DSA', difficulty: 'medium' }} round={{ round_id: 'R1' }} />
        </TiltGlowCard>
      </MotionProvider>
    )
    expect(screen.getByText('50%')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Rubric Details' }))
    expect(screen.getByText('Deterministic check')).toBeTruthy()
    expect(screen.getByText(/Subject Instrument · Spring Lab/)).toBeTruthy()
  })

  it('opens and filters CommandPalette on Ctrl+K', () => {
    render(
      <MemoryRouter>
        <CommandPalette />
      </MemoryRouter>
    )
    fireEvent.keyDown(window, { key: 'k', ctrlKey: true })
    const input = screen.getByPlaceholderText(/Jump to any Beyond Binary workspace/i)
    fireEvent.change(input, { target: { value: 'Passport' } })
    expect(screen.getByText(/Digital Skill Passport/i)).toBeTruthy()
  })
})
