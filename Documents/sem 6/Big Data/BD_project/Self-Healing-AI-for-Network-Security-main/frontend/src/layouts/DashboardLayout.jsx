import { Outlet } from 'react-router-dom'
import { motion } from 'framer-motion'
import Sidebar from '../components/Sidebar'
import ParticleBackground from '../animations/ParticleBackground'
import { useTheme } from '../context/ThemeContext'

export default function DashboardLayout() {
  const { isDark } = useTheme()

  return (
    <div
      className="min-h-screen cyber-grid"
      style={{ background: 'var(--cyber-bg)', transition: 'background 0.3s' }}
    >
      {isDark && <ParticleBackground />}
      {isDark && <div className="scan-line" />}
      <Sidebar />
      <main className="ml-64 min-h-screen relative z-10">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.3 }}
          className="p-6"
        >
          <Outlet />
        </motion.div>
      </main>
    </div>
  )
}
