import { useEffect, useRef, useState, useCallback } from 'react'

const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'

export function useWebSocket(path, options = {}) {
  const { onMessage, reconnectDelay = 3000, enabled = true } = options

  const [status, setStatus]   = useState('disconnected')
  const [lastMsg, setLastMsg] = useState(null)

  const wsRef        = useRef(null)
  const timerRef     = useRef(null)
  const mountedRef   = useRef(true)
  // Keep latest onMessage in a ref so changing it never triggers a reconnect
  const onMessageRef = useRef(onMessage)
  useEffect(() => { onMessageRef.current = onMessage }, [onMessage])

  const connect = useCallback(() => {
    if (!enabled || !mountedRef.current) return

    // Don't open a second socket if one is already open/connecting
    if (wsRef.current && (wsRef.current.readyState === WebSocket.OPEN ||
                          wsRef.current.readyState === WebSocket.CONNECTING)) return

    const token = localStorage.getItem('token') || ''
    const url   = `${WS_BASE}${path}?token=${token}`

    try {
      const ws = new WebSocket(url)
      wsRef.current = ws
      setStatus('connecting')

      ws.onopen = () => {
        if (mountedRef.current) setStatus('connected')
      }

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          if (mountedRef.current) {
            setLastMsg(data)
            onMessageRef.current?.(data)
          }
        } catch (_) {}
      }

      ws.onclose = () => {
        if (mountedRef.current) {
          setStatus('disconnected')
          timerRef.current = setTimeout(connect, reconnectDelay)
        }
      }

      ws.onerror = () => {
        ws.close()
      }
    } catch (_) {
      timerRef.current = setTimeout(connect, reconnectDelay)
    }
  // Only path, enabled, reconnectDelay are real dependencies — NOT onMessage
  }, [path, enabled, reconnectDelay])

  useEffect(() => {
    mountedRef.current = true
    connect()
    return () => {
      mountedRef.current = false
      clearTimeout(timerRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  const send = useCallback((data) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  return { status, lastMsg, send }
}
