import { useState, useEffect, useCallback, useRef } from 'react'
import { motion } from 'framer-motion'
import { FileText, RefreshCw, Download, Search, X, Clock } from 'lucide-react'
import api from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import toast from 'react-hot-toast'

const TYPE_COLORS = {
  prediction: { color: 'var(--cyber-cyan)',  label: 'PREDICTION' },
  alert:      { color: '#f87171',            label: 'ALERT'      },
  healing:    { color: '#fb923c',            label: 'HEALING'    },
}

const SEVERITY_STYLES = {
  CRITICAL: { bg: 'rgba(255,51,102,0.15)',  border: 'rgba(255,51,102,0.5)',  color: '#ff3366' },
  HIGH:     { bg: 'rgba(255,140,0,0.15)',   border: 'rgba(255,140,0,0.5)',   color: '#ff8c00' },
  MEDIUM:   { bg: 'rgba(255,215,0,0.15)',   border: 'rgba(255,215,0,0.5)',   color: '#ffd700' },
  INFO:     { bg: 'rgba(0,212,255,0.12)',   border: 'rgba(0,212,255,0.4)',   color: '#00d4ff' },
  LOW:      { bg: 'rgba(0,212,255,0.12)',   border: 'rgba(0,212,255,0.4)',   color: '#00d4ff' },
  BENIGN:   { bg: 'rgba(0,255,136,0.12)',   border: 'rgba(0,255,136,0.4)',   color: '#00ff88' },
}

function SeverityPill({ severity }) {
  if (!severity) return <span style={{ color: 'var(--cyber-muted)' }}>—</span>
  const key = severity.toUpperCase()
  const style = SEVERITY_STYLES[key] || SEVERITY_STYLES.INFO
  return (
    <span
      className="px-2 py-0.5 rounded text-xs font-bold font-mono"
      style={{
        background:   style.bg,
        border:       `1px solid ${style.border}`,
        color:        style.color,
        whiteSpace:   'nowrap',
      }}
    >
      {severity.toUpperCase()}
    </span>
  )
}

const SEVERITIES = ['All', 'CRITICAL', 'HIGH', 'MEDIUM', 'INFO', 'BENIGN']
const TYPES      = ['All', 'Prediction', 'Alert', 'Healing']

