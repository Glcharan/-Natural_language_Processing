import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { NotificationProvider } from './context/NotificationContext'
import DashboardLayout from './layouts/DashboardLayout'
import LoadingSpinner from './components/LoadingSpinner'

// Pages
import Login            from './pages/Login'
import Overview         from './pages/Overview'
import LiveTraffic      from './pages/LiveTraffic'
import ThreatMonitor    from './pages/ThreatMonitor'
import AttackAnalytics  from './pages/AttackAnalytics'
import Logs             from './pages/Logs'
import Alerts           from './pages/Alerts'
import Firewall         from './pages/Firewall'
import SystemHealth     from './pages/SystemHealth'

function ProtectedRoute({ children, requiredRole }) {
  const { user, loading } = useAuth()
  if (loading) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: 'var(--cyber-bg)' }}>
      <LoadingSpinner size="lg" text="Initialising CyberDefense SOC…" />
    </div>
  )
  if (!user) return <Navigate to="/login" replace />
  const ROLES = { viewer: 0, analyst: 1, admin: 2 }
  if (requiredRole && (ROLES[user.role] ?? 0) < (ROLES[requiredRole] ?? 0)) {
    return <Navigate to="/" replace />
  }
  return children
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={
        <ProtectedRoute>
          <DashboardLayout />
        </ProtectedRoute>
      }>
        <Route index            element={<Overview />} />
        <Route path="live"      element={<LiveTraffic />} />
        <Route path="threats"   element={<ThreatMonitor />} />
        <Route path="analytics" element={<AttackAnalytics />} />
        <Route path="logs"      element={<Logs />} />
        <Route path="alerts"    element={<Alerts />} />
        <Route path="firewall"  element={
          <ProtectedRoute requiredRole="analyst">
            <Firewall />
          </ProtectedRoute>
        } />
        <Route path="health"    element={<SystemHealth />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <NotificationProvider>
          <AppRoutes />
        </NotificationProvider>
      </AuthProvider>
    </ThemeProvider>
  )
}
