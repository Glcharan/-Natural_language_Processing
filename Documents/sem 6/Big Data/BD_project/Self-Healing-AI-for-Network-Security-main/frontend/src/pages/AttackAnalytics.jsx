import { useState, useEffect, useCallback } from 'react'
import { motion } from 'framer-motion'
import { BarChart3, Clock, RefreshCw, TrendingUp, Shield, Zap } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  LineChart, Line, Legend, Cell, PieChart, Pie,
} from 'recharts'
import api from '../services/api'
import { useWebSocket } from '../websocket/useWebSocket'
import LoadingSpinner from '../components/LoadingSpinner'
import { format } from 'date-fns'

const ATTACK_COLORS = {
  'DDoS':                      '#ff3366',
  'DoS Hulk':                  '#ff6b35',
  'DoS GoldenEye':             '#ff8c00',
  'DoS slowloris':             '#ffa500',
  'DoS Slowhttptest':          '#ffb347',
  'PortScan':                  '#ffd700',
  'FTP-Patator':               '#00d4ff',
  'SSH-Patator':               '#00b4d8',
  'Bot':                       '#8b5cf6',
  'Web Attack Brute Force':    '#a855f7',
  'Web Attack XSS':            '#c084fc',
  'Web Attack Sql Injection':  '#e879f9',
  'Infiltration':              '#ef4444',
  'Heartbleed':                '#dc2626',
}
const COLOR_LIST = Object.values(ATTACK_COLORS)

const SEVERITY_COLORS = {
  CRITICAL: '#ff3366', HIGH: '#ff8c00', MEDIUM: '#ffd700', INFO: '#00d4ff',
}

const CHART_TOOLTIP = {
  contentStyle: {
    background: 'var(--cyber-card)',
    border: '1px solid var(--cyber-border)',
    borderRadius: 8,
    color: 'var(--cyber-text)',
    fontSize: 12,
  },
}

const TIME_RANGES = [
  { label: '1h',  hours: 1   },
  { label: '6h',  hours: 6   },
  { label: '24h', hours: 24  },
  { label: '7d',  hours: 168 },
]

function shortLabel(label) {
  return label
    .replace('Web Attack ', 'Web/')
    .replace('DoS Slowhttptest', 'DoS/Slow')
    .replace('DoS slowloris', 'DoS/Loris')
    .replace('DoS GoldenEye', 'DoS/GE')
    .replace('DoS Hulk', 'DoS/Hulk')
    .replace('FTP-Patator', 'FTP-Pat')
    .replace('SSH-Patator', 'SSH-Pat')
}

