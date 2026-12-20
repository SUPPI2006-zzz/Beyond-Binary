import { lazy, Suspense } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { MotionProvider } from './context/MotionContext'
import { AuthProvider } from './context/AuthContext'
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
                  <Route path="/onboarding" element={<OnboardingPage />} />
                  <Route path="/learner" element={<LearnerPage />} />
                  <Route path="/assessment" element={<AssessmentPage />} />
                  <Route path="/roadmap" element={<RoadmapPage />} />
                  <Route path="/passport" element={<PassportPage />} />
                  <Route path="/verify/:credentialId" element={<VerifyPage />} />
                  <Route path="/recruiter" element={<RecruiterPage />} />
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
