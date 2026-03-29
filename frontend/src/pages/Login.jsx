import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { authAPI } from '../services/api'
import { Loader } from 'lucide-react'

export default function Login() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [countdown, setCountdown] = useState(null)
  const intervalRef = useRef(null)
  const navigate = useNavigate()

  const startCountdown = () => {
    let count = 5
    setCountdown(count)
    intervalRef.current = setInterval(() => {
      count -= 1
      setCountdown(count)
      if (count <= 0) {
        clearInterval(intervalRef.current)
        window.location.reload()
      }
    }, 1000)
  }

  const handleLogin = async (e) => {
    e.preventDefault()
    if (intervalRef.current) clearInterval(intervalRef.current)
    setError('')
    setCountdown(null)
    setLoading(true)
    try {
      const res = await authAPI.login(username, password)
      localStorage.setItem('token', res.data.token)
      localStorage.setItem('username', res.data.username)
      localStorage.setItem('full_name', res.data.full_name)
      navigate('/dashboard')
    } catch (err) {
      const msg = err.response?.data?.error || 'Login failed'
      setError(msg)
      if (
        msg === 'Invalid credentials' ||
        msg === 'Account is disabled. Contact your administrator.'
      ) {
        startCountdown()
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    return () => { if (intervalRef.current) clearInterval(intervalRef.current) }
  }, [])

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col items-center justify-center px-4">
      <div className="bg-white rounded-2xl shadow-lg p-8 w-full max-w-md">
        <div className="flex flex-col items-center mb-6">
          <div className="mb-4">
            <svg width="56" height="56" viewBox="0 0 56 56" fill="none">
              <rect x="20" y="4" width="16" height="12" rx="3" fill="#3b82f6"/>
              <rect x="4" y="36" width="16" height="12" rx="3" fill="#3b82f6"/>
              <rect x="36" y="36" width="16" height="12" rx="3" fill="#3b82f6"/>
              <line x1="28" y1="16" x2="12" y2="36" stroke="#3b82f6" strokeWidth="2.5"/>
              <line x1="28" y1="16" x2="44" y2="36" stroke="#3b82f6" strokeWidth="2.5"/>
            </svg>
          </div>
          <h1 className="text-2xl font-bold text-slate-800">LDAP Portal</h1>
          <p className="text-slate-500 text-sm mt-1">Sign in to your account</p>
        </div>

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">Username</label>
            <div className="flex border border-slate-300 rounded-lg overflow-hidden focus-within:ring-2 focus-within:ring-blue-500">
              <span className="bg-slate-50 px-3 flex items-center border-r border-slate-300 text-slate-400">
                <svg width="16" height="16" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 12c2.7 0 4.8-2.1 4.8-4.8S14.7 2.4 12 2.4 7.2 4.5 7.2 7.2 9.3 12 12 12zm0 2.4c-3.2 0-9.6 1.6-9.6 4.8v2.4h19.2v-2.4c0-3.2-6.4-4.8-9.6-4.8z"/>
                </svg>
              </span>
              <input
                type="text"
                value={username}
                onChange={e => setUsername(e.target.value)}
                placeholder="Enter your username"
                className="flex-1 px-4 py-2.5 text-sm focus:outline-none"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-700 mb-1">Password</label>
            <div className="flex border border-slate-300 rounded-lg overflow-hidden focus-within:ring-2 focus-within:ring-blue-500">
              <span className="bg-slate-50 px-3 flex items-center border-r border-slate-300 text-slate-400">
                <svg width="16" height="16" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M18 8h-1V6c0-2.8-2.2-5-5-5S7 3.2 7 6v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm-6 9c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2zm3.1-9H8.9V6c0-1.7 1.4-3.1 3.1-3.1 1.7 0 3.1 1.4 3.1 3.1v2z"/>
                </svg>
              </span>
              <input
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="flex-1 px-4 py-2.5 text-sm focus:outline-none"
                required
              />
            </div>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-600 text-sm px-4 py-2.5 rounded-lg">
              <p>{error}</p>
              {countdown !== null && (
                <p className="text-xs text-red-400 mt-1">
                  Page refreshes in <span className="font-bold">{countdown}s</span>...
                </p>
              )}
            </div>
          )}

          <button
            type="submit"
            disabled={loading || countdown !== null}
            className="w-full text-white font-semibold py-3 rounded-lg transition flex items-center justify-center gap-2 disabled:opacity-60"
            style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6, #3b82f6)' }}
          >
            {loading
              ? <><Loader size={16} className="animate-spin" /> Signing in...</>
              : countdown !== null
              ? <>⏳ Wait {countdown}s...</>
              : <>→ Sign In</>}
          </button>

          <p className="text-center text-xs text-slate-500 mt-2">
            Use your LDAP credentials to login
          </p>
        </form>
      </div>

      <p className="text-xs text-slate-400 mt-4">
        Example: Username: jsmith &nbsp;|&nbsp; Password: Password123
      </p>
    </div>
  )
}
