import { useEffect, useState } from 'react'
import { dashboardAPI, syncAPI } from '../services/api'
import { useNavigate } from 'react-router-dom'
import { RefreshCw, X } from 'lucide-react'
import api from '../services/api'

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [recentLogins, setRecentLogins] = useState([])
  const [activity, setActivity] = useState([])
  const [userMap, setUserMap] = useState({})
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [syncMsg, setSyncMsg] = useState('')
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [userActivity, setUserActivity] = useState([])
  const [drawerLoading, setDrawerLoading] = useState(false)
  const navigate = useNavigate()
  const username = localStorage.getItem('username')
  const fullName = localStorage.getItem('full_name')

  const fetchAll = async () => {
    setLoading(true)
    try {
      const usersRes = await api.get('/api/users?per_page=100')
      const map = {}
      ;(usersRes.data.users || []).forEach(u => {
        map[u.username] = u.full_name
      })
      setUserMap(map)

      const [statsRes, activityRes] = await Promise.all([
        dashboardAPI.getStats(),
        api.get('/api/activity?limit=200')
      ])
      setStats(statsRes.data.stats)

      const allLogs = activityRes.data.logs || []

      const loginMap = {}
      allLogs.forEach(log => {
        if (log.action === 'LOGIN' && !loginMap[log.username]) {
          loginMap[log.username] = {
            ...log,
            full_name: map[log.username] || log.username
          }
        }
      })
      const sortedLogins = Object.values(loginMap)
        .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
        .slice(0, 8)
      setRecentLogins(sortedLogins)
      setActivity(allLogs.slice(0, 10))
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchAll() }, [])

  const openProfileDrawer = async () => {
    setDrawerOpen(true)
    setDrawerLoading(true)
    try {
      const res = await api.get(`/api/activity?limit=200`)
      const logs = (res.data.logs || []).filter(l => l.username === username)
      setUserActivity(logs)
    } catch (e) {
      console.error(e)
    } finally {
      setDrawerLoading(false)
    }
  }

  const triggerSync = async () => {
    setSyncing(true); setSyncMsg('')
    try {
      await syncAPI.trigger()
      setSyncMsg('Sync completed!')
    } catch { setSyncMsg('Sync failed!') }
    finally { 
      setSyncing(false)
      fetchAll()
     }
  }

  const formatTime = (ts) => {
    if (!ts) return ''
    return new Date(ts).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  }

  const formatDate = (ts) => {
    if (!ts) return ''
    return new Date(ts).toLocaleString('en-GB').replace(',', ' ')
  }

  const actionBadge = (action) => {
    if (action === 'LOGIN') return 'bg-green-100 text-green-700'
    if (action === 'LOGOUT') return 'bg-slate-200 text-slate-600'
    if (action === 'LOGIN_DENIED') return 'bg-orange-100 text-orange-600'
    return 'bg-red-100 text-red-600'
  }

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <RefreshCw size={28} className="animate-spin text-blue-500" />
    </div>
  )

  if (!stats) return (
    <div className="flex items-center justify-center h-full text-red-500 text-sm">
      Failed to load dashboard. Check Flask logs.
    </div>
  )

  return (
    <div className="p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-slate-800">
          Dashboard <span className="font-normal text-slate-600">Welcome, {fullName || username}!</span>
        </h1>
        <button onClick={triggerSync} disabled={syncing}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-semibold transition disabled:opacity-60">
          <RefreshCw size={14} className={syncing ? 'animate-spin' : ''} />
          {syncing ? 'Syncing...' : 'Sync Now'}
        </button>
      </div>

      {syncMsg && (
        <div className="mb-4 px-4 py-2 bg-blue-50 border border-blue-200 text-blue-700 rounded-lg text-sm">{syncMsg}</div>
      )}

      {/* STAT CARDS */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5 mb-6">
        <div className="rounded-xl p-5 text-white relative overflow-hidden cursor-pointer hover:opacity-90 transition"
          style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)' }}
          onClick={() => navigate('/users')}>
          <p className="text-xs font-semibold uppercase tracking-widest opacity-80">Total Users</p>
          <p className="text-4xl font-bold mt-1">{stats.total_users}</p>
          <p className="text-xs mt-3 opacity-70 underline">View All Users →</p>
          <div className="absolute right-4 top-4 opacity-20">
            <svg width="52" height="52" fill="white" viewBox="0 0 24 24">
              <path d="M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5c-1.66 0-3 1.34-3 3s1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5C6.34 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z"/>
            </svg>
          </div>
        </div>

        <div className="rounded-xl p-5 text-white relative overflow-hidden cursor-pointer hover:opacity-90 transition"
          style={{ background: 'linear-gradient(135deg, #ec4899, #f97316)' }}
          onClick={() => navigate('/groups')}>
          <p className="text-xs font-semibold uppercase tracking-widest opacity-80">Total Groups</p>
          <p className="text-4xl font-bold mt-1">{stats.total_groups}</p>
          <p className="text-xs mt-3 opacity-70 underline">View All Groups →</p>
          <div className="absolute right-4 top-4 opacity-20">
            <svg width="52" height="52" fill="white" viewBox="0 0 24 24">
              <path d="M4 6H2v14c0 1.1.9 2 2 2h14v-2H4V6zm16-4H8c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/>
            </svg>
          </div>
        </div>

        {/* View Profile Card — opens drawer */}
        <div className="rounded-xl p-5 text-white relative overflow-hidden cursor-pointer hover:opacity-90 transition"
          style={{ background: 'linear-gradient(135deg, #06b6d4, #3b82f6)' }}
          onClick={openProfileDrawer}>
          <p className="text-xs font-semibold uppercase tracking-widest opacity-80">Active Session</p>
          <p className="text-2xl font-bold mt-1">{username}</p>
          <p className="text-xs mt-3 opacity-70 underline">View Profile →</p>
          <div className="absolute right-4 top-4 opacity-20">
            <svg width="52" height="52" fill="white" viewBox="0 0 24 24">
              <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z"/>
            </svg>
          </div>
        </div>
      </div>

      {/* Recently Logged In + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-6">
        {/* Recently Logged In */}
        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <div className="px-5 py-3 bg-blue-600">
            <span className="text-white text-sm font-semibold">Recently Logged In Users</span>
          </div>
          <div className="divide-y divide-slate-100">
            {recentLogins.length === 0 ? (
              <p className="text-center text-slate-400 py-6 text-sm">No recent logins</p>
            ) : recentLogins.map((u, i) => (
              <div key={i} className="flex items-center justify-between px-5 py-3 hover:bg-slate-50 cursor-pointer transition">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 font-bold text-sm">
                    {(u.full_name || u.username)[0].toUpperCase()}
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-800">{u.full_name}</p>
                    <p className="text-xs text-slate-400">{u.username}@company.local</p>
                    <p className="text-xs text-blue-500">Logged in: {formatDate(u.timestamp)}</p>
                  </div>
                </div>
                <span className="text-slate-300 text-lg">›</span>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Activity */}
        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <div className="px-5 py-3 bg-green-600">
            <span className="text-white text-sm font-semibold">Recent Activity</span>
          </div>
          <div className="divide-y divide-slate-100">
            {activity.length === 0 ? (
              <p className="text-center text-slate-400 py-6 text-sm">No activity yet.</p>
            ) : activity.map((a, i) => (
              <div key={i} className="flex items-center justify-between px-5 py-3 hover:bg-slate-50 transition">
                <div className="flex items-center gap-3">
                  <div className="w-7 h-7 rounded-full bg-slate-100 flex items-center justify-center text-slate-600 font-bold text-xs flex-shrink-0">
                    {a.username[0].toUpperCase()}
                  </div>
                  <div className="flex flex-col">
                    <span className="font-mono font-semibold text-slate-700 text-sm">{a.username}</span>
                    <span className="text-xs text-slate-400">{a.details}</span>
                  </div>
                  <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full whitespace-nowrap ${actionBadge(a.action)}`}>
                    {a.action}
                  </span>
                </div>
                <span className="text-xs text-slate-400 whitespace-nowrap font-mono">{formatTime(a.timestamp)}</span>
              </div>
            ))}
          </div>
          <div className="px-5 py-3 border-t border-slate-200 bg-slate-50 flex items-center justify-between">
            <span className="text-xs text-slate-400">Showing latest {activity.length} events</span>
            <button onClick={() => navigate('/activity')}
              className="text-xs font-semibold text-blue-600 hover:text-blue-800 hover:underline transition">
              View All Activity →
            </button>
          </div>
        </div>
      </div>

      {/* Groups Overview */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <div className="px-5 py-3 bg-cyan-600">
          <span className="text-white text-sm font-semibold">Groups Overview</span>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-0 divide-x divide-y divide-slate-100">
          {stats.groups_breakdown.map(g => (
            <div key={g.group_name} onClick={() => navigate('/groups')}
              className="p-5 hover:bg-slate-50 cursor-pointer transition">
              <p className="text-sm font-semibold text-slate-700">{g.group_name}</p>
              <p className="text-xs text-slate-400 mt-1">{g.member_count} members</p>
            </div>
          ))}
        </div>
      </div>

      {/* PROFILE DRAWER */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          {/* Backdrop */}
          <div className="absolute inset-0 bg-black/40" onClick={() => setDrawerOpen(false)} />

          {/* Drawer Panel */}
          <div className="relative w-full max-w-md bg-white h-full shadow-2xl flex flex-col z-10">
            {/* Drawer Header */}
            <div className="flex items-center justify-between px-6 py-4 bg-gradient-to-r from-cyan-600 to-blue-600 text-white">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-white/20 flex items-center justify-center font-bold text-lg">
                  {(fullName || username || '?')[0].toUpperCase()}
                </div>
                <div>
                  <p className="font-bold text-base">{fullName}</p>
                  <p className="text-xs opacity-80">{username}@company.local</p>
                </div>
              </div>
              <button onClick={() => setDrawerOpen(false)}
                className="p-1.5 rounded-lg hover:bg-white/20 transition">
                <X size={18} />
              </button>
            </div>

            {/* Action Stats Bar */}
            {!drawerLoading && (
              <div className="flex divide-x divide-slate-200 border-b border-slate-200 bg-slate-50">
                {['LOGIN', 'LOGOUT', 'LOGIN_DENIED'].map(type => {
                  const count = userActivity.filter(a => a.action === type).length
                  return (
                    <div key={type} className="flex-1 py-3 text-center">
                      <p className="text-lg font-bold text-slate-700">{count}</p>
                      <p className="text-xs text-slate-400">{type.replace('_', ' ')}</p>
                    </div>
                  )
                })}
                <div className="flex-1 py-3 text-center">
                  <p className="text-lg font-bold text-slate-700">{userActivity.length}</p>
                  <p className="text-xs text-slate-400">TOTAL</p>
                </div>
              </div>
            )}

            {/* Activity List */}
            <div className="flex-1 overflow-y-auto">
              {drawerLoading ? (
                <div className="flex items-center justify-center h-40">
                  <RefreshCw size={22} className="animate-spin text-blue-500" />
                </div>
              ) : userActivity.length === 0 ? (
                <p className="text-center text-slate-400 py-10 text-sm">No activity found for this user.</p>
              ) : (
                <div className="divide-y divide-slate-100">
                  <div className="px-5 py-2 bg-slate-50 border-b border-slate-200">
                    <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">Action History</span>
                  </div>
                  {userActivity.map((a, i) => (
                    <div key={i} className="flex items-center justify-between px-5 py-3 hover:bg-slate-50 transition">
                      <div className="flex flex-col gap-0.5">
                        <span className={`text-xs font-bold px-2 py-0.5 rounded-full w-fit ${actionBadge(a.action)}`}>
                          {a.action}
                        </span>
                        {a.details && <span className="text-xs text-slate-400 mt-0.5">{a.details}</span>}
                      </div>
                      <div className="text-right">
                        <p className="text-xs font-mono text-slate-500">{formatTime(a.timestamp)}</p>
                        <p className="text-xs text-slate-400">{formatDate(a.timestamp)}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
