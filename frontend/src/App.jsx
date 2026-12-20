import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { MotionProvider } from './context/MotionContext'
import { AuthProvider, useAuth } from './context/AuthContext'
import { AppShell } from './layouts/AppShell'

const LandingFoundation = lazy(() => import('./pages/LandingFoundation'))
const OnboardingPage = lazy(() => import('./pages/OnboardingPage'))
const LearnerPage = lazy(() => import('./pages/LearnerPage'))
const AssessmentPage = lazy(() => import('./pages/AssessmentPage'))
const RoadmapPage = lazy(() => import('./pages/RoadmapPage'))
const PassportPage = lazy(() => import('./pages/PassportPage'))
const VerifyPage = lazy(() => import('./pages/VerifyPage'))
const RecruiterPage = lazy(() => import('./pages/RecruiterPage'))
const AssistantPage = lazy(() => import('./pages/AssistantPage'))
const AuthPage = lazy(() => import('./pages/AuthPage'))
const AdminPage = lazy(() => import('./pages/AdminPage'))

function PageFallback() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-12 font-data text-xs text-[var(--bb-ink-subtle)]">
      Loading dossier section…
    </div>
  )
}

function RoleGuard({ allow, children }) {
  const { isAuthenticated, role } = useAuth()
  if (isAuthenticated && role && role !== 'admin' && role !== 'ceo' && role !== allow) {
    return <Navigate to={role === 'recruiter' ? '/recruiter' : '/learner'} replace />
  }
  return children
}

export default function App() {
  return (
    <ThemeProvider>
      <MotionProvider>
        <AuthProvider>
          <BrowserRouter>
            <Suspense fallback={<PageFallback />}>
              <Routes>
                <Route element={<AppShell />}>
                  <Route index element={<LandingFoundation />} />
                  <Route path="/onboarding" element={<RoleGuard allow="learner"><OnboardingPage /></RoleGuard>} />
                  <Route path="/learner" element={<RoleGuard allow="learner"><LearnerPage /></RoleGuard>} />
                  <Route path="/assessment" element={<RoleGuard allow="learner"><AssessmentPage /></RoleGuard>} />
                  <Route path="/roadmap" element={<RoleGuard allow="learner"><RoadmapPage /></RoleGuard>} />
                  <Route path="/passport" element={<RoleGuard allow="learner"><PassportPage /></RoleGuard>} />
                  <Route path="/verify/:credentialId" element={<VerifyPage />} />
                  <Route path="/recruiter" element={<RoleGuard allow="recruiter"><RecruiterPage /></RoleGuard>} />
                  <Route path="/assistant" element={<AssistantPage />} />
                  <Route path="/auth" element={<AuthPage />} />
                  <Route path="/admin" element={<AdminPage />} />
                </Route>
              </Routes>
            </Suspense>
          </BrowserRouter>
        </AuthProvider>
      </MotionProvider>
    </ThemeProvider>
  )
}
