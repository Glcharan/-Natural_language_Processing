import { useState, useEffect, useCallback, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Shield, RefreshCw, Download, Search, X, ChevronDown, ChevronUp, Wifi, WifiOff } from 'lucide-react'
import api from '../services/api'
import SeverityBadge from '../components/SeverityBadge'
import LoadingSpinner from '../components/LoadingSpinner'
import { useWebSocket } from '../websocket/useWebSocket'
import toast from 'react-hot-toast'

// Filter labels → regex-friendly search terms sent to backend
const FILTERS = [
  { label: 'All',          value: ''              },
  { label: 'DDoS',         value: 'DDoS'          },
  { label: 'DoS',          value: 'DoS'           },
  { label: 'PortScan',     value: 'PortScan'      },
  { label: 'FTP-Patator',  value: 'FTP-Patator'   },
  { label: 'SSH-Patator',  value: 'SSH-Patator'   },
  { label: 'Bot',          value: 'Bot'           },
  { label: 'Web Attack',   value: 'Web Attack'    },
  { label: 'Infiltration', value: 'Infiltration'  },
  { label: 'Heartbleed',   value: 'Heartbleed'    },
  { label: 'BENIGN',       value: 'BENIGN'        },
]

const PER_PAGE = 50

const SEVERITY_COLOR = {
  CRITICAL: '#ff3366', HIGH: '#ff8c00', MEDIUM: '#ffd700', INFO: '#00d4ff',
}

function ExpandedRow({ p }) {
  return (
    <motion.tr initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
      <td colSpan={10} className="px-6 py-4" style={{ background: 'var(--cyber-card)' }}>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono">
          {[
            ['Source IP',     p.source_ip    || '—'],
            ['Dest IP',       p.dest_ip      || '—'],
            ['Src Port',      p.src_port     || '—'],
            ['Dst Port',      p.dst_port     || '—'],
            ['Protocol',      p.protocol     || '—'],
            ['Label',         p.label        || '—'],
            ['RF Label',      p.rf_label     || '—'],
            ['ANN Label',     p.ann_label    || '—'],
            ['LSTM Label',    p.lstm_label   || '—'],
            ['Ensemble',      p.ensemble_label || '—'],
            ['Confidence',    p.confidence   != null ? `${(p.confidence * 100).toFixed(2)}%` : '—'],
            ['Anomaly Score', p.anomaly_score != null ? p.anomaly_score.toFixed(4) : '—'],
            ['Is Anomaly',    p.is_anomaly   ? 'YES' : 'NO'],
            ['Severity',      p.severity     || '—'],
            ['Timestamp',     p.timestamp    ? p.timestamp.replace('T', ' ').slice(0, 19) : '—'],
          ].map(([k, v]) => (
            <div key={k} className="rounded-lg p-2.5" style={{ background: 'var(--cyber-surface)' }}>
              <p className="uppercase tracking-wider text-[10px] mb-1" style={{ color: 'var(--cyber-muted)' }}>{k}</p>
              <p className="font-semibold break-all" style={{ color: 'var(--cyber-text)' }}>{String(v)}</p>
            </div>
          ))}
        </div>
      </td>
    </motion.tr>
  )
}

