import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MotionProvider } from '../context/MotionContext'
import {
  ArcticHeading,
  BlurLetterReveal,
  ClipWipeManifesto,
  StaggeredWordReveal,
  TextPressure,
} from '../components/arctic/ArcticTextMotions'
import { ArcticCardSwap, ExplodedProofAssembly, PrintedArtifactStage } from '../components/arctic/ArcticArtifacts'
import { MeasuredHorizontalRail } from '../components/arctic/ArcticScrollStages'
import { ArcticCircularGallery } from '../components/arctic/ArcticWebGLBackdrops'

function wrap(ui) {
  return <MotionProvider>{ui}</MotionProvider>
}

describe('Phase 7 Arctic Intelligence UI/UX Components', () => {
  it('renders typography & manifesto primitives cleanly', () => {
    render(
      wrap(
        <>
          <ArcticHeading>Responsive Section</ArcticHeading>
          <BlurLetterReveal text="Verified" />
          <StaggeredWordReveal text="Evidence first" />
          <ClipWipeManifesto text="Every verified skill matters." />
          <TextPressure text="ARCTIC" />
        </>
      )
    )
    expect(screen.getByText('Responsive Section')).toBeTruthy()
    expect(screen.getByLabelText('Verified')).toBeTruthy()
    expect(screen.getByLabelText('ARCTIC')).toBeTruthy()
  })

  it('supports interactive card swap, printed artifact cues, exploded assembly, horizontal rail & circular gallery', () => {
    render(
      wrap(
        <>
          <ArcticCardSwap
            cards={[
              { id: '1', title: 'Pillar A', body: 'First', footer: 'F1' },
              { id: '2', title: 'Pillar B', body: 'Second', footer: 'F2' },
            ]}
          />
          <PrintedArtifactStage lotId="RCP-101" credentialName="SQL Proof" />
          <ExplodedProofAssembly />
          <MeasuredHorizontalRail items={[{ id: 'm1', title: 'Track 1', summary: 'S1', meta: 'Ready' }]} />
          <ArcticCircularGallery
            items={[
              { id: 'g1', tag: 'C1', title: 'Python', subtitle: 'Active' },
              { id: 'g2', tag: 'C2', title: 'SQL', subtitle: 'Active' },
            ]}
          />
        </>
      )
    )

    fireEvent.click(screen.getByRole('button', { name: /Swap Next Card/i }))
    expect(screen.getByText('Card 2 of 2')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: /04 · Perforated Portable Receipt Ready/i }))
    expect(screen.getAllByText('RCP-101').length).toBeGreaterThan(0)

    const explodeBtn = screen.getByRole('button', { name: /Reassemble & Lock Stack/i })
    fireEvent.click(explodeBtn)
    expect(screen.getByRole('button', { name: /Explode Proof Layers/i })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Next' }))
    expect(screen.getByText('Track 1')).toBeTruthy()
  })
})
