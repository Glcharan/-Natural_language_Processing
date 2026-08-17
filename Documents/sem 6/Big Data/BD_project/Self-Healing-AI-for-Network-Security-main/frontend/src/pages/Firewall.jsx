import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Flame, Shield, Trash2, Plus, RefreshCw, CheckSquare, Square, XCircle } from 'lucide-react'
import api from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import SeverityBadge from '../components/SeverityBadge'
import toast from 'react-hot-toast'

export default function Firewall() {
  const [blockedIPs, setBlockedIPs]   = useState([])
  const [actions, setActions]         = useState([])
  const [loading, setLoading]         = useState(true)
  const [newIP, setNewIP]             = useState('')
  const [blocking, setBlocking]       = useState(false)
  const [selected, setSelected]       = useState(new Set())
  const [bulkLoading, setBulkLoading] = useState(false)

  const fetchData = async () => {
    setLoading(true)
    try {
      const [ips, acts] = await Promise.all([
        api.get('/api/firewall/blocked-ips?limit=5000'),
        api.get('/api/firewall/healing-actions'),
      ])
      setBlockedIPs(ips.data.blocked_ips || [])
      setActions(acts.data.actions || [])
      setSelected(new Set())
    } catch { toast.error('Failed to load firewall data') }
    finally { setLoading(false) }
  }

  useEffect(() => { fetchData() }, [])

  const blockIP = async () => {
    if (!newIP.trim()) return
    // Basic IP validation
    const ipv4 = /^(\d{1,3}\.){3}\d{1,3}$/
    const ipv6 = /^[0-9a-fA-F:]+$/
    if (!ipv4.test(newIP.trim()) && !ipv6.test(newIP.trim())) {
      toast.error('Enter a valid IPv4 or IPv6 address')
      return
    }
    setBlocking(true)
    try {
      await api.post('/api/firewall/block-ip', { ip: newIP.trim(), reason: 'Manual block' })
      toast.success(`IP ${newIP} blocked`)
      setNewIP('')
      fetchData()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Block failed')
    } finally { setBlocking(false) }
  }

  const [unblockingIP, setUnblockingIP] = useState(null)

  const unblockIP = async (ip) => {
    setUnblockingIP(ip)
    try {
      await api.delete(`/api/firewall/unblock-ip/${ip}`)
      toast.success(`IP ${ip} unblocked`)
      fetchData()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Unblock failed')
    } finally {
      setUnblockingIP(null)
    }
  }

  const toggleSelect = (ip) => {
    setSelected(prev => {
      const next = new Set(prev)
      next.has(ip) ? next.delete(ip) : next.add(ip)
      return next
    })
  }

  const toggleSelectAll = () => {
    if (selected.size === blockedIPs.length) {
      setSelected(new Set())
    } else {
      setSelected(new Set(blockedIPs.map(i => i.ip)))
    }
  }

  const bulkUnblock = async () => {
    if (selected.size === 0) return
    setBulkLoading(true)
    const ips = [...selected]
    try {
      const res = await api.delete('/api/firewall/unblock-ips', { data: { ips } })
      const { unblocked, failed, not_found } = res.data
      if (unblocked.length > 0) toast.success(`Unblocked ${unblocked.length} IP${unblocked.length > 1 ? 's' : ''}`)
      if (failed.length > 0)    toast.error(`${failed.length} IP(s) failed to unblock`)
      if (not_found.length > 0) toast.error(`${not_found.length} IP(s) not found`)
    } catch {
      toast.error('Bulk unblock failed')
    } finally {
      setBulkLoading(false)
      fetchData()
    }
  }

  const allSelected = blockedIPs.length > 0 && selected.size === blockedIPs.length

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>Firewall & Self-Healing</h1>
          <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>Automated IP blocking and healing actions</p>
        </div>
        <button onClick={fetchData}
          className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all"
          style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)', color: 'var(--cyber-cyan)' }}>
          <RefreshCw className="w-4 h-4" />Refresh
        </button>
      </div>

      {/* Manual block */}
      <div className="glass rounded-xl p-5 border" style={{ borderColor: 'var(--glass-border)' }}>
        <h2 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
          <Plus className="w-4 h-4 text-red-400" />
          Manual IP Block
        </h2>
        <div className="flex gap-3">
          <input
            type="text"
            value={newIP}
            onChange={e => setNewIP(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && blockIP()}
            placeholder="Enter IP address (e.g. 192.168.1.100)"
            className="flex-1 rounded-lg px-4 py-2.5 text-sm font-mono outline-none transition-all border"
            style={{
              background: 'var(--cyber-surface)',
              borderColor: 'var(--cyber-border)',
              color: 'var(--cyber-text)',
            }}
          />
          <button onClick={blockIP} disabled={blocking}
            className="px-5 py-2.5 rounded-lg bg-red-600 hover:bg-red-500 text-white text-sm font-semibold transition-all disabled:opacity-50 flex items-center gap-2">
            <Flame className="w-4 h-4" />
            {blocking ? 'Blocking…' : 'Block IP'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Blocked IPs with bulk select */}
        <div className="glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
          <div className="p-4 border-b flex items-center justify-between" style={{ borderColor: 'var(--cyber-border)' }}>
            <h2 className="text-sm font-semibold flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
              <Shield className="w-4 h-4 text-red-400" />
              Blocked IPs ({blockedIPs.length})
            </h2>
            <div className="flex items-center gap-2">
              {selected.size > 0 && (
                <motion.button
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  onClick={bulkUnblock}
                  disabled={bulkLoading}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono transition-all disabled:opacity-50"
                  style={{ background: 'rgba(239,68,68,0.15)', border: '1px solid rgba(239,68,68,0.4)', color: '#f87171' }}
                >
                  <XCircle className="w-3.5 h-3.5" />
                  {bulkLoading ? 'Unblocking…' : `Unblock ${selected.size}`}
                </motion.button>
              )}
              {blockedIPs.length > 0 && (
                <button onClick={toggleSelectAll} className="text-xs font-mono transition-colors"
                  style={{ color: 'var(--cyber-muted)' }}>
                  {allSelected ? 'Deselect all' : 'Select all'}
                </button>
              )}
            </div>
          </div>
          {loading ? <LoadingSpinner size="sm" /> : (
            <div className="max-h-80 overflow-y-auto">
              {blockedIPs.length === 0 ? (
                <p className="text-center py-8 font-mono text-sm" style={{ color: 'var(--cyber-muted)' }}>No blocked IPs</p>
              ) : blockedIPs.map((item, i) => (
                <motion.div key={i}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="flex items-center gap-3 px-4 py-3 border-b transition-colors"
                  style={{ borderColor: 'var(--cyber-border)' }}
                  onMouseEnter={e => e.currentTarget.style.background = 'var(--cyber-surface)'}
                  onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                >
                  {/* Checkbox */}
                  <button onClick={() => toggleSelect(item.ip)} className="flex-shrink-0">
                    {selected.has(item.ip)
                      ? <CheckSquare className="w-4 h-4 text-red-400" />
                      : <Square className="w-4 h-4" style={{ color: 'var(--cyber-muted)' }} />
                    }
                  </button>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-mono text-red-400">{item.ip}</p>
                    <p className="text-xs truncate" style={{ color: 'var(--cyber-muted)' }}>{item.reason} · {item.blocked_at?.slice(0, 19)}</p>
                  </div>
                  <button onClick={() => unblockIP(item.ip)}
                    disabled={unblockingIP === item.ip}
                    className="p-1.5 rounded transition-all hover:text-red-400 hover:bg-red-900/20 disabled:opacity-40"
                    style={{ color: 'var(--cyber-muted)' }}>
                    <Trash2 className="w-4 h-4" />
                  </button>
                </motion.div>
              ))}
            </div>
          )}
        </div>

        {/* Healing actions */}
        <div className="glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
          <div className="p-4 border-b" style={{ borderColor: 'var(--cyber-border)' }}>
            <h2 className="text-sm font-semibold flex items-center gap-2" style={{ color: 'var(--cyber-text)' }}>
              <Flame className="w-4 h-4 text-orange-400" />
              Healing Actions ({actions.length})
            </h2>
          </div>
          {loading ? <LoadingSpinner size="sm" /> : (
            <div className="max-h-80 overflow-y-auto">
              {actions.length === 0 ? (
                <p className="text-center py-8 font-mono text-sm" style={{ color: 'var(--cyber-muted)' }}>No actions yet</p>
              ) : actions.map((a, i) => (
                <div key={i} className="px-4 py-3 border-b transition-colors"
                  style={{ borderColor: 'var(--cyber-border)' }}
                  onMouseEnter={e => e.currentTarget.style.background = 'var(--cyber-surface)'}
                  onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono text-orange-400 uppercase">{a.action}</span>
                    <SeverityBadge severity={a.severity} />
                  </div>
                  <p className="text-xs font-mono mt-1" style={{ color: 'var(--cyber-muted)' }}>
                    {a.source_ip} · {a.attack_type}
                  </p>
                  <p className="text-xs" style={{ color: 'var(--cyber-muted)' }}>{a.timestamp?.slice(0, 19)}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
