import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Shield, Eye, EyeOff, Lock, User } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useGoogleLogin } from '@react-oauth/google'
import toast from 'react-hot-toast'
import ParticleBackground from '../animations/ParticleBackground'

// Official Google "G" multi-colour logo
function GoogleLogo() {
  return (
    <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/>
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/>
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/>
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/>
      <path fill="none" d="M0 0h48v48H0z"/>
    </svg>
  )
}

export default function Login() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPwd, setShowPwd]   = useState(false)
  const [loading, setLoading]   = useState(false)
  const [gLoading, setGLoading] = useState(false)

  const { login, loginWithGoogle } = useAuth()
  const { isDark } = useTheme()
  const navigate   = useNavigate()

  // ── Username / password submit ────────────────────────────────────────────────
  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!username || !password) return toast.error('Enter credentials')
    setLoading(true)
    try {
      await login(username, password)
      navigate('/')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  // ── Google OAuth (implicit flow — opens Google popup) ─────────────────────────
  const googleLogin = useGoogleLogin({
    onSuccess: async (tokenResponse) => {
      setGLoading(true)
      try {
        // tokenResponse.access_token is the Google OAuth2 access token.
        // The backend will call https://www.googleapis.com/oauth2/v3/userinfo to get the profile.
        await loginWithGoogle(tokenResponse.access_token)
        navigate('/')
      } catch (err) {
        toast.error(err.response?.data?.detail || 'Google sign-in failed')
      } finally {
        setGLoading(false)
      }
    },
    onError: () => toast.error('Google sign-in was cancelled or failed'),
    flow: 'implicit',
  })

  return (
    <div className="min-h-screen cyber-grid flex items-center justify-center"
      style={{ background: 'var(--cyber-bg)' }}>
      {isDark && <ParticleBackground />}

      <motion.div
        initial={{ opacity: 0, scale: 0.9, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="relative z-10 w-full max-w-md px-4"
      >
        <div className="glass rounded-2xl p-8 border glow-cyan" style={{ borderColor: 'var(--glass-border)' }}>

          {/* ── Header ──────────────────────────────────────────────────────── */}
          <div className="text-center mb-8">
            <motion.div
              animate={{ rotate: [0, 5, -5, 0] }}
              transition={{ duration: 4, repeat: Infinity }}
              className="w-16 h-16 mx-auto mb-4 rounded-2xl flex items-center justify-center"
              style={{ background: 'rgba(0,212,255,0.1)', border: '1px solid rgba(0,212,255,0.3)' }}
            >
              <Shield className="w-8 h-8" style={{ color: 'var(--cyber-cyan)' }} />
            </motion.div>
            <h1 className="text-2xl font-bold text-glow-cyan" style={{ color: 'var(--cyber-text)' }}>
              CyberDefense SOC
            </h1>
            <p className="text-sm mt-1 font-mono" style={{ color: 'var(--cyber-muted)' }}>
              Autonomous AI Cyber Defense System
            </p>
          </div>

          {/* ── Google Sign-in button ────────────────────────────────────────── */}
          <motion.button
            id="google-signin-btn"
            type="button"
            onClick={() => googleLogin()}
            disabled={gLoading || loading}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.97 }}
            className="w-full flex items-center justify-center gap-3 py-3 rounded-lg font-semibold text-sm transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            style={{
              background: 'var(--cyber-surface)',
              border: '1px solid var(--cyber-border)',
              color: 'var(--cyber-text)',
            }}
            onMouseEnter={e => (e.currentTarget.style.borderColor = '#4285F4')}
            onMouseLeave={e => (e.currentTarget.style.borderColor = 'var(--cyber-border)')}
          >
            {gLoading ? (
              <motion.span
                className="w-4 h-4 border-2 border-t-transparent rounded-full"
                style={{ borderColor: '#4285F4' }}
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
              />
            ) : (
              <GoogleLogo />
            )}
            {gLoading ? 'Signing in with Google…' : 'Sign in with Google'}
          </motion.button>

          {/* ── OR divider ───────────────────────────────────────────────────── */}
          <div className="flex items-center gap-3 my-6">
            <div className="flex-1 h-px" style={{ background: 'var(--cyber-border)' }} />
            <span className="text-xs font-mono uppercase tracking-widest" style={{ color: 'var(--cyber-muted)' }}>
              or
            </span>
            <div className="flex-1 h-px" style={{ background: 'var(--cyber-border)' }} />
          </div>

          {/* ── Username / Password form ─────────────────────────────────────── */}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-mono uppercase tracking-wider mb-1.5"
                style={{ color: 'var(--cyber-muted)' }}>Username</label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: 'var(--cyber-muted)' }} />
                <input
                  id="login-username"
                  type="text"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                  placeholder="admin"
                  className="w-full rounded-lg pl-10 pr-4 py-3 font-mono text-sm outline-none transition-all border"
                  style={{
                    background: 'var(--cyber-surface)',
                    borderColor: 'var(--cyber-border)',
                    color: 'var(--cyber-text)',
                  }}
                  onFocus={e => (e.target.style.borderColor = 'var(--cyber-cyan)')}
                  onBlur={e => (e.target.style.borderColor = 'var(--cyber-border)')}
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-mono uppercase tracking-wider mb-1.5"
                style={{ color: 'var(--cyber-muted)' }}>Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: 'var(--cyber-muted)' }} />
                <input
                  id="login-password"
                  type={showPwd ? 'text' : 'password'}
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-lg pl-10 pr-10 py-3 font-mono text-sm outline-none transition-all border"
                  style={{
                    background: 'var(--cyber-surface)',
                    borderColor: 'var(--cyber-border)',
                    color: 'var(--cyber-text)',
                  }}
                  onFocus={e => (e.target.style.borderColor = 'var(--cyber-cyan)')}
                  onBlur={e => (e.target.style.borderColor = 'var(--cyber-border)')}
                />
                <button
                  id="toggle-password-visibility"
                  type="button"
                  onClick={() => setShowPwd(!showPwd)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors"
                  style={{ color: 'var(--cyber-muted)' }}
                >
                  {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <motion.button
              id="login-submit-btn"
              type="submit"
              disabled={loading || gLoading}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="w-full py-3 rounded-lg font-bold text-sm tracking-wider uppercase transition-all disabled:opacity-50 disabled:cursor-not-allowed glow-cyan"
              style={{ background: 'var(--cyber-cyan)', color: 'var(--cyber-bg)' }}
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <motion.span
                    className="w-4 h-4 border-2 border-t-transparent rounded-full"
                    style={{ borderColor: 'var(--cyber-bg)' }}
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                  />
                  Authenticating…
                </span>
              ) : 'Access SOC Dashboard'}
            </motion.button>
          </form>
        </div>
      </motion.div>
    </div>
  )
}