export default function AttackAnalytics() {
  const [stats, setStats]         = useState(null)
  const [timeline, setTimeline]   = useState([])
  const [loading, setLoading]     = useState(true)
  const [timeRange, setTimeRange] = useState(24)
  const [tlLoading, setTlLoading] = useState(false)
  const [lastRefresh, setLastRefresh] = useState(null)

  const fetchStats = useCallback(async (silent = false) => {
    try {
      const res = await api.get('/api/dashboard/stats')
      setStats(res.data)
    } catch {}
    finally { if (!silent) setLoading(false) }
  }, [])

  const fetchTimeline = useCallback(async () => {
    setTlLoading(true)
    try {
      const res = await api.get(`/api/threats/attack-timeline?hours=${timeRange}`)
      const raw = res.data.timeline || []
      const buckets = {}
      raw.forEach(({ time, label, count }) => {
        if (!buckets[time]) buckets[time] = { time }
        buckets[time][label] = (buckets[time][label] || 0) + count
      })
      setTimeline(Object.values(buckets).sort((a, b) => a.time.localeCompare(b.time)))
      setLastRefresh(new Date())
    } catch {}
    finally { setTlLoading(false) }
  }, [timeRange])

  useEffect(() => { fetchStats() }, [fetchStats])
  useEffect(() => { fetchTimeline() }, [fetchTimeline])

  // Live stats refresh via WebSocket
  useWebSocket('/ws/live', {
    onMessage: (data) => {
      if (data.type === 'live_update') fetchStats(true)
    },
  })

  // Auto-refresh timeline every 30s
  useEffect(() => {
    const id = setInterval(fetchTimeline, 30000)
    return () => clearInterval(id)
  }, [fetchTimeline])

  if (loading) return <LoadingSpinner text="Loading analytics…" />

  const attackBarData = (stats?.attack_types || []).map(a => ({
    ...a,
    shortLabel: shortLabel(a.label),
  }))
  const severityData = stats?.severity_dist || []
  const attackLabels = [...new Set(
    timeline.flatMap(b => Object.keys(b).filter(k => k !== 'time'))
  )]
  const totalAttacks = attackBarData.reduce((s, x) => s + x.count, 0)

  const radarData = attackBarData.slice(0, 8).map(a => ({
    subject:  shortLabel(a.label),
    count:    a.count,
    fullMark: Math.max(...attackBarData.map(x => x.count), 1),
  }))

  const kpis = [
    { label: 'Total Attacks',  value: (stats?.total_attacks ?? 0).toLocaleString(), icon: TrendingUp, color: '#ff3366' },
    { label: 'Active Alerts',  value: (stats?.total_alerts  ?? 0).toLocaleString(), icon: Shield,     color: '#ff8c00' },
    { label: 'Anomalies',      value: (stats?.anomalies     ?? 0).toLocaleString(), icon: Zap,        color: '#ffd700' },
    { label: 'Attack Rate',    value: `${stats?.attack_rate ?? 0}%`,                icon: BarChart3,  color: '#00d4ff' },
  ]

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>Attack Analytics</h1>
          <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
            Deep analysis of detected attack patterns
            {lastRefresh && (
              <span className="ml-2 opacity-60">· {format(lastRefresh, 'HH:mm:ss')}</span>
            )}
          </p>
        </div>
        <button
          onClick={() => { fetchStats(); fetchTimeline() }}
          className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono transition-all"
          style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)', color: 'var(--cyber-cyan)' }}
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="glass rounded-xl p-4 border text-center"
            style={{ borderColor: 'var(--glass-border)' }}>
            <div className="flex items-center justify-center gap-2 mb-2">
              <Icon className="w-4 h-4" style={{ color }} />
              <p className="text-xs font-mono uppercase" style={{ color: 'var(--cyber-muted)' }}>{label}</p>
            </div>
            <p className="text-2xl font-bold font-mono" style={{ color }}>{value}</p>
          </div>
        ))}
      </div>

      {/* Attack Timeline */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
          <h2 className="text-sm font-semibold flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
            <Clock className="w-4 h-4 text-orange-400" />
            Attack Timeline
          </h2>
          <div className="flex items-center gap-1">
            {TIME_RANGES.map(r => (
              <button key={r.hours} onClick={() => setTimeRange(r.hours)}
                className="px-3 py-1 rounded text-xs font-mono transition-all border"
                style={timeRange === r.hours
                  ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)', borderColor: 'var(--cyber-cyan)', fontWeight: 700 }
                  : { background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }
                }>
                {r.label}
              </button>
            ))}
          </div>
        </div>
        {tlLoading ? (
          <div className="h-56 flex items-center justify-center">
            <LoadingSpinner size="sm" text="Loading timeline…" />
          </div>
        ) : timeline.length === 0 ? (
          <div className="h-56 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
            No attack data in this time range
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={timeline} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--cyber-border)" />
              <XAxis dataKey="time" tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }}
                tickFormatter={v => {
                  try { return format(new Date(v), timeRange <= 48 ? 'HH:mm' : 'MM/dd') }
                  catch { return v }
                }}
              />
              <YAxis tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }} />
              <Tooltip {...CHART_TOOLTIP}
                labelFormatter={v => { try { return format(new Date(v), 'yyyy-MM-dd HH:mm') } catch { return v } }}
              />
              <Legend wrapperStyle={{ fontSize: 10, color: 'var(--cyber-muted)' }}
                formatter={v => shortLabel(v)} />
              {attackLabels.map((label, i) => (
                <Line key={label} type="monotone" dataKey={label}
                  stroke={ATTACK_COLORS[label] || COLOR_LIST[i % COLOR_LIST.length]}
                  strokeWidth={2} dot={false} name={label} />
              ))}
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Bar chart + Severity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        <div className="lg:col-span-2 glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
          <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
            <BarChart3 className="w-4 h-4 text-orange-400" />
            Attack Type Frequency
          </h2>
          {attackBarData.length === 0 ? (
            <div className="h-48 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>No data yet</div>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={attackBarData} margin={{ top: 5, right: 10, bottom: 50, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--cyber-border)" />
                <XAxis dataKey="shortLabel" tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }}
                  angle={-35} textAnchor="end" interval={0} />
                <YAxis tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }} />
                <Tooltip {...CHART_TOOLTIP}
                  formatter={(val, _name, props) => [val.toLocaleString(), props.payload.label]} />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {attackBarData.map((a, i) => (
                    <Cell key={i} fill={ATTACK_COLORS[a.label] || COLOR_LIST[i % COLOR_LIST.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
          <h2 className="text-sm font-semibold mb-4" style={{ color: 'var(--cyber-text)' }}>Severity Distribution</h2>
          {severityData.length === 0 ? (
            <div className="h-48 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>No data yet</div>
          ) : (
            <>
              <ResponsiveContainer width="100%" height={160}>
                <PieChart>
                  <Pie data={severityData} dataKey="count" nameKey="severity"
                    cx="50%" cy="50%" outerRadius={65} paddingAngle={3}>
                    {severityData.map((s, i) => (
                      <Cell key={i} fill={SEVERITY_COLORS[s.severity] || '#8b5cf6'} />
                    ))}
                  </Pie>
                  <Tooltip {...CHART_TOOLTIP} />
                </PieChart>
              </ResponsiveContainer>
              <div className="space-y-2 mt-3">
                {severityData.map((s, i) => {
                  const color = SEVERITY_COLORS[s.severity] || '#8b5cf6'
                  const total = severityData.reduce((acc, x) => acc + x.count, 0)
                  const pct = total > 0 ? ((s.count / total) * 100).toFixed(0) : 0
                  return (
                    <div key={i} className="flex items-center justify-between text-xs font-mono">
                      <div className="flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full" style={{ background: color }} />
                        <span style={{ color: 'var(--cyber-muted)' }}>{s.severity}</span>
                      </div>
                      <span className="font-bold" style={{ color }}>{s.count} <span className="opacity-50">({pct}%)</span></span>
                    </div>
                  )
                })}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Radar + Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
          <h2 className="text-sm font-semibold mb-4" style={{ color: 'var(--cyber-text)' }}>Attack Pattern Radar</h2>
          {radarData.length === 0 ? (
            <div className="h-48 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>No data yet</div>
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="var(--cyber-border)" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }} />
                <PolarRadiusAxis tick={{ fill: 'var(--cyber-muted)', fontSize: 9 }} />
                <Radar name="Attacks" dataKey="count"
                  stroke="var(--cyber-cyan)" fill="var(--cyber-cyan)" fillOpacity={0.25} />
                <Tooltip {...CHART_TOOLTIP} />
              </RadarChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
          <div className="p-4 border-b" style={{ borderColor: 'var(--cyber-border)' }}>
            <h2 className="text-sm font-semibold" style={{ color: 'var(--cyber-text)' }}>Attack Summary</h2>
          </div>
          <div className="overflow-y-auto max-h-72">
            {attackBarData.length === 0 ? (
              <div className="text-center py-10 text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>No attack data yet</div>
            ) : (
              <table className="w-full text-xs font-mono">
                <thead className="sticky top-0" style={{ background: 'var(--cyber-surface)' }}>
                  <tr className="border-b" style={{ borderColor: 'var(--cyber-border)' }}>
                    {['Attack Type', 'Count', 'Share', ''].map(h => (
                      <th key={h} className="px-4 py-2 text-left" style={{ color: 'var(--cyber-muted)' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {attackBarData.map((a, i) => {
                    const pct = totalAttacks > 0 ? (a.count / totalAttacks * 100).toFixed(1) : 0
                    const color = ATTACK_COLORS[a.label] || COLOR_LIST[i % COLOR_LIST.length]
                    return (
                      <tr key={i} className="border-b transition-colors"
                        style={{ borderColor: 'var(--cyber-border)' }}
                        onMouseEnter={e => e.currentTarget.style.background = 'var(--cyber-surface)'}
                        onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                      >
                        <td className="px-4 py-2.5 font-bold" style={{ color }}>{a.label}</td>
                        <td className="px-4 py-2.5" style={{ color: 'var(--cyber-text)' }}>{a.count.toLocaleString()}</td>
                        <td className="px-4 py-2.5" style={{ color: 'var(--cyber-muted)' }}>{pct}%</td>
                        <td className="px-4 py-2.5 w-24">
                          <div className="w-full h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--cyber-border)' }}>
                            <motion.div
                              initial={{ width: 0 }}
                              animate={{ width: `${pct}%` }}
                              transition={{ duration: 0.8, delay: i * 0.05 }}
                              className="h-full rounded-full"
                              style={{ background: color }}
                            />
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
