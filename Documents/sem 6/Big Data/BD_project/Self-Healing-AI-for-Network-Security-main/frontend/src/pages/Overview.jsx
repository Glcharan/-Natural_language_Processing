import { motion } from 'framer-motion'
import {
  Activity, Shield, AlertTriangle, Zap, Eye, TrendingUp, Lock, Bell
} from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend, ComposedChart, Bar
} from 'recharts'
import StatCard from '../components/StatCard'
import { useStats, useTimeline } from '../hooks/useStats'
import { useWebSocket } from '../websocket/useWebSocket'
import { useState } from 'react'
import { format } from 'date-fns'

const ATTACK_COLORS = {
  DDoS:         '#ff3366',
  DoS:          '#ff6b35',
  PortScan:     '#ffd700',
  BruteForce:   '#ff8c00',
  WebAttack:    '#8b5cf6',
  Infiltration: '#ef4444',
  Botnet:       '#f97316',
  Heartbleed:   '#dc2626',
  BENIGN:       '#00ff88',
}

const SEVERITY_COLORS = {
  CRITICAL: '#ff3366',
  HIGH:     '#ff8c00',
  MEDIUM:   '#ffd700',
  INFO:     '#00d4ff',
}

function SeverityPill({ severity }) {
  const color = SEVERITY_COLORS[(severity || '').toUpperCase()] || '#00d4ff'
  return (
    <span className="px-2 py-0.5 rounded text-xs font-bold font-mono"
      style={{ background: color + '22', border: `1px solid ${color}66`, color }}>
      {severity}
    </span>
  )
}

export default function Overview() {
  const { stats, loading, refetch } = useStats(5000)
  const { data: timeline } = useTimeline(24, 5000)  // refresh every 5s
  const [liveAlerts, setLiveAlerts] = useState([])

  // Update stats in real-time from the WebSocket feed (every 2s)
  useWebSocket('/ws/live', {
    onMessage: (data) => {
      if (data.type === 'live_update') {
        // Refresh the REST stats so KPI cards stay in sync
        refetch()
        if (data.alerts?.length) setLiveAlerts(data.alerts.slice(0, 8))
      }
    },
  })

  const pieData = stats?.attack_types?.slice(0, 8).map(a => ({
    name:  a.label,
    value: a.count,
  })) || []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>Security Overview</h1>
          <p className="text-sm mt-0.5 font-mono" style={{ color: 'var(--cyber-muted)' }}>
            Real-time threat intelligence dashboard
          </p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg"
          style={{ background: 'rgba(0,255,136,0.1)', border: '1px solid rgba(0,255,136,0.3)' }}>
          <span className="w-2 h-2 rounded-full animate-pulse" style={{ background: 'var(--cyber-green)' }} />
          <span className="text-xs font-mono" style={{ color: 'var(--cyber-green)' }}>MONITORING ACTIVE</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Packets"      value={stats?.total_packets}   icon={Activity}      color="cyan"   loading={loading} />
        <StatCard title="Attacks Detected"   value={stats?.total_attacks}   icon={AlertTriangle} color="red"    loading={loading} />
        <StatCard title="Active Alerts"      value={stats?.total_alerts}    icon={Bell}          color="orange" loading={loading} />
        <StatCard title="Blocked IPs"        value={stats?.blocked_ips}     icon={Lock}          color="purple" loading={loading} />
        <StatCard title="Healing Actions"    value={stats?.healing_actions} icon={Zap}           color="green"  loading={loading} />
        <StatCard title="Zero-Day Anomalies" value={stats?.anomalies}       icon={Eye}           color="yellow" loading={loading} />
        <StatCard title="Attack Rate"        value={`${stats?.attack_rate ?? 0}%`} icon={TrendingUp} color="red" loading={loading} />
        <StatCard title="Self-Healing"       value={stats?.healing_actions > 0 ? 'ACTIVE' : 'STANDBY'} icon={Shield} color="cyan" loading={loading} />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Traffic timeline */}
        <div className="lg:col-span-2 glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
          <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
            <Activity className="w-4 h-4" style={{ color: 'var(--cyber-cyan)' }} />
            Traffic Volume (24h)
          </h2>
          {timeline.length === 0 ? (
            <div className="h-48 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
              Waiting for traffic data…
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <ComposedChart data={timeline}>
                <defs>
                  <linearGradient id="gradBenign" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#00ff88" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#00ff88" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gradAttack" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#ff3366" stopOpacity={0.5} />
                    <stop offset="95%" stopColor="#ff3366" stopOpacity={0.1} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--cyber-border)" />
                <XAxis dataKey="time" tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }}
                  tickFormatter={v => v ? format(new Date(v), 'HH:mm') : ''} />
                {/* Left Y-axis for benign (large numbers) */}
                <YAxis yAxisId="left" tick={{ fill: '#00ff88', fontSize: 10 }} />
                {/* Right Y-axis for attacks (small numbers) — own scale so red line is visible */}
                <YAxis yAxisId="right" orientation="right" tick={{ fill: '#ff3366', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ background: 'var(--cyber-card)', border: '1px solid var(--cyber-border)', borderRadius: 8, color: 'var(--cyber-text)' }}
                  labelFormatter={v => { try { return format(new Date(v), 'HH:mm') } catch { return v } }}
                />
                <Legend wrapperStyle={{ fontSize: 11, color: 'var(--cyber-muted)' }} />
                <Area yAxisId="left"  type="monotone" dataKey="benign"  stroke="#00ff88" fill="url(#gradBenign)" strokeWidth={2} name="Benign" />
                <Area yAxisId="right" type="monotone" dataKey="attacks" stroke="#ff3366" fill="url(#gradAttack)" strokeWidth={2.5} name="Attacks" />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Attack type pie */}
        <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
          <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
            <Shield className="w-4 h-4 text-red-400" />
            Attack Distribution
          </h2>
          {pieData.length === 0 ? (
            <div className="h-48 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
              No attacks detected yet
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={80}
                  dataKey="value" nameKey="name" paddingAngle={3}>
                  {pieData.map((entry, i) => (
                    <Cell key={i} fill={ATTACK_COLORS[entry.name] || '#8b5cf6'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: 'var(--cyber-card)', border: '1px solid var(--cyber-border)', borderRadius: 8 }} />
                <Legend wrapperStyle={{ fontSize: 11, color: 'var(--cyber-muted)' }} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Live alerts */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
          <AlertTriangle className="w-4 h-4 text-orange-400" />
          Live Security Alerts
          <span className="ml-auto text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>Auto-updating</span>
        </h2>
        {liveAlerts.length === 0 ? (
          <p className="text-sm font-mono text-center py-6" style={{ color: 'var(--cyber-muted)' }}>
            No alerts yet. System is monitoring…
          </p>
        ) : (
          <div className="space-y-2">
            {liveAlerts.map((alert, i) => (
              <motion.div key={i}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
                className="flex items-center gap-3 p-3 rounded-lg border"
                style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)' }}
              >
                <SeverityPill severity={alert.severity} />
                <span className="text-sm font-mono font-bold" style={{ color: 'var(--cyber-cyan)' }}>{alert.attack_type}</span>
                <span className="text-xs" style={{ color: 'var(--cyber-muted)' }}>{alert.source_ip} → {alert.dest_ip}</span>
                <span className="ml-auto text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>
                  {alert.confidence ? `${(alert.confidence * 100).toFixed(1)}%` : ''}
                </span>
                <span className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>
                  {alert.timestamp ? alert.timestamp.slice(11, 19) : ''}
                </span>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
