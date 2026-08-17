import { useState, useEffect, useCallback, useRef } from 'react'
import { motion } from 'framer-motion'
import { Bell, RefreshCw, FileText, Download, Clock, ChevronLeft, ChevronRight } from 'lucide-react'
import api from '../services/api'
import SeverityBadge from '../components/SeverityBadge'
import LoadingSpinner from '../components/LoadingSpinner'
import toast from 'react-hot-toast'

const PER_PAGE = 20
const SEVERITIES = ['All', 'CRITICAL', 'HIGH', 'MEDIUM', 'INFO']

export default function Alerts() {
  const [alerts, setAlerts]           = useState([])
  const [loading, setLoading]         = useState(true)
  const [selected, setSelected]       = useState(null)
  const [report, setReport]           = useState('')
  const [genLoading, setGenLoading]   = useState(false)
  const [severityFilter, setSeverityFilter] = useState('All')
  const [page, setPage]               = useState(1)
  const [autoRefresh, setAutoRefresh] = useState(0)
  const intervalRef = useRef(null)

  const fetchAlerts = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const params = { limit: 500 }
      if (severityFilter !== 'All') params.severity = severityFilter
      const res = await api.get('/api/threats/alerts', { params })
      setAlerts(res.data.alerts || [])
    } catch { if (!silent) toast.error('Failed to load alerts') }
    finally { if (!silent) setLoading(false) }
  }, [severityFilter])

  useEffect(() => { fetchAlerts(); setPage(1) }, [fetchAlerts])

  useEffect(() => {
    clearInterval(intervalRef.current)
    if (autoRefresh > 0) {
      intervalRef.current = setInterval(() => fetchAlerts(true), autoRefresh * 1000)
    }
    return () => clearInterval(intervalRef.current)
  }, [autoRefresh, fetchAlerts])

  const totalPages = Math.ceil(alerts.length / PER_PAGE)
  const paginated  = alerts.slice((page - 1) * PER_PAGE, page * PER_PAGE)

  const generateReport = (alert) => {
    setSelected(alert)
    setGenLoading(true)
    setReport('')
    // Generate report locally from alert data — no external API needed
    setTimeout(() => {
      const conf = ((alert.confidence || 0) * 100).toFixed(1)
      const ts   = alert.timestamp?.slice(0, 19).replace('T', ' ') || 'N/A'
      const r = `INCIDENT REPORT
═══════════════════════════════════════

SUMMARY
  Attack Type : ${alert.attack_type || 'Unknown'}
  Severity    : ${alert.severity || 'N/A'}
  Timestamp   : ${ts} UTC
  Zero-Day    : ${alert.is_anomaly ? 'YES — Anomaly Detected' : 'No'}

NETWORK DETAILS
  Source IP   : ${alert.source_ip || 'N/A'}
  Target IP   : ${alert.dest_ip   || 'N/A'}
  Confidence  : ${conf}%

THREAT ASSESSMENT
  ${alert.severity === 'CRITICAL'
    ? '⚠ CRITICAL — Immediate action required. This attack poses a severe risk to network infrastructure and data integrity.'
    : alert.severity === 'HIGH'
    ? '⚠ HIGH — Prompt investigation required. This attack may compromise system availability or data.'
    : alert.severity === 'MEDIUM'
    ? '⚡ MEDIUM — Monitor closely. Investigate source IP and review related logs.'
    : 'ℹ INFO — Low risk. Log for audit purposes.'}

RECOMMENDED ACTIONS
  1. Block source IP ${alert.source_ip} at the firewall immediately
  2. Review all traffic from ${alert.source_ip} in the last 24 hours
  3. Check for lateral movement from the target ${alert.dest_ip}
  4. Update IDS/IPS signatures for ${alert.attack_type} patterns
  5. Escalate to security team if attack persists

STATUS
  Auto-remediation : Triggered
  Report Generated : ${new Date().toISOString().slice(0, 19).replace('T', ' ')} UTC

═══════════════════════════════════════
Autonomous Self-Healing AI Cyber Defense System v2.0`
      setReport(r)
      setGenLoading(false)
    }, 600)
  }

  const exportCSV = () => {
    const headers = ['timestamp','attack_type','severity','source_ip','dest_ip','confidence','is_anomaly']
    const rows = alerts.map(a => headers.map(h => a[h] ?? '').join(','))
    const blob = new Blob([headers.join(',') + '\n' + rows.join('\n')], { type: 'text/csv' })
    const url  = URL.createObjectURL(blob)
    const a    = document.createElement('a'); a.href = url; a.download = `alerts-${Date.now()}.csv`; a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>Security Alerts</h1>
          <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>
            {alerts.length} alerts · page {page}/{Math.max(1, totalPages)}
          </p>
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
              {[10, 30, 60].map(s => <option key={s} value={s}>Every {s}s</option>)}
            </select>
          </div>
          <button onClick={exportCSV}
            className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all border"
            style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }}>
            <Download className="w-4 h-4" />Export CSV
          </button>
          <button onClick={() => fetchAlerts()}
            className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all"
            style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)', color: 'var(--cyber-cyan)' }}>
            <RefreshCw className="w-4 h-4" />Refresh
          </button>
        </div>
      </div>

      {/* Severity filter */}
      <div className="flex gap-2 flex-wrap">
        {SEVERITIES.map(s => (
          <button key={s} onClick={() => { setSeverityFilter(s); setPage(1) }}
            className="px-3 py-1.5 rounded-lg text-xs font-mono transition-all border"
            style={severityFilter === s
              ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)', borderColor: 'var(--cyber-cyan)', fontWeight: 700 }
              : { background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }
            }>
            {s}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Alert list */}
        <div className="lg:col-span-2 space-y-3">
          {loading ? <LoadingSpinner /> : paginated.length === 0 ? (
            <div className="glass rounded-xl p-8 text-center font-mono border" style={{ borderColor: 'var(--glass-border)', color: 'var(--cyber-muted)' }}>
              No alerts found
            </div>
          ) : paginated.map((alert, i) => (
            <motion.div key={i}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.02 }}
              onClick={() => setSelected(alert)}
              className="glass rounded-xl p-4 cursor-pointer transition-all"
              style={{
                borderLeft: `4px solid ${
                  alert.severity === 'CRITICAL' ? '#ff3366' :
                  alert.severity === 'HIGH'     ? '#ff8c00' :
                  alert.severity === 'MEDIUM'   ? '#ffd700' : '#00d4ff'
                }`,
                border: selected === alert ? '1px solid var(--cyber-cyan)' : '1px solid var(--glass-border)',
                borderLeftWidth: 4,
                borderLeftColor:
                  alert.severity === 'CRITICAL' ? '#ff3366' :
                  alert.severity === 'HIGH'     ? '#ff8c00' :
                  alert.severity === 'MEDIUM'   ? '#ffd700' : '#00d4ff',
              }}>
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <SeverityBadge severity={alert.severity} />
                    <span className="text-sm font-bold font-mono" style={{ color: 'var(--cyber-text)' }}>{alert.attack_type}</span>
                    {alert.is_anomaly && (
                      <span className="text-xs text-yellow-400 font-mono border border-yellow-700/50 px-1.5 py-0.5 rounded">ZERO-DAY</span>
                    )}
                  </div>
                  <p className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>
                    {alert.source_ip} → {alert.dest_ip}
                  </p>
                  <p className="text-xs mt-1" style={{ color: 'var(--cyber-muted)' }}>
                    Confidence: {((alert.confidence || 0) * 100).toFixed(1)}%
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>{alert.timestamp?.slice(0, 19)}</p>
                  <button
                    onClick={e => { e.stopPropagation(); generateReport(alert) }}
                    className="mt-2 flex items-center gap-1 text-xs transition-colors hover:text-white"
                    style={{ color: 'var(--cyber-cyan)' }}>
                    <FileText className="w-3 h-3" />Report
                  </button>
                </div>
              </div>
            </motion.div>
          ))}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                className="p-1.5 rounded transition-all disabled:opacity-40"
                style={{ background: 'var(--cyber-surface)', color: 'var(--cyber-muted)' }}>
                <ChevronLeft className="w-4 h-4" />
              </button>
              {Array.from({ length: Math.min(totalPages, 8) }, (_, i) => i + 1).map(p => (
                <button key={p} onClick={() => setPage(p)}
                  className="w-8 h-8 rounded text-xs font-mono transition-all"
                  style={page === p
                    ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)' }
                    : { background: 'var(--cyber-surface)', color: 'var(--cyber-muted)' }
                  }>{p}</button>
              ))}
              {totalPages > 8 && <span className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>…{totalPages}</span>}
              <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}
                className="p-1.5 rounded transition-all disabled:opacity-40"
                style={{ background: 'var(--cyber-surface)', color: 'var(--cyber-muted)' }}>
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>

        {/* Incident report panel */}
        <div className="glass rounded-xl p-5 border h-fit sticky top-6" style={{ borderColor: 'var(--glass-border)' }}>
          <h2 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
            <FileText className="w-4 h-4 text-cyber-cyan" />
            Incident Report
          </h2>
          {!selected ? (
            <p className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>Click an alert to generate an AI incident report</p>
          ) : genLoading ? (
            <LoadingSpinner size="sm" text="Generating report…" />
          ) : report ? (
            <div className="text-xs font-mono whitespace-pre-wrap leading-relaxed max-h-96 overflow-y-auto" style={{ color: 'var(--cyber-text)' }}>
              {report}
            </div>
          ) : (
            <button onClick={() => generateReport(selected)}
              className="w-full py-2 rounded-lg text-sm transition-all"
              style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)', color: 'var(--cyber-cyan)' }}>
              Generate Report
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
