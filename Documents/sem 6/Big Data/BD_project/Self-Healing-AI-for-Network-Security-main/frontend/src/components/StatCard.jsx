import { motion } from 'framer-motion'

const COLOR_MAP = {
  cyan:   { border: 'rgba(0,212,255,0.3)',   bg: 'rgba(0,212,255,0.1)',   text: '#00d4ff',  glow: '0 0 15px rgba(0,212,255,0.3)'  },
  green:  { border: 'rgba(0,255,136,0.3)',   bg: 'rgba(0,255,136,0.1)',   text: '#00ff88',  glow: '0 0 15px rgba(0,255,136,0.3)'  },
  red:    { border: 'rgba(255,51,102,0.3)',   bg: 'rgba(255,51,102,0.1)',  text: '#ff3366',  glow: '0 0 15px rgba(255,51,102,0.3)' },
  orange: { border: 'rgba(255,140,0,0.3)',    bg: 'rgba(255,140,0,0.1)',   text: '#ff8c00',  glow: '0 0 15px rgba(255,140,0,0.3)'  },
  purple: { border: 'rgba(139,92,246,0.3)',   bg: 'rgba(139,92,246,0.1)',  text: '#8b5cf6',  glow: '' },
  yellow: { border: 'rgba(255,215,0,0.3)',    bg: 'rgba(255,215,0,0.1)',   text: '#ffd700',  glow: '' },
}

export default function StatCard({ title, value, subtitle, icon: Icon, color = 'cyan', trend, loading }) {
  const c = COLOR_MAP[color] || COLOR_MAP.cyan

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: 1.02, y: -2 }}
      className="glass rounded-xl p-5 transition-all duration-300"
      style={{
        border: `1px solid ${c.border}`,
        boxShadow: c.glow || undefined,
      }}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-xs font-mono uppercase tracking-wider mb-1" style={{ color: 'var(--cyber-muted)' }}>
            {title}
          </p>
          {loading ? (
            <div className="h-8 w-24 rounded animate-pulse" style={{ background: 'var(--cyber-border)' }} />
          ) : (
            <p className="text-3xl font-bold font-mono" style={{ color: c.text }}>
              {typeof value === 'number' ? value.toLocaleString() : (value ?? '—')}
            </p>
          )}
          {subtitle && (
            <p className="text-xs mt-1" style={{ color: 'var(--cyber-muted)' }}>{subtitle}</p>
          )}
          {trend !== undefined && (
            <p className="text-xs mt-1 font-mono" style={{ color: trend >= 0 ? '#ff3366' : '#00ff88' }}>
              {trend >= 0 ? '▲' : '▼'} {Math.abs(trend)}% vs last hour
            </p>
          )}
        </div>
        {Icon && (
          <div className="w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0"
            style={{ background: c.bg }}>
            <Icon className="w-5 h-5" style={{ color: c.text }} />
          </div>
        )}
      </div>
    </motion.div>
  )
}
