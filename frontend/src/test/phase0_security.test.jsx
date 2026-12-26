import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, act } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from '../context/ThemeContext'
import { MotionProvider } from '../context/MotionContext'
import { LowBandwidthProvider } from '../context/LowBandwidthContext'
import { AuthProvider, useAuth } from '../context/AuthContext'
import { AppShell } from '../layouts/AppShell'

function AuthProbe() {
  const { role, learnerId, applyNeonSession } = useAuth()
  return (
    <div>
      <span data-testid="role">{role || 'none'}</span>
      <span data-testid="learner-id">{learnerId || 'none'}</span>
      <button
        type="button"
        onClick={() =>
          applyNeonSession({
            user: { id: 'usr-1', email: 'u1@example.invalid', user_metadata: { requested_account_type: 'admin' } },
            session: { token: 'fake-jwt-token' },
          })
        }
      >
        Sign In Forged Admin
      </button>
    </div>
  )
}

describe('Phase 0 Frontend Security & Navigation Fixes', () => {
  beforeEach(() => {
    window.localStorage.clear()
    // Seed forged role into localStorage to ensure AuthContext never trusts it
    window.localStorage.setItem('bb_account_roles', JSON.stringify({ 'u1@example.invalid': 'admin' }))
  })

  it('ignores forged localStorage/user_metadata roles and trusts server /api/auth/me', async () => {
    globalThis.fetch = vi.fn((url) => {
      if (String(url).includes('/auth/me')) {
        return Promise.resolve({
          ok: true,
          text: () => Promise.resolve(JSON.stringify({ data: { user_id: 'usr-1', role: 'learner', learner_id: 'L016' } })),
        })
      }
      return Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    })

    render(
      <ThemeProvider>
        <MotionProvider>
          <LowBandwidthProvider>
            <AuthProvider>
              <AuthProbe />
            </AuthProvider>
          </LowBandwidthProvider>
        </MotionProvider>
      </ThemeProvider>
    )

    await act(async () => {
      screen.getByText('Sign In Forged Admin').click()
    })

    await waitFor(() => {
      expect(screen.getByTestId('role')).toHaveTextContent('learner')
      expect(screen.getByTestId('learner-id')).toHaveTextContent('L016')
    })
  })

  it('renders clean desktop nav (7 primary items + 2.0 Suite) and never polls hardcoded L050 when unauthenticated', async () => {
    const fetchSpy = vi.fn(() =>
      Promise.resolve({ ok: true, text: () => Promise.resolve(JSON.stringify({ data: [] })) })
    )
    globalThis.fetch = fetchSpy

    render(
      <ThemeProvider>
        <MotionProvider>
          <LowBandwidthProvider>
            <AuthProvider>
              <MemoryRouter initialEntries={['/']}>
                <Routes>
                  <Route element={<AppShell />}>
                    <Route index element={<div>Home Stub</div>} />
                  </Route>
                </Routes>
              </MemoryRouter>
            </AuthProvider>
          </LowBandwidthProvider>
        </MotionProvider>
      </ThemeProvider>
    )

    await waitFor(() => {
      expect(screen.getByText('Home Stub')).toBeInTheDocument()
    })

    // Primary desktop nav stays compact with 2.0 Suite dropdown
    expect(screen.getByText('2.0 Suite')).toBeInTheDocument()
    // Ensure notifications endpoint was NOT called with hardcoded L050
    const calledUrls = fetchSpy.mock.calls.map((c) => String(c[0]))
    expect(calledUrls.some((u) => u.includes('recipient_id=L050'))).toBe(false)
  })
})
