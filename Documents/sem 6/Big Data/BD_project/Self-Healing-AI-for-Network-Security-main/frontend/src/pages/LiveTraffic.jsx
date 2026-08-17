import { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Activity, Wifi, WifiOff } from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from 'recharts'
import { useWebSocket } from '../websocket/useWebSocket'
import { format } from 'date-fns'

const SEVERITY_COLORS = {
  CRITICAL: '#ff3366', HIGH: '#ff8c00', MEDIUM: '#ffd700', INFO: '#00d4ff', BENIGN: '#00ff88',
}

function SeverityPill({ severity }) {
  const color = SEVERITY_COLORS[(severity || '').toUpperCase()] || '#00d4ff'
  return (
    <span className="px-1.5 py-0.5 rounded text-[10px] font-bold font-mono"
      style={{ background: color + '22', border: `1px solid ${color}55`, color }}>
      {severity || '—'}
    </span>
  )
}

export default function LiveTraffic() {
  const [packets, setPackets]     = useState([])
  const [chartData, setChartData] = useState([])
  const [stats, setStats]         = useState({ total_packets: 0, total_attacks: 0, attack_rate: 0 })
  const prevStatsRef = useRef({ total_packets: 0, total_attacks: 0 })
  const initializedRef = useRef(false)

  const { status } = useWebSocket('/ws/live', {
    onMessage: (data) => {
      if (data.type === 'live_update') {
        if (data.predictions?.length) {
          setPackets(prev => [...data.predictions, ...prev].slice(0, 100))
        }
        if (data.stats) {
          setStats(data.stats)

          // Skip first tick — seed prevStatsRef with current values to avoid spike
          if (!initializedRef.current) {
            prevStatsRef.current.total_packets = data.stats.total_packets || 0
            prevStatsRef.current.total_attacks = data.stats.total_attacks || 0
            initializedRef.current = true
            return
          }

          // Compute per-tick deltas so both lines stay on comparable scales
          const deltaTotal   = Math.max(0, (data.stats.total_packets || 0) - prevStatsRef.current.total_packets)
          const deltaAttacks = Math.max(0, (data.stats.total_attacks || 0) - prevStatsRef.current.total_attacks)
          prevStatsRef.current.total_packets = data.stats.total_packets || 0
          prevStatsRef.current.total_attacks = data.stats.total_attacks || 0

          setChartData(prev => [
            ...prev,
            {
              time:    format(new Date(), 'HH:mm:ss'),
              total:   deltaTotal,
              attacks: deltaAttacks,
            },
          ].slice(-30))
        }
      }
    },
  })

  const isConnected = status === 'connected'

  return (
    <div className="space-y-6">

      {/* ── Header ────────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>Live Traffic Monitor</h1>
          <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>Real-time network packet analysis</p>
        </div>

        <div className="flex items-center gap-3">
          {/* WebSocket status pill */}
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-mono"
            style={{
              background: isConnected ? 'rgba(0,255,136,0.1)' : 'rgba(255,51,102,0.1)',
              border: `1px solid ${isConnected ? '#00ff8844' : '#ff336644'}`,
              color: isConnected ? '#00ff88' : '#ff3366',
            }}>
            {isConnected
              ? <><Wifi className="w-3 h-3" /> LIVE</>
              : <><WifiOff className="w-3 h-3" /> RECONNECTING…</>}
          </div>

          {/* Pulsing dot — always visible when connected */}
          {isConnected && (
            <motion.span
              className="w-2.5 h-2.5 rounded-full"
              style={{ background: '#00ff88' }}
              animate={{ opacity: [1, 0.2, 1] }}
              transition={{ duration: 1, repeat: Infinity }}
            />
          )}
        </div>
      </div>

      {/* ── Stats row ─────────────────────────────────────────────────────── */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: 'Total Packets', value: stats.total_packets?.toLocaleString() || '0', color: 'var(--cyber-cyan)' },
          { label: 'Attacks',       value: stats.total_attacks?.toLocaleString() || '0', color: '#f87171' },
          { label: 'Attack Rate',   value: `${stats.attack_rate || 0}%`,                 color: '#fb923c' },
        ].map(s => (
          <div key={s.label} className="glass rounded-xl p-4 border text-center" style={{ borderColor: 'var(--glass-border)' }}>
            <p className="text-xs font-mono uppercase" style={{ color: 'var(--cyber-muted)' }}>{s.label}</p>
            <p className="text-2xl font-bold font-mono mt-1" style={{ color: s.color }}>{s.value}</p>
          </div>
        ))}
      </div>

      {/* ── Chart ─────────────────────────────────────────────────────────── */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
          <Activity className="w-4 h-4" style={{ color: 'var(--cyber-cyan)' }} />
          Real-Time Traffic (last 30 updates)
        </h2>
        {chartData.length < 2 ? (
          <div className="h-48 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
            {isConnected ? 'Collecting data…' : 'Connecting to WebSocket…'}
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={chartData} margin={{ top: 10, right: 20, bottom: 0, left: 0 }}>
              <defs>
                <linearGradient id="gradTotal" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#00d4ff" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#00d4ff" stopOpacity={0.02} />
                </linearGradient>
                <linearGradient id="gradAtk" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%"  stopColor="#ff3366" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#ff3366" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--cyber-border)" />
              <XAxis
                dataKey="time"
                tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }}
                interval="preserveStartEnd"
              />
              <YAxis tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }} />
              <Tooltip
                contentStyle={{
                  background: 'var(--cyber-card)',
                  border: '1px solid var(--cyber-border)',
                  borderRadius: 8,
                  color: 'var(--cyber-text)',
                  fontSize: 12,
                }}
              />
              <Legend wrapperStyle={{ fontSize: 11, color: 'var(--cyber-muted)', paddingTop: 8 }} />
              <Area
                type="monotone"
                dataKey="total"
                stroke="#00d4ff"
                strokeWidth={2}
                fill="url(#gradTotal)"
                dot={false}
                name="Packets / tick"
              />
              <Area
                type="monotone"
                dataKey="attacks"
                stroke="#ff3366"
                strokeWidth={2}
                fill="url(#gradAtk)"
                dot={false}
                name="Attacks / tick"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* ── Packet feed table ─────────────────────────────────────────────── */}
      <div className="glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
        <div className="p-4 border-b flex items-center justify-between" style={{ borderColor: 'var(--cyber-border)' }}>
          <h2 className="text-sm font-semibold" style={{ color: 'var(--cyber-text)' }}>Live Packet Feed</h2>
          <div className="flex items-center gap-3">
            {isConnected && (
              <motion.span
                className="w-2 h-2 rounded-full"
                style={{ background: '#00ff88' }}
                animate={{ opacity: [1, 0.2, 1] }}
                transition={{ duration: 1, repeat: Infinity }}
              />
            )}
            <span className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>{packets.length} packets</span>
          </div>
        </div>

        <div className="overflow-x-auto max-h-[50vh] overflow-y-auto">
          <table className="w-full text-xs font-mono">
            <thead className="sticky top-0" style={{ background: 'var(--cyber-surface)' }}>
              <tr className="border-b" style={{ borderColor: 'var(--cyber-border)' }}>
                {['Time', 'Source IP', 'Dest IP', 'Label', 'Confidence', 'Anomaly', 'Severity'].map(h => (
                  <th key={h} className="px-4 py-2 text-left uppercase tracking-wider" style={{ color: 'var(--cyber-muted)' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              <AnimatePresence>
                {packets.map((p, i) => (
                  <motion.tr
                    key={`${p.source_ip}-${p.timestamp}-${i}`}
                    initial={{ opacity: 0, backgroundColor: 'rgba(0,212,255,0.08)' }}
                    animate={{ opacity: 1, backgroundColor: 'transparent' }}
                    transition={{ duration: 0.5 }}
                    className="border-b"
                    style={{ borderColor: 'var(--cyber-border)' }}
                    onMouseEnter={e => e.currentTarget.style.background = 'var(--cyber-surface)'}
                    onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                  >
                    <td className="px-4 py-2" style={{ color: 'var(--cyber-muted)' }}>{p.timestamp?.slice(11, 19) || '—'}</td>
                    <td className="px-4 py-2" style={{ color: 'var(--cyber-cyan)' }}>{p.source_ip || '—'}</td>
                    <td className="px-4 py-2" style={{ color: 'var(--cyber-text)' }}>{p.dest_ip || '—'}</td>
                    <td className="px-4 py-2">
                      <span style={{ color: p.label === 'BENIGN' ? 'var(--cyber-green)' : '#f87171', fontWeight: p.label !== 'BENIGN' ? 700 : 400 }}>
                        {p.label || '—'}
                      </span>
                    </td>
                    <td className="px-4 py-2" style={{ color: 'var(--cyber-muted)' }}>
                      {p.confidence ? `${(p.confidence * 100).toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-4 py-2">
                      {p.is_anomaly
                        ? <span className="text-yellow-400 font-bold">YES</span>
                        : <span style={{ color: 'var(--cyber-muted)' }}>NO</span>}
                    </td>
                    <td className="px-4 py-2"><SeverityPill severity={p.severity} /></td>
                  </motion.tr>
                ))}
              </AnimatePresence>
            </tbody>
          </table>

          {packets.length === 0 && (
            <div className="text-center py-12 text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
              {isConnected ? 'Waiting for live traffic data…' : 'Connecting to WebSocket…'}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
