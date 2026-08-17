import { useState, useEffect, useCallback } from 'react'
import api from '../services/api'

export function useStats(refreshInterval = 5000) {
  const [stats, setStats]     = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  const fetchStats = useCallback(async () => {
    try {
      const res = await api.get('/api/dashboard/stats')
      setStats(res.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchStats()
    const id = setInterval(fetchStats, refreshInterval)
    return () => clearInterval(id)
  }, [fetchStats, refreshInterval])

  return { stats, loading, error, refetch: fetchStats }
}

export function useTimeline(hours = 24, refreshInterval = 30000) {
  const [data, setData]       = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  useEffect(() => {
    const fetch = () =>
      api.get(`/api/dashboard/traffic-timeline?hours=${hours}`)
        .then(res => { setData(res.data.timeline || []); setError(null) })
        .catch(err => setError(err.message))
        .finally(() => setLoading(false))

    fetch()
    const id = setInterval(fetch, refreshInterval)
    return () => clearInterval(id)
  }, [hours, refreshInterval])

  return { data, loading, error }
}

export function useSystemHealth() {
  const [health, setHealth]   = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  useEffect(() => {
    const fetchHealth = () =>
      api.get('/api/dashboard/system-health')
        .then(res => { setHealth(res.data); setError(null) })
        .catch(err => setError(err.message))
        .finally(() => setLoading(false))

    fetchHealth()
    const id = setInterval(fetchHealth, 3000)
    return () => clearInterval(id)
  }, [])

  return { health, loading, error }
}

export function useServiceStatus() {
  const [services, setServices] = useState({})
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState(null)

  useEffect(() => {
    const fetchStatus = () =>
      api.get('/api/dashboard/service-status')
        .then(res => { setServices(res.data.services || {}); setError(null) })
        .catch(err => setError(err.message))
        .finally(() => setLoading(false))

    fetchStatus()
    const id = setInterval(fetchStatus, 8000)
    return () => clearInterval(id)
  }, [])

  return { services, loading, error }
}
