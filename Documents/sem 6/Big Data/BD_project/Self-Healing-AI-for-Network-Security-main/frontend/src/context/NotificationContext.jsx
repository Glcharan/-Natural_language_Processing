import { createContext, useContext, useState, useCallback, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X, AlertTriangle, ShieldAlert, Info, CheckCircle } from 'lucide-react'

const NotificationContext = createContext(null)

const ICONS = {
  critical: ShieldAlert,
  high:     AlertTriangle,
  medium:   AlertTriangle,
  info:     Info,
  success:  CheckCircle,
}

const COLORS = {
  critical: 'border-red-500 bg-red-950/80 text-red-300',
  high:     'border-orange-500 bg-orange-950/80 text-orange-300',
  medium:   'border-yellow-500 bg-yellow-950/80 text-yellow-300',
  info:     'border-blue-500 bg-blue-950/80 text-blue-300',
  success:  'border-green-500 bg-green-950/80 text-green-300',
}

export function NotificationProvider({ children }) {
  const [notifications, setNotifications] = useState([])
  const [unreadCount, setUnreadCount]     = useState(0)
  const audioRef = useRef(null)

  const dismiss = useCallback((id) => {
    setNotifications(prev => prev.filter(n => n.id !== id))
  }, [])

  const push = useCallback((notification) => {
    const id = Date.now() + Math.random()
    const level = notification.level || 'info'
    setNotifications(prev => [{ ...notification, id, level }, ...prev].slice(0, 5))
    setUnreadCount(c => c + 1)

    // Play sound for critical/high
    if ((level === 'critical' || level === 'high') && typeof window !== 'undefined') {
      try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)()
        const osc = ctx.createOscillator()
        const gain = ctx.createGain()
        osc.connect(gain)
        gain.connect(ctx.destination)
        osc.frequency.setValueAtTime(880, ctx.currentTime)
        osc.frequency.setValueAtTime(660, ctx.currentTime + 0.1)
        gain.gain.setValueAtTime(0.15, ctx.currentTime)
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.4)
        osc.start(ctx.currentTime)
        osc.stop(ctx.currentTime + 0.4)
      } catch (_) {}
    }

    // Browser notification for critical
    if (level === 'critical' && 'Notification' in window && Notification.permission === 'granted') {
      new Notification('⚠️ Critical Threat Detected', {
        body: `${notification.title}: ${notification.message}`,
        icon: '/favicon.ico',
      })
    }

    // Auto-dismiss after 8s (non-critical) or 15s (critical)
    const ttl = level === 'critical' ? 15000 : 8000
    setTimeout(() => dismiss(id), ttl)
  }, [dismiss])

  const clearUnread = useCallback(() => setUnreadCount(0), [])

  const requestPermission = useCallback(() => {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission()
    }
  }, [])

  return (
    <NotificationContext.Provider value={{ push, dismiss, unreadCount, clearUnread, requestPermission }}>
      {children}
      {/* Toast stack */}
      <div className="fixed top-4 right-4 z-[9999] space-y-2 w-80">
        <AnimatePresence>
          {notifications.map(n => {
            const Icon = ICONS[n.level] || Info
            return (
              <motion.div
                key={n.id}
                initial={{ opacity: 0, x: 80, scale: 0.9 }}
                animate={{ opacity: 1, x: 0, scale: 1 }}
                exit={{ opacity: 0, x: 80, scale: 0.9 }}
                transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                className={`rounded-xl border backdrop-blur-xl p-4 shadow-2xl ${COLORS[n.level]}`}
              >
                <div className="flex items-start gap-3">
                  <Icon className="w-5 h-5 flex-shrink-0 mt-0.5" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-bold">{n.title}</p>
                    <p className="text-xs opacity-80 mt-0.5 leading-relaxed">{n.message}</p>
                    {n.meta && (
                      <p className="text-xs opacity-60 mt-1 font-mono">{n.meta}</p>
                    )}
                  </div>
                  <button onClick={() => dismiss(n.id)} className="opacity-60 hover:opacity-100 transition-opacity flex-shrink-0">
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </motion.div>
            )
          })}
        </AnimatePresence>
      </div>
    </NotificationContext.Provider>
  )
}

export const useNotifications = () => {
  const ctx = useContext(NotificationContext)
  if (!ctx) throw new Error('useNotifications must be used within NotificationProvider')
  return ctx
}
