import { NavLink, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  LayoutDashboard, Activity, Shield, BarChart3,
  FileText, Bell, Flame, HeartPulse, LogOut, User, Sun, Moon
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useNotifications } from '../context/NotificationContext'
import clsx from 'clsx'

const ROLE_LEVEL = { viewer: 0, analyst: 1, admin: 2 }

const NAV_ITEMS = [
  { to: '/',          icon: LayoutDashboard, label: 'Overview',        color: 'text-cyber-cyan',  minRole: 'viewer'  },
  { to: '/live',      icon: Activity,        label: 'Live Traffic',     color: 'text-cyber-green', minRole: 'viewer'  },
  { to: '/threats',   icon: Shield,          label: 'Threat Monitor',   color: 'text-red-400',     minRole: 'viewer'  },
  { to: '/analytics', icon: BarChart3,       label: 'Attack Analytics', color: 'text-orange-400',  minRole: 'viewer'  },
  { to: '/logs',      icon: FileText,        label: 'Logs',             color: 'text-cyber-muted', minRole: 'viewer'  },
  { to: '/alerts',    icon: Bell,            label: 'Alerts',           color: 'text-yellow-400',  minRole: 'viewer', badge: true },
  { to: '/firewall',  icon: Flame,           label: 'Firewall Actions', color: 'text-red-500',     minRole: 'analyst' },
  { to: '/health',    icon: HeartPulse,      label: 'System Health',    color: 'text-green-400',   minRole: 'viewer'  },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const { isDark, toggle: toggleTheme } = useTheme()
  const { unreadCount, clearUnread } = useNotifications()
  const navigate = useNavigate()
  const userLevel = ROLE_LEVEL[user?.role] ?? 0

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const visibleItems = NAV_ITEMS.filter(item => userLevel >= (ROLE_LEVEL[item.minRole] ?? 0))

  return (
    <motion.aside
      initial={{ x: -280 }}
      animate={{ x: 0 }}
      transition={{ type: 'spring', stiffness: 300, damping: 30 }}
      className="fixed left-0 top-0 h-full w-64 z-50 flex flex-col"
      style={{
        background: 'var(--sidebar-bg)',
        backdropFilter: 'blur(20px)',
        borderRight: '1px solid var(--glass-border)',
      }}
    >
      {/* Logo */}
      <div className="p-6 border-b" style={{ borderColor: 'var(--glass-border)' }}>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-cyber-cyan/10 border border-cyber-cyan/30 flex items-center justify-center glow-cyan">
            <Shield className="w-5 h-5 text-cyber-cyan" />
          </div>
          <div>
            <h1 className="text-sm font-bold leading-tight" style={{ color: 'var(--cyber-text)' }}>CyberDefense</h1>
            <p className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>SOC v2.0</p>
          </div>
          {/* Theme toggle */}
          <button
            onClick={toggleTheme}
            className="ml-auto p-1.5 rounded-lg transition-all hover:bg-white/10"
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {isDark
              ? <Sun className="w-4 h-4 text-yellow-400" />
              : <Moon className="w-4 h-4 text-blue-500" />
            }
          </button>
        </div>
        {/* Live indicator */}
        <div className="mt-3 flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-cyber-green animate-pulse" />
          <span className="text-xs font-mono" style={{ color: 'var(--cyber-green)' }}>SYSTEM ACTIVE</span>
        </div>
      </div>

      {/* Role badge */}
      {user?.role && (
        <div className="px-4 pt-3 pb-1">
          <span className={clsx(
            'text-xs font-mono px-2 py-0.5 rounded border',
            user.role === 'admin'   ? 'text-red-400 border-red-700/50 bg-red-900/20' :
            user.role === 'analyst' ? 'text-purple-400 border-purple-700/50 bg-purple-900/20' :
                                      'text-blue-400 border-blue-700/50 bg-blue-900/20'
          )}>
            {user.role.toUpperCase()}
          </span>
        </div>
      )}

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto py-2 px-3">
        <div className="space-y-1">
          {visibleItems.map(({ to, icon: Icon, label, color, badge }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={badge ? clearUnread : undefined}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-200 group',
                isActive
                  ? 'bg-cyber-cyan/10 border border-cyber-cyan/20'
                  : 'hover:bg-white/5'
              )}
              style={({ isActive }) => ({
                color: isActive ? 'var(--cyber-text)' : 'var(--cyber-muted)',
              })}
            >
              {({ isActive }) => (
                <>
                  <Icon className={clsx('w-4 h-4 flex-shrink-0 transition-colors',
                    isActive ? color : `group-hover:${color}`)} />
                  <span className="font-medium">{label}</span>
                  {/* Unread badge on Alerts */}
                  {badge && unreadCount > 0 && (
                    <span className="ml-auto min-w-[18px] h-[18px] rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center px-1">
                      {unreadCount > 99 ? '99+' : unreadCount}
                    </span>
                  )}
                  {isActive && !badge && (
                    <motion.div
                      layoutId="nav-indicator"
                      className="ml-auto w-1.5 h-1.5 rounded-full bg-cyber-cyan"
                    />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </div>
      </nav>

      {/* User info */}
      <div className="p-4 border-t" style={{ borderColor: 'var(--glass-border)' }}>
        <div className="flex items-center gap-3 mb-3">
          <div className="w-8 h-8 rounded-full bg-cyber-cyan/20 border border-cyber-cyan/30 flex items-center justify-center">
            <User className="w-4 h-4 text-cyber-cyan" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate" style={{ color: 'var(--cyber-text)' }}>{user?.username}</p>
            <p className="text-xs capitalize" style={{ color: 'var(--cyber-muted)' }}>{user?.role}</p>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all hover:text-red-400 hover:bg-red-900/20"
          style={{ color: 'var(--cyber-muted)' }}
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </motion.aside>
  )
}
