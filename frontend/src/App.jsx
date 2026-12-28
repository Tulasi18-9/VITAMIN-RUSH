import { MotionConfig } from 'framer-motion'
import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import Loader from './components/common/Loader'
import ScrollManager from './components/common/ScrollManager'
import AppLayout from './layouts/AppLayout'
import MarketingLayout from './layouts/MarketingLayout'
import LandingPage from './pages/LandingPage'
import NotFoundPage from './pages/NotFoundPage'

const DashboardPage = lazy(() => import('./pages/DashboardPage'))

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ScrollManager />
      <Suspense fallback={<Loader />}>
        <Routes>
          <Route element={<MarketingLayout />}>
            <Route index element={<LandingPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
          <Route path="/dashboard" element={<AppLayout />}>
            <Route index element={<DashboardPage />} />
          </Route>
        </Routes>
      </Suspense>
    </MotionConfig>
  )
}
