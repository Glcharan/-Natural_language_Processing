import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { GoogleOAuthProvider } from '@react-oauth/google'
import App from './App'
import './index.css'

// Request browser notification permission early
if ('Notification' in window && Notification.permission === 'default') {
  Notification.requestPermission()
}

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || ''

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <BrowserRouter>
        <App />
        <Toaster
          position="bottom-right"
          toastOptions={{
            style: {
              background: 'var(--cyber-card, #0d1f3c)',
              color: 'var(--cyber-text, #c9d1d9)',
              border: '1px solid var(--cyber-border, #1a3a5c)',
              fontFamily: 'Inter, sans-serif',
            },
            success: { iconTheme: { primary: '#00ff88', secondary: '#0d1f3c' } },
            error:   { iconTheme: { primary: '#ff3366', secondary: '#0d1f3c' } },
          }}
        />
      </BrowserRouter>
    </GoogleOAuthProvider>
  </React.StrictMode>
)