export default function ThreatMonitor() {
  const [predictions, setPredictions] = useState([])
  const [loading, setLoading]         = useState(true)
  const [filter, setFilter]           = useState('')
  const [search, setSearch]           = useState('')
  const [page, setPage]               = useState(1)
  const [expandedRow, setExpandedRow] = useState(null)
  const [liveMode, setLiveMode]       = useState(true)
  const liveModeRef = useRef(true)

  const fetchPredictions = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      const params = { limit: 500 }
      if (filter) params.label = filter
      const res = await api.get('/api/threats/predictions', { params })
      setPredictions(res.data.predictions || [])
    } catch {
      if (!silent) toast.error('Failed to load predictions')
    } finally {
      if (!silent) setLoading(false)
    }
  }, [filter])

  useEffect(() => { fetchPredictions() }, [fetchPredictions])

  // Live WebSocket updates — prepend new predictions when in live mode
  const { status: wsStatus } = useWebSocket('/ws/live', {
    onMessage: (data) => {
      if (!liveModeRef.current) return
      if (data.type === 'live_update' && data.predictions?.length) {
        setPredictions(prev => {
          const merged = [...data.predictions, ...prev]
          // Deduplicate by timestamp+source_ip
          const seen = new Set()
          return merged.filter(p => {
            const key = `${p.timestamp}-${p.source_ip}`
            if (seen.has(key)) return false
            seen.add(key)
            return true
          }).slice(0, 500)
        })
      }
    },
  })

  const toggleLive = () => {
    const next = !liveMode
    setLiveMode(next)
    liveModeRef.current = next
    if (next) fetchPredictions(true)
  }

  // Client-side search filter
  const filtered = predictions.filter(p => {
    if (!search) return true
    const q = search.toLowerCase()
    return (
      (p.source_ip || '').toLowerCase().includes(q) ||
      (p.dest_ip   || '').toLowerCase().includes(q) ||
      (p.label     || '').toLowerCase().includes(q) ||
      (p.severity  || '').toLowerCase().includes(q)
    )
  })

  const paginated  = filtered.slice((page - 1) * PER_PAGE, page * PER_PAGE)
  const totalPages = Math.ceil(filtered.length / PER_PAGE)

  const exportCSV = () => {
    const headers = ['timestamp','source_ip','dest_ip','label','rf_label','ann_label','lstm_label','confidence','is_anomaly','severity']
    const rows = filtered.map(p => headers.map(h => p[h] ?? '').join(','))
    const blob = new Blob([headers.join(',') + '\n' + rows.join('\n')], { type: 'text/csv' })
    const url  = URL.createObjectURL(blob)
    const a    = document.createElement('a')
    a.href = url; a.download = `threats-${Date.now()}.csv`; a.click()
    URL.revokeObjectURL(url)
  }

  const isConnected = wsStatus === 'connected'

  return (
    <div className="space-y-5">

      {/* ── Header ── */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>Threat Monitor</h1>
          <p className="text-sm font-mono mt-0.5" style={{ color: 'var(--cyber-muted)' }}>
            {filtered.length} of {predictions.length} predictions
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">

          {/* Live toggle */}
          <button
            onClick={toggleLive}
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono border transition-all"
            style={{
              background: liveMode && isConnected ? 'rgba(0,255,136,0.1)' : 'var(--cyber-surface)',
              borderColor: liveMode && isConnected ? '#00ff8844' : 'var(--cyber-border)',
              color: liveMode && isConnected ? '#00ff88' : 'var(--cyber-muted)',
            }}
          >
            {liveMode && isConnected
              ? <><motion.span className="w-2 h-2 rounded-full bg-green-400"
                  animate={{ opacity: [1, 0.2, 1] }} transition={{ duration: 1, repeat: Infinity }} />
                  LIVE</>
              : <><WifiOff className="w-3.5 h-3.5" /> PAUSED</>
            }
          </button>

          <button onClick={exportCSV}
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono border transition-all"
            style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }}>
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>

          <button onClick={() => fetchPredictions()}
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono transition-all"
            style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)', color: 'var(--cyber-cyan)' }}>
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>
      </div>

      {/* ── Filters + Search ── */}
      <div className="flex flex-wrap gap-2 items-center">
        <div className="flex flex-wrap gap-1.5">
          {FILTERS.map(f => (
            <button key={f.label}
              onClick={() => { setFilter(f.value); setPage(1) }}
              className="px-3 py-1.5 rounded-lg text-xs font-mono transition-all border"
              style={filter === f.value
                ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)', borderColor: 'var(--cyber-cyan)', fontWeight: 700 }
                : { background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }
              }>
              {f.label}
            </button>
          ))}
        </div>
        <div className="relative flex-1 min-w-48">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5" style={{ color: 'var(--cyber-muted)' }} />
          <input
            type="text" value={search}
            onChange={e => { setSearch(e.target.value); setPage(1) }}
            placeholder="Search IP, label, severity…"
            className="w-full rounded-lg pl-9 pr-8 py-1.5 text-xs font-mono outline-none border"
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

      {/* ── Table ── */}
      <div className="glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
        {loading ? <LoadingSpinner /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="border-b" style={{ borderColor: 'var(--cyber-border)', background: 'var(--cyber-surface)' }}>
                  <th className="w-8 px-2 py-3" />
                  {['Timestamp', 'Source IP', 'Dest IP', 'Label', 'RF', 'ANN', 'LSTM', 'Confidence', 'Anomaly', 'Severity'].map(h => (
                    <th key={h} className="px-4 py-3 text-left uppercase tracking-wider" style={{ color: 'var(--cyber-muted)' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                <AnimatePresence initial={false}>
                  {paginated.map((p, i) => (
                    <>
                      <motion.tr
                        key={`row-${p.timestamp}-${p.source_ip}-${i}`}
                        initial={{ opacity: 0, backgroundColor: 'rgba(0,212,255,0.06)' }}
                        animate={{ opacity: 1, backgroundColor: 'transparent' }}
                        transition={{ duration: 0.4 }}
                        onClick={() => setExpandedRow(prev => prev === i ? null : i)}
                        className="border-b cursor-pointer"
                        style={{ borderColor: 'var(--cyber-border)' }}
                        onMouseEnter={e => { if (expandedRow !== i) e.currentTarget.style.background = 'var(--cyber-surface)' }}
                        onMouseLeave={e => { if (expandedRow !== i) e.currentTarget.style.background = 'transparent' }}
                      >
                        <td className="px-2 py-2.5 text-center" style={{ color: 'var(--cyber-muted)' }}>
                          {expandedRow === i
                            ? <ChevronUp className="w-3.5 h-3.5 inline" />
                            : <ChevronDown className="w-3.5 h-3.5 inline" />}
                        </td>
                        <td className="px-4 py-2.5 whitespace-nowrap" style={{ color: 'var(--cyber-muted)' }}>
                          {p.timestamp ? p.timestamp.replace('T', ' ').slice(0, 19) : '—'}
                        </td>
                        <td className="px-4 py-2.5 font-bold" style={{ color: 'var(--cyber-cyan)' }}>{p.source_ip || '—'}</td>
                        <td className="px-4 py-2.5" style={{ color: 'var(--cyber-text)' }}>{p.dest_ip || '—'}</td>
                        <td className="px-4 py-2.5">
                          <span style={{
                            color: p.label === 'BENIGN' ? 'var(--cyber-green)' : '#f87171',
                            fontWeight: p.label !== 'BENIGN' ? 700 : 400,
                          }}>
                            {p.label || '—'}
                          </span>
                        </td>
                        <td className="px-4 py-2.5" style={{ color: 'var(--cyber-muted)' }}>{p.rf_label   || '—'}</td>
                        <td className="px-4 py-2.5" style={{ color: 'var(--cyber-muted)' }}>{p.ann_label  || '—'}</td>
                        <td className="px-4 py-2.5" style={{ color: 'var(--cyber-muted)' }}>{p.lstm_label || '—'}</td>
                        <td className="px-4 py-2.5">
                          <div className="flex items-center gap-2">
                            <div className="w-14 h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--cyber-border)' }}>
                              <div className="h-full rounded-full transition-all"
                                style={{ width: `${(p.confidence || 0) * 100}%`, background: 'var(--cyber-cyan)' }} />
                            </div>
                            <span style={{ color: 'var(--cyber-muted)' }}>{((p.confidence || 0) * 100).toFixed(0)}%</span>
                          </div>
                        </td>
                        <td className="px-4 py-2.5">
                          {p.is_anomaly
                            ? <span className="text-yellow-400 font-bold">ANOMALY</span>
                            : <span style={{ color: 'var(--cyber-muted)' }}>—</span>}
                        </td>
                        <td className="px-4 py-2.5"><SeverityBadge severity={p.severity} /></td>
                      </motion.tr>
                      {expandedRow === i && <ExpandedRow key={`exp-${i}`} p={p} />}
                    </>
                  ))}
                </AnimatePresence>
              </tbody>
            </table>

            {paginated.length === 0 && (
              <div className="text-center py-12 font-mono text-sm" style={{ color: 'var(--cyber-muted)' }}>
                {search ? `No results for "${search}"` : 'No predictions yet — waiting for data…'}
              </div>
            )}
          </div>
        )}
      </div>

      {/* ── Pagination ── */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2 flex-wrap">
          <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
            className="px-3 py-1.5 rounded text-xs font-mono disabled:opacity-40"
            style={{ background: 'var(--cyber-surface)', color: 'var(--cyber-muted)' }}>
            ← Prev
          </button>
          {Array.from({ length: Math.min(totalPages, 10) }, (_, i) => i + 1).map(n => (
            <button key={n} onClick={() => setPage(n)}
              className="w-8 h-8 rounded text-xs font-mono transition-all"
              style={page === n
                ? { background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)' }
                : { background: 'var(--cyber-surface)', color: 'var(--cyber-muted)' }
              }>
              {n}
            </button>
          ))}
          {totalPages > 10 && (
            <span className="text-xs font-mono" style={{ color: 'var(--cyber-muted)' }}>… {totalPages}</span>
          )}
          <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}
            className="px-3 py-1.5 rounded text-xs font-mono disabled:opacity-40"
            style={{ background: 'var(--cyber-surface)', color: 'var(--cyber-muted)' }}>
            Next →
          </button>
        </div>
      )}
    </div>
  )
}
