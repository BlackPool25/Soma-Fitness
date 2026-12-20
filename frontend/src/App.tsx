import { lazy, Suspense } from 'react'
import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { LoadingScreen, useAuth } from './state/AppContext'
import { QuickAddProvider } from './components/QuickAdd'
import Shell from './components/Shell'
import Login from './pages/Login'
import NotFound from './pages/NotFound'

// Route-level code splitting: the login screen ships a tiny bundle; each
// dashboard page (and its charts/icons) loads on demand.
const Onboarding = lazy(() => import('./pages/Onboarding'))
const Today = lazy(() => import('./pages/Today'))
const Nutrition = lazy(() => import('./pages/Nutrition'))
const Training = lazy(() => import('./pages/Training'))
const Session = lazy(() => import('./pages/Session'))
const Body = lazy(() => import('./pages/Body'))
const Cardio = lazy(() => import('./pages/Cardio'))
const Insights = lazy(() => import('./pages/Insights'))
const Settings = lazy(() => import('./pages/Settings'))
const Primitives = lazy(() => import('./pages/Primitives'))

function Protected() {
  const { loading, user, profile } = useAuth()
  if (loading) return <LoadingScreen label="Calibrating" />
  if (!user) return <Navigate to="/login" replace />
  if (profile && !profile.onboarding_done) {
    return (
      <Suspense fallback={<LoadingScreen label="Baseline setup" />}>
        <Onboarding />
      </Suspense>
    )
  }
  return <Outlet />
}

export default function App() {
  return (
    <QuickAddProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<Protected />}>
          <Route element={<Shell />}>
            <Route index element={<Today />} />
            <Route path="nutrition" element={<Nutrition />} />
            <Route path="training" element={<Training />} />
            <Route path="session/:id" element={<Session />} />
            <Route path="body" element={<Body />} />
            <Route path="cardio" element={<Cardio />} />
            <Route path="insights" element={<Insights />} />
            <Route path="settings" element={<Settings />} />
            <Route path="dev/primitives" element={<Primitives />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Route>
      </Routes>
    </QuickAddProvider>
  )
}
