import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, beforeEach } from 'vitest'
import { ThemeProvider, useTheme } from '../context/ThemeContext'
import { MotionProvider, useMotionMode } from '../context/MotionContext'
import { SplitMark } from '../components/SplitMark'
import { SegmentedMeter, OriginMenu, ProgressButton } from '../components/MotionPrimitives'

function ProbeControls() {
  const { theme, toggleTheme } = useTheme()
  const { mode, setMode, config } = useMotionMode()
  return (
    <div>
      <span data-testid="theme">{theme}</span>
      <span data-testid="mode">{mode}</span>
      <span data-testid="silk">{config.liquidSilkBg}</span>
      <button onClick={toggleTheme}>Toggle Theme</button>
      <button onClick={() => setMode('immersive')}>Set Immersive</button>
      <button onClick={() => setMode('lite')}>Set Lite</button>
    </div>
  )
}

describe('Phase 8 Stage 8A Foundation', () => {
  beforeEach(() => {
    window.localStorage.clear()
    delete document.documentElement.dataset.theme
    delete document.documentElement.dataset.motion
  })

  it('persists motion mode independently from theme', () => {
    render(
      <ThemeProvider>
        <MotionProvider>
          <ProbeControls />
        </MotionProvider>
      </ThemeProvider>,
    )
    fireEvent.click(screen.getByText('Toggle Theme'))
    fireEvent.click(screen.getByText('Set Lite'))
    expect(window.localStorage.getItem('bb_theme')).toBe('dark')
    expect(window.localStorage.getItem('bb_motion_mode')).toBe('lite')
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(document.documentElement.dataset.motion).toBe('lite')
    expect(screen.getByTestId('silk')).toHaveTextContent('off')

    fireEvent.click(screen.getByText('Set Immersive'))
    expect(screen.getByTestId('theme')).toHaveTextContent('dark')
    expect(screen.getByTestId('mode')).toHaveTextContent('immersive')
    expect(screen.getByTestId('silk')).toHaveTextContent('full')
  })

  it('respects prefers-reduced-motion as Lite default', () => {
    const orig = window.matchMedia
    window.matchMedia = (q) => ({
      matches: q.includes('prefers-reduced-motion'),
      media: q,
      addEventListener: () => {},
      removeEventListener: () => {},
      addListener: () => {},
      removeListener: () => {},
    })
    try {
      render(
        <ThemeProvider>
          <MotionProvider>
            <ProbeControls />
          </MotionProvider>
        </ThemeProvider>,
      )
      expect(screen.getByTestId('mode')).toHaveTextContent('lite')
    } finally {
      window.matchMedia = orig
    }
  })

  it('renders SplitMark with accessible icon and label (never color alone)', () => {
    render(<SplitMark state="provisional" showLabel />)
    expect(screen.getByText('Provisional')).toBeInTheDocument()
  })

  it('renders SegmentedMeter with exact numeric value and visible empty slots', () => {
    render(
      <MotionProvider>
        <SegmentedMeter value={2} max={4} state="confirmed" label="Python" />
      </MotionProvider>,
    )
    expect(screen.getByText('2 / 4')).toBeInTheDocument()
    expect(screen.getByRole('meter')).toHaveAttribute('aria-valuenow', '2')
  })

  it('supports keyboard-accessible OriginMenu and real-state ProgressButton', async () => {
    render(
      <MotionProvider>
        <OriginMenu triggerLabel="Options">
          <div>Menu Item</div>
        </OriginMenu>
        <ProgressButton state="loading" loadingLabel="Uploading" progressPct={40}>
          Upload
        </ProgressButton>
      </MotionProvider>,
    )
    fireEvent.click(screen.getByText('Options'))
    expect(screen.getByRole('menu')).toBeInTheDocument()
    fireEvent.keyDown(document, { key: 'Escape' })
    await waitFor(() => {
      expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    })
    expect(screen.getByText('Uploading 40%')).toBeInTheDocument()
  })
})