export default function Logs() {
  const [logs, setLogs]           = useState([])
  const [loading, setLoading]     = useState(true)
  const [typeFilter, setTypeFilter]         = useState('All')
  const [severityFilter, setSeverityFilter] = useState('All')
  const [search, setSearch]       = useState('')
  const [autoRefresh, setAutoRefresh] = useState(0)
  const intervalRef = useRef(null)

  const fetchLogs = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const res = await api.get('/api/logs/', { params: { limit: 500 } })
      setLogs(res.data.logs || [])
    } catch { if (!silent) toast.error('Failed to load logs') }
    finally { if (!silent) setLoading(false) }
  }, [])

  useEffect(() => { fetchLogs() }, [fetchLogs])

  useEffect(() => {
    clearInterval(intervalRef.current)
    if (autoRefresh > 0) {
      intervalRef.current = setInterval(() => fetchLogs(true), autoRefresh * 1000)
    }
    return () => clearInterval(intervalRef.current)
  }, [autoRefresh, fetchLogs])

  const filtered = logs.filter(l => {
    const matchType     = typeFilter === 'All' || l.type === typeFilter.toLowerCase()
    const matchSeverity = severityFilter === 'All' || (l.severity || '').toUpperCase() === severityFilter
    const matchSearch   = !search || JSON.stringify(l).toLowerCase().includes(search.toLowerCase())
    return matchType && matchSeverity && matchSearch
  })

  // Severity counts for badges on filter buttons
  const severityCounts = logs.reduce((acc, l) => {
    const s = (l.severity || '').toUpperCase()
    if (s) acc[s] = (acc[s] || 0) + 1
    return acc
  }, {})

  const exportLogs = () => {
    const blob = new Blob([JSON.stringify(filtered, null, 2)], { type: 'application/json' })
    const url  = URL.createObjectURL(blob)
    const a    = document.createElement('a')
    a.href = url; a.download = `cyberdefense-logs-${Date.now()}.json`; a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>System Logs</h1>
          <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>{filtered.length} of {logs.length} entries</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {/* Auto-refresh */}
          <div className="flex items-center gap-1.5 px-3 py-2 rounded-lg border text-xs font-mono"
            style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }}>
            <Clock className="w-3.5 h-3.5" />
            <select
              value={autoRefresh}
              onChange={e => setAutoRefresh(Number(e.target.value))}
              className="bg-transparent outline-none cursor-pointer"
              style={{ color: autoRefresh > 0 ? 'var(--cyber-cyan)' : 'var(--cyber-muted)' }}
            >
              <option value={0}>Auto-refresh: Off</option>
              {[5, 10, 30].map(s => <option key={s} value={s}>Every {s}s</option>)}
            </select>
          </div>
          <button onClick={exportLogs}
            className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all border"
            style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }}>
            <Download className="w-4 h-4" />Export
          </button>
          <button onClick={() => fetchLogs()}
            className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all"
            style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)', color: 'var(--cyber-cyan)' }}>
            <RefreshCw className="w-4 h-4" />Refresh
          </button>
        </div>
      </div>

      {/* Filters row */}
      <div className="space-y-3">
        {/* Type filter */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>TYPE:</span>
          {TYPES.map(f => (
            <button key={f} onClick={() => setTypeFilter(f)}
              className="px-3 py-1.5 rounded-lg text-xs font-mono transition-all border"
              style={typeFilter === f
                ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)', borderColor: 'var(--cyber-cyan)', fontWeight: 700 }
                : { background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }
              }>
              {f}
            </button>
          ))}
        </div>

        {/* Severity filter */}
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>SEVERITY:</span>
          {SEVERITIES.map(s => {
            const style = SEVERITY_STYLES[s]
            const count = s === 'All' ? logs.length : (severityCounts[s] || 0)
            const isActive = severityFilter === s
            return (
              <button key={s} onClick={() => setSeverityFilter(s)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono transition-all border"
                style={isActive && style
                  ? { background: style.bg, borderColor: style.border, color: style.color, fontWeight: 700 }
                  : isActive
                  ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)', borderColor: 'var(--cyber-cyan)', fontWeight: 700 }
                  : { background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }
                }>
                {s}
                {count > 0 && s !== 'All' && (
                  <span className="rounded-full px-1 text-[10px] font-bold"
                    style={{ background: isActive && style ? style.border : 'var(--cyber-border)', color: isActive && style ? style.color : 'var(--cyber-muted)' }}>
                    {count}
                  </span>
                )}
              </button>
            )
          })}
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5" style={{ color: 'var(--cyber-muted)' }} />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search logs by IP, label, action…"
            className="w-full rounded-lg pl-9 pr-8 py-2 text-xs font-mono outline-none transition-all border"
            style={{
              background: 'var(--cyber-surface)',
              borderColor: search ? 'var(--cyber-cyan)' : 'var(--cyber-border)',
              color: 'var(--cyber-text)',
            }}
          />
          {search && (
            <button onClick={() => setSearch('')} className="absolute right-2 top-1/2 -translate-y-1/2">
              <X className="w-3.5 h-3.5" style={{ color: 'var(--cyber-muted)' }} />
            </button>
          )}
        </div>
      </div>

      {/* Log table */}
      <div className="glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
        {loading ? <LoadingSpinner /> : (
          <div className="overflow-x-auto max-h-[60vh] overflow-y-auto">
            <table className="w-full text-xs font-mono">
              <thead className="sticky top-0 backdrop-blur" style={{ background: 'var(--cyber-surface)' }}>
                <tr className="border-b" style={{ borderColor: 'var(--cyber-border)' }}>
                  {['Time', 'Type', 'Label / Action', 'Source IP', 'Severity', 'Details'].map(h => (
                    <th key={h} className="px-4 py-3 text-left uppercase tracking-wider"
                      style={{ color: 'var(--cyber-muted)' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((log, i) => {
                  const typeStyle = TYPE_COLORS[log.type]
                  return (
                    <motion.tr key={i}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ delay: Math.min(i * 0.004, 0.25) }}
                      className="border-b transition-colors"
                      style={{ borderColor: 'var(--cyber-border)' }}
                      onMouseEnter={e => e.currentTarget.style.background = 'var(--cyber-surface)'}
                      onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                    >
                      <td className="px-4 py-2.5 whitespace-nowrap" style={{ color: 'var(--cyber-muted)' }}>
                        {log.timestamp?.slice(0, 19) || '—'}
                      </td>
                      <td className="px-4 py-2.5">
                        <span className="font-bold" style={{ color: typeStyle?.color || 'var(--cyber-muted)' }}>
                          {typeStyle?.label || (log.type || '—').toUpperCase()}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 font-semibold" style={{ color: 'var(--cyber-text)' }}>
                        {log.label || log.attack_type || log.action || '—'}
                      </td>
                      <td className="px-4 py-2.5" style={{ color: 'var(--cyber-cyan)' }}>
                        {log.source_ip || '—'}
                      </td>
                      <td className="px-4 py-2.5">
                        <SeverityPill severity={log.severity} />
                      </td>
                      <td className="px-4 py-2.5 max-w-xs truncate" style={{ color: 'var(--cyber-muted)' }}>
                        {log.detail || log.dest_ip || log.rf_label || '—'}
                      </td>
                    </motion.tr>
                  )
                })}
              </tbody>
            </table>
            {filtered.length === 0 && (
              <div className="text-center py-12 font-mono text-sm" style={{ color: 'var(--cyber-muted)' }}>
                {search || severityFilter !== 'All' || typeFilter !== 'All'
                  ? 'No logs match the current filters'
                  : 'No logs found'}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
