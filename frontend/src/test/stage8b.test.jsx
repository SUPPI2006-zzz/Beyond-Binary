import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, it, expect } from 'vitest'
import { MotionProvider } from '../context/MotionContext'
import { EvidenceConstellation } from '../components/EvidenceConstellation'
import { SkillPassportCard } from '../components/SkillPassportCard'

describe('Phase 8 Stage 8B Signature Components', () => {
  it('renders EvidenceConstellation with confirmed, provisional, and claim nodes', () => {
    render(
      <MotionProvider>
        <EvidenceConstellation
          demonstrated={[{ skill_id: 'S01', name: 'Python', estimated_level: 2, confidence: 0.85, evidence_count: 2 }]}
          resumeClaims={[{ skill_id: 'S05', name: 'SQL' }]}
        />
      </MotionProvider>,
    )
    expect(screen.getByText('S01')).toBeInTheDocument()
    expect(screen.getByText('S05')).toBeInTheDocument()
    expect(screen.getByText('Claim')).toBeInTheDocument()
  })

  it('renders SkillPassportCard with expandable signature details without 3D gesture', () => {
    const cred = {
      credential_id: 'CRED-0123456789abcdef',
      learner_id: 'L050',
      skill_id: 'S01',
      proficiency_level: 2,
      public_key_id: 'bb-issuer-ed25519-v1',
      revoked: false,
      qr_png_url: '/api/credentials/CRED-0123456789abcdef/qr?format=png',
      download_url: '/api/credentials/CRED-0123456789abcdef/download',
      signed_credential: {
        skill_name: 'Python',
        issuer_id: 'beyond-binary-issuer',
        evidence_count: 2,
        issued_at: '2026-12-20T00:00:00+00:00',
        algorithm: 'Ed25519',
        evidence_digest: 'abcd1234',
        signature: 'sig-base64',
      },
    }
    render(
      <MemoryRouter>
        <MotionProvider>
          <SkillPassportCard credential={cred} />
        </MotionProvider>
      </MemoryRouter>,
    )
    expect(screen.getByText('Python')).toBeInTheDocument()
    expect(screen.getByText(/SERIAL: CRED-0123456789abcdef/)).toBeInTheDocument()
    fireEvent.click(screen.getByText('Signature details'))
    expect(screen.getByText(/sig-base64/)).toBeInTheDocument()
  })
})
