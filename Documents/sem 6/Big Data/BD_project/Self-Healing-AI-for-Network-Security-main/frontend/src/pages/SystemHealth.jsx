import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { HeartPulse, Cpu, HardDrive, Wifi, RefreshCw } from 'lucide-react'
import {
  RadialBarChart, RadialBar, ResponsiveContainer,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from 'recharts'
import { useSystemHealth, useServiceStatus } from '../hooks/useStats'
import LoadingSpinner from '../components/LoadingSpinner'
import { format } from 'date-fns'

const STATUS_DOT = {
  online:   { color: '#00ff88', pulse: true  },
  active:   { color: '#00d4ff', pulse: true  },
  standby:  { color: '#ffd700', pulse: false },
  loading:  { color: '#ff8c00', pulse: true  },
  checking: { color: '#ff8c00', pulse: true  },
  offline:  { color: '#ff3366', pulse: false },
}

function GaugeCard({ title, value, max = 100, color, icon: Icon, unit = '%' }) {
  const pct = Math.min((value / max) * 100, 100)
  const statusColor =
    pct >= 90 ? '#ff3366' : pct >= 70 ? '#ff8c00' : pct >= 50 ? '#ffd700' : '#00ff88'
  const statusLabel =
    pct >= 90 ? 'CRITICAL' : pct >= 70 ? 'HIGH' : pct >= 50 ? 'MODERATE' : 'NORMAL'

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      className="glass rounded-xl p-5 border text-center"
      style={{ borderColor: 'var(--glass-border)' }}
    >
      <div className="flex items-center justify-center gap-2 mb-3">
        <Icon className="w-4 h-4" style={{ color }} />
        <h3 className="text-sm font-semibold" style={{ color: 'var(--cyber-text)' }}>{title}</h3>
      </div>
      <div className="relative w-32 h-32 mx-auto">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart cx="50%" cy="50%" innerRadius="60%" outerRadius="90%"
            startAngle={180} endAngle={0}
            data={[{ value: pct, fill: statusColor }]}>
            <RadialBar dataKey="value" cornerRadius={4} />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-2xl font-bold font-mono" style={{ color: statusColor }}>
            {typeof value === 'number' ? value.toFixed(1) : value}{unit}
          </span>
        </div>
      </div>
      <p className="text-xs font-mono mt-2" style={{ color: statusColor }}>{statusLabel}</p>
    </motion.div>
  )
}

const MAX_HISTORY = 30

export default function SystemHealth() {
  const { health, loading }           = useSystemHealth()
  const { services, loading: svcLoad } = useServiceStatus()
  const [history, setHistory]         = useState([])

  // Build rolling history for trend chart
  useEffect(() => {
    if (!health) return
    setHistory(prev => [
      ...prev,
      {
        time:   format(new Date(), 'HH:mm:ss'),
        cpu:    health.cpu_percent    || 0,
        memory: health.memory_percent || 0,
        disk:   health.disk_percent   || 0,
      },
    ].slice(-MAX_HISTORY))
  }, [health])

  if (loading && !health) return <LoadingSpinner text="Loading system metrics…" />

  const netIO = health?.network_io || {}

  const serviceList = Object.entries(services).length > 0
    ? Object.entries(services)
    : [
        ['FastAPI Backend',  'checking'],
        ['MongoDB',          'checking'],
        ['Kafka Broker',     'checking'],
        ['Spark Streaming',  'checking'],
        ['AI Models',        'checking'],
        ['WebSocket Server', 'checking'],
        ['Packet Sniffer',   'checking'],
        ['Self-Healing',     'checking'],
      ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>System Health</h1>
        <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>Real-time server resource monitoring</p>
      </div>

      {/* Gauges */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <GaugeCard title="CPU Usage"    value={health?.cpu_percent    || 0} color="#00d4ff" icon={Cpu}        />
        <GaugeCard title="Memory"       value={health?.memory_percent || 0} color="#8b5cf6" icon={HeartPulse} />
        <GaugeCard title="Disk Usage"   value={health?.disk_percent   || 0} color="#ff8c00" icon={HardDrive}  />
        <GaugeCard title="Network Load"
          value={Math.min((netIO.bytes_sent || 0) / 1e6, 100)}
          color="#00ff88" icon={Wifi} unit=" MB" max={100} />
      </div>

      {/* Historical trend chart */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
          <Cpu className="w-4 h-4" style={{ color: 'var(--cyber-cyan)' }} />
          Resource Usage Trend (last {MAX_HISTORY} samples)
        </h2>
        {history.length < 2 ? (
          <div className="h-40 flex items-center justify-center text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
            Collecting data…
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={history}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--cyber-border)" />
              <XAxis dataKey="time" tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }} />
              <YAxis domain={[0, 100]} tick={{ fill: 'var(--cyber-muted)', fontSize: 10 }} unit="%" />
              <Tooltip contentStyle={{ background: 'var(--cyber-card)', border: '1px solid var(--cyber-border)', borderRadius: 8, color: 'var(--cyber-text)' }} />
              <Legend wrapperStyle={{ fontSize: 11, color: 'var(--cyber-muted)' }} />
              <Line type="monotone" dataKey="cpu"    stroke="#00d4ff" strokeWidth={2} dot={false} name="CPU" />
              <Line type="monotone" dataKey="memory" stroke="#8b5cf6" strokeWidth={2} dot={false} name="Memory" />
              <Line type="monotone" dataKey="disk"   stroke="#ff8c00" strokeWidth={2} dot={false} name="Disk" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Network IO */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <h2 className="text-sm font-semibold mb-4 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
          <Wifi className="w-4 h-4" style={{ color: 'var(--cyber-green)' }} />
          Network I/O Statistics
        </h2>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Bytes Sent',     value: ((netIO.bytes_sent  || 0) / 1e6).toFixed(2) + ' MB' },
            { label: 'Bytes Received', value: ((netIO.bytes_recv  || 0) / 1e6).toFixed(2) + ' MB' },
            { label: 'Packets Sent',   value: (netIO.packets_sent || 0).toLocaleString() },
            { label: 'Packets Recv',   value: (netIO.packets_recv || 0).toLocaleString() },
            { label: 'Errors In',      value: netIO.errin   || 0 },
            { label: 'Errors Out',     value: netIO.errout  || 0 },
            { label: 'Drop In',        value: netIO.dropin  || 0 },
            { label: 'Drop Out',       value: netIO.dropout || 0 },
          ].map(item => (
            <div key={item.label} className="rounded-lg p-3 border"
              style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)' }}>
              <p className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>{item.label}</p>
              <p className="text-lg font-bold font-mono mt-1" style={{ color: 'var(--cyber-cyan)' }}>{item.value}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Service Status – live from backend */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold" style={{ color: 'var(--cyber-text)' }}>Service Status</h2>
          {svcLoad && <RefreshCw className="w-3.5 h-3.5 animate-spin" style={{ color: 'var(--cyber-muted)' }} />}
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {serviceList.map(([name, status]) => {
            const dot = STATUS_DOT[status] || STATUS_DOT.checking
            return (
              <div key={name} className="flex items-center gap-2 p-3 rounded-lg border"
                style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)' }}>
                <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dot.pulse ? 'animate-pulse' : ''}`}
                  style={{ background: dot.color }} />
                <div>
                  <p className="text-xs font-medium" style={{ color: 'var(--cyber-text)' }}>{name}</p>
                  <p className="text-xs capitalize font-mono" style={{ color: dot.color }}>{status}</p>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
