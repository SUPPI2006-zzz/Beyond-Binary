import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeContext'
import { MotionProvider } from './context/MotionContext'
import { AuthProvider, useAuth } from './context/AuthContext'
import { LowBandwidthProvider } from './context/LowBandwidthContext'
import { AppShell } from './layouts/AppShell'
import { CommandPalette } from './components/CommandPalette'

const LandingFoundation = lazy(() => import('./pages/LandingFoundation'))
const OnboardingPage = lazy(() => import('./pages/OnboardingPage'))
const LearnerPage = lazy(() => import('./pages/LearnerPage'))
const JourneyHubPage = lazy(() => import('./pages/JourneyHubPage'))
const GamesPage = lazy(() => import('./pages/GamesPage'))
const MentorPage = lazy(() => import('./pages/MentorPage'))
const AssessmentPage = lazy(() => import('./pages/AssessmentPage'))
const InterviewPage = lazy(() => import('./pages/InterviewPage'))
const RoadmapPage = lazy(() => import('./pages/RoadmapPage'))
const ProofGraphPage = lazy(() => import('./pages/ProofGraphPage'))
const PassportPage = lazy(() => import('./pages/PassportPage'))
const VerifyPage = lazy(() => import('./pages/VerifyPage'))
const RecruiterPage = lazy(() => import('./pages/RecruiterPage'))
const PlacementPage = lazy(() => import('./pages/PlacementPage'))
const AssistantPage = lazy(() => import('./pages/AssistantPage'))
const PrivacyPage = lazy(() => import('./pages/PrivacyPage'))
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
  const { isAuthenticated, role, officerId, loading, roleLoading } = useAuth()
  if (isAuthenticated && (loading || roleLoading)) {
    return <PageFallback />
  }
  if (isAuthenticated) {
    if (!role) return <PageFallback />
    if (role !== 'admin' && role !== 'ceo') {
      if (allow === 'placement') {
        if (!officerId) return <Navigate to={role === 'recruiter' ? '/recruiter' : '/learner'} replace />
      } else if (role !== allow) {
        return <Navigate to={role === 'recruiter' ? '/recruiter' : '/learner'} replace />
      }
    }
  }
  return children
}

export default function App() {
  return (
    <ThemeProvider>
      <MotionProvider>
        <LowBandwidthProvider>
          <AuthProvider>
            <BrowserRouter>
              <CommandPalette />
              <Suspense fallback={<PageFallback />}>
                <Routes>
                  <Route element={<AppShell />}>
                    <Route index element={<LandingFoundation />} />
                    <Route path="/onboarding" element={<RoleGuard allow="learner"><OnboardingPage /></RoleGuard>} />
                    <Route path="/learner" element={<RoleGuard allow="learner"><LearnerPage /></RoleGuard>} />
                    <Route path="/journey" element={<RoleGuard allow="learner"><JourneyHubPage /></RoleGuard>} />
                    <Route path="/games" element={<RoleGuard allow="learner"><GamesPage /></RoleGuard>} />
                    <Route path="/mentor" element={<RoleGuard allow="learner"><MentorPage /></RoleGuard>} />
                    <Route path="/assessment" element={<RoleGuard allow="learner"><AssessmentPage /></RoleGuard>} />
                    <Route path="/interviews" element={<RoleGuard allow="learner"><InterviewPage /></RoleGuard>} />
                    <Route path="/roadmap" element={<RoleGuard allow="learner"><RoadmapPage /></RoleGuard>} />
                    <Route path="/proof-graph" element={<ProofGraphPage />} />
                    <Route path="/passport" element={<RoleGuard allow="learner"><PassportPage /></RoleGuard>} />
                    <Route path="/verify/:credentialId" element={<VerifyPage />} />
                    <Route path="/recruiter" element={<RoleGuard allow="recruiter"><RecruiterPage /></RoleGuard>} />
                    <Route path="/placement" element={<RoleGuard allow="placement"><PlacementPage /></RoleGuard>} />
                    <Route path="/assistant" element={<AssistantPage />} />
                    <Route path="/privacy" element={<PrivacyPage />} />
                    <Route path="/auth" element={<AuthPage />} />
                    <Route path="/admin" element={<AdminPage />} />
                  </Route>
                </Routes>
              </Suspense>
            </BrowserRouter>
          </AuthProvider>
        </LowBandwidthProvider>
      </MotionProvider>
    </ThemeProvider>
  )
}
