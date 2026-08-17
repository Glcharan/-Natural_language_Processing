import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, User, Bot, Trash2 } from 'lucide-react'
import api from '../services/api'
import toast from 'react-hot-toast'

const QUICK_PROMPTS = [
  'Explain what a DDoS attack is and how to mitigate it',
  'What is a port scan and why is it dangerous?',
  'How does the self-healing engine work?',
  'Explain brute force attacks and prevention',
  'What is an Isolation Forest anomaly detector?',
  'How does the LSTM model detect threats?',
]

const INITIAL_MSG = {
  role: 'assistant',
  content: 'Hello! I am your AI Security Assistant. I can explain attacks, analyse logs, suggest mitigations, and generate incident reports. How can I help you today?',
}

export default function AIAssistant() {
  const [messages, setMessages] = useState([INITIAL_MSG])
  const [input, setInput]       = useState('')
  const [loading, setLoading]   = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text = input) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return
    setMessages(prev => [...prev, { role: 'user', content: trimmed }])
    setInput('')
    setLoading(true)

    try {
      const res = await api.post('/api/assistant/chat', { message: trimmed })
      setMessages(prev => [...prev, { role: 'assistant', content: res.data.response }])
    } catch (err) {
      const detail = err.response?.data?.detail || 'Assistant unavailable'
      toast.error(detail)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `Sorry, I encountered an error: ${detail}`,
      }])
    } finally {
      setLoading(false)
    }
  }

  const clearChat = () => {
    setMessages([INITIAL_MSG])
    setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 50)
  }

  return (
    <div className="flex flex-col h-[calc(100vh-6rem)] space-y-4">
      <div>
        <h1 className="text-2xl font-bold" style={{ color: 'var(--cyber-text)' }}>AI Security Assistant</h1>
        <p className="text-sm font-mono" style={{ color: 'var(--cyber-muted)' }}>Powered by OpenAI-compatible API</p>
      </div>

      <div className="flex gap-4 flex-1 min-h-0">
        {/* Chat window */}
        <div className="flex-1 flex flex-col glass rounded-xl border overflow-hidden" style={{ borderColor: 'var(--glass-border)' }}>
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            <AnimatePresence>
              {messages.map((msg, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
                >
                  {/* Avatar */}
                  <div className="w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center"
                    style={msg.role === 'user'
                      ? { background: 'rgba(0,212,255,0.15)', border: '1px solid rgba(0,212,255,0.3)' }
                      : { background: 'rgba(139,92,246,0.15)', border: '1px solid rgba(139,92,246,0.3)' }
                    }>
                    {msg.role === 'user'
                      ? <User className="w-4 h-4" style={{ color: 'var(--cyber-cyan)' }} />
                      : <Bot className="w-4 h-4 text-purple-400" />}
                  </div>
                  {/* Bubble */}
                  <div className="max-w-[75%] rounded-xl px-4 py-3 text-sm leading-relaxed"
                    style={msg.role === 'user'
                      ? { background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.2)', color: 'var(--cyber-text)' }
                      : { background: 'var(--cyber-surface)', border: '1px solid var(--cyber-border)', color: 'var(--cyber-text)' }
                    }>
                    <pre className="whitespace-pre-wrap font-sans">{msg.content}</pre>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>

            {/* Typing indicator */}
            {loading && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex gap-3">
                <div className="w-8 h-8 rounded-full flex items-center justify-center"
                  style={{ background: 'rgba(139,92,246,0.15)', border: '1px solid rgba(139,92,246,0.3)' }}>
                  <Bot className="w-4 h-4 text-purple-400" />
                </div>
                <div className="rounded-xl px-4 py-3" style={{ background: 'var(--cyber-surface)', border: '1px solid var(--cyber-border)' }}>
                  <div className="flex gap-1">
                    {[0, 1, 2].map(i => (
                      <motion.span key={i} className="w-2 h-2 rounded-full bg-purple-400"
                        animate={{ opacity: [0.3, 1, 0.3] }}
                        transition={{ duration: 1.2, repeat: Infinity, delay: i * 0.2 }}
                      />
                    ))}
                  </div>
                </div>
              </motion.div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Input bar */}
          <div className="p-4 border-t" style={{ borderColor: 'var(--cyber-border)' }}>
            <div className="flex gap-3">
              <input
                type="text"
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                placeholder="Ask about attacks, logs, or security recommendations…"
                maxLength={2000}
                className="flex-1 rounded-lg px-4 py-2.5 text-sm outline-none transition-all border"
                style={{
                  background: 'var(--cyber-surface)',
                  borderColor: 'var(--cyber-border)',
                  color: 'var(--cyber-text)',
                }}
                onFocus={e => e.target.style.borderColor = '#9333ea'}
                onBlur={e => e.target.style.borderColor = 'var(--cyber-border)'}
              />
              <button onClick={() => sendMessage()} disabled={loading || !input.trim()}
                className="px-4 py-2.5 rounded-lg text-white transition-all disabled:opacity-50"
                style={{ background: '#9333ea' }}>
                <Send className="w-4 h-4" />
              </button>
              <button onClick={clearChat}
                className="px-3 py-2.5 rounded-lg transition-all border"
                style={{ background: 'var(--cyber-surface)', borderColor: 'var(--cyber-border)', color: 'var(--cyber-muted)' }}
                onMouseEnter={e => e.currentTarget.style.color = '#f87171'}
                onMouseLeave={e => e.currentTarget.style.color = 'var(--cyber-muted)'}
                title="Clear chat">
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
            <p className="text-right text-[10px] font-mono mt-1" style={{ color: 'var(--cyber-muted)' }}>
              {input.length}/2000
            </p>
          </div>
        </div>

        {/* Quick prompts */}
        <div className="w-64 flex-shrink-0">
          <div className="glass rounded-xl p-4 border" style={{ borderColor: 'var(--glass-border)' }}>
            <h3 className="text-xs font-semibold font-mono uppercase mb-3" style={{ color: 'var(--cyber-muted)' }}>
              Quick Prompts
            </h3>
            <div className="space-y-2">
              {QUICK_PROMPTS.map((p, i) => (
                <button key={i} onClick={() => sendMessage(p)}
                  className="w-full text-left text-xs p-2 rounded-lg transition-all border border-transparent"
                  style={{ color: 'var(--cyber-muted)' }}
                  onMouseEnter={e => {
                    e.currentTarget.style.color = 'var(--cyber-cyan)'
                    e.currentTarget.style.borderColor = 'rgba(0,212,255,0.2)'
                    e.currentTarget.style.background = 'rgba(0,212,255,0.05)'
                  }}
                  onMouseLeave={e => {
                    e.currentTarget.style.color = 'var(--cyber-muted)'
                    e.currentTarget.style.borderColor = 'transparent'
                    e.currentTarget.style.background = 'transparent'
                  }}>
                  {p}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
