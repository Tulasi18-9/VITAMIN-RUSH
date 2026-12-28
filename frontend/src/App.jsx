import { MotionConfig } from 'framer-motion'
import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import { GuestsOnly, MembersOnly } from './components/auth/RouteGuards'
import Loader from './components/common/Loader'
import ScrollManager from './components/common/ScrollManager'
import { CompareProvider } from './context/CompareContext'
import AppLayout from './layouts/AppLayout'
import AuthLayout from './layouts/AuthLayout'
import MarketingLayout from './layouts/MarketingLayout'
import LandingPage from './pages/LandingPage'
import NotFoundPage from './pages/NotFoundPage'

const AssistantPage = lazy(() => import('./pages/AssistantPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const ComparePage = lazy(() => import('./pages/ComparePage'))
const FoodDetailPage = lazy(() => import('./pages/FoodDetailPage'))
const FoodsPage = lazy(() => import('./pages/FoodsPage'))
const ForYouPage = lazy(() => import('./pages/ForYouPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const PlannerPage = lazy(() => import('./pages/PlannerPage'))
const PrivacyPage = lazy(() => import('./pages/PrivacyPage'))
const ProfilePage = lazy(() => import('./pages/ProfilePage'))
const RegisterPage = lazy(() => import('./pages/RegisterPage'))
const ReportPage = lazy(() => import('./pages/ReportPage'))
const ReportsPage = lazy(() => import('./pages/ReportsPage'))
const ScannerPage = lazy(() => import('./pages/ScannerPage'))
const SwapPage = lazy(() => import('./pages/SwapPage'))
const TrackingPage = lazy(() => import('./pages/TrackingPage'))

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ScrollManager />
      <Suspense fallback={<Loader />}>
        <Routes>
          <Route element={<MarketingLayout />}>
            <Route index element={<LandingPage />} />
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
          <Route element={<GuestsOnly />}>
            <Route element={<AuthLayout />}>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
            </Route>
          </Route>
          <Route element={<MembersOnly />}>
            <Route element={<CompareProvider><AppLayout /></CompareProvider>}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/reports/:id" element={<ReportPage />} />
              <Route path="/planner" element={<PlannerPage />} />
              <Route path="/assistant" element={<AssistantPage />} />
              <Route path="/scanner" element={<ScannerPage />} />
              <Route path="/tracking" element={<TrackingPage />} />
              <Route path="/foods" element={<FoodsPage />} />
              <Route path="/foods/:id" element={<FoodDetailPage />} />
              <Route path="/compare" element={<ComparePage />} />
              <Route path="/swap" element={<SwapPage />} />
              <Route path="/for-you" element={<ForYouPage />} />
              <Route path="/profile" element={<ProfilePage />} />
            </Route>
          </Route>
        </Routes>
      </Suspense>
    </MotionConfig>
  )
}
