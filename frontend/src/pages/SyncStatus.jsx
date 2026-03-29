import { useEffect, useState } from 'react'
import { syncAPI } from '../services/api'
import { RefreshCw, CheckCircle, XCircle, Clock, Users, UsersRound } from 'lucide-react'

export default function SyncStatus() {
  const [data, setData]       = useState(null)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [msg, setMsg]         = useState('')

  const fetchStatus = async () => {
    try {
      const res = await syncAPI.getStatus()
      setData(res.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchStatus() }, [])

  const triggerSync = async () => {
    setSyncing(true)
    setMsg('')
    try {
      await syncAPI.trigger()
      setMsg('✅ Full sync completed successfully!')
    } catch (e) {
      setMsg('❌ Sync failed. Check server logs.')
    } finally {
      setSyncing(false)
      fetchStatus()
    }
  }

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <RefreshCw size={28} className="animate-spin text-blue-500" />
    </div>
  )

  const { stats, recent_syncs } = data

  return (
    <div className="p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Sync Status</h1>
          <p className="text-slate-500 text-sm mt-1">LDAP → PostgreSQL sync history</p>
        </div>
        <button
          onClick={triggerSync}
          disabled={syncing}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 rounded-lg text-sm font-semibold transition disabled:opacity-60"
        >
          <RefreshCw size={16} className={syncing ? 'animate-spin' : ''} />
          {syncing ? 'Syncing...' : 'Run Full Sync'}
        </button>
      </div>

      {msg && (
        <div className="mb-6 px-4 py-3 bg-blue-50 border border-blue-200 text-blue-700 rounded-lg text-sm">
          {msg}
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Total Users',    value: stats.total_users,    icon: <Users size={18} className="text-blue-600" />,    bg: 'bg-blue-50'   },
          { label: 'Active Users',   value: stats.active_users,   icon: <CheckCircle size={18} className="text-green-600" />, bg: 'bg-green-50' },
          { label: 'Disabled Users', value: stats.disabled_users, icon: <XCircle size={18} className="text-red-500" />,   bg: 'bg-red-50'    },
          { label: 'Total Groups',   value: stats.total_groups,   icon: <UsersRound size={18} className="text-purple-600"/>, bg: 'bg-purple-50'},
        ].map(s => (
          <div key={s.label} className="bg-white rounded-xl shadow-sm p-5 flex items-center gap-4">
            <div className={`p-2.5 rounded-lg ${s.bg}`}>{s.icon}</div>
            <div>
              <p className="text-xs text-slate-500">{s.label}</p>
              <p className="text-2xl font-bold text-slate-800">{s.value}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Syncs Table */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100">
          <h2 className="font-semibold text-slate-700">Recent Sync History</h2>
        </div>
        <table className="w-full text-sm">
          <thead className="bg-slate-50">
            <tr>
              <th className="text-left px-6 py-3 text-slate-500 font-medium">Type</th>
              <th className="text-left px-6 py-3 text-slate-500 font-medium">Started</th>
              <th className="text-left px-6 py-3 text-slate-500 font-medium">Completed</th>
              <th className="text-left px-6 py-3 text-slate-500 font-medium">Status</th>
              <th className="text-left px-6 py-3 text-slate-500 font-medium">Users</th>
              <th className="text-left px-6 py-3 text-slate-500 font-medium">Groups</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {recent_syncs.length === 0 ? (
              <tr><td colSpan={6} className="text-center py-8 text-slate-400">No sync history yet</td></tr>
            ) : recent_syncs.map((s, i) => (
              <tr key={i} className="hover:bg-slate-50">
                <td className="px-6 py-3">
                  <span className="bg-blue-100 text-blue-700 text-xs font-semibold px-2.5 py-1 rounded-full">
                    {s.sync_type}
                  </span>
                </td>
                <td className="px-6 py-3 text-slate-600">
                  <div className="flex items-center gap-1.5">
                    <Clock size={13} className="text-slate-400" />
                    {new Date(s.started_at).toLocaleString()}
                  </div>
                </td>
                <td className="px-6 py-3 text-slate-600">
                  {s.completed_at ? new Date(s.completed_at).toLocaleString() : '—'}
                </td>
                <td className="px-6 py-3">
                  <span className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-1 rounded-full
                    ${s.status === 'SUCCESS'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-red-100 text-red-600'}`}>
                    {s.status === 'SUCCESS'
                      ? <CheckCircle size={11} />
                      : <XCircle size={11} />}
                    {s.status}
                  </span>
                </td>
                <td className="px-6 py-3 text-slate-700 font-medium">{s.users_processed}</td>
                <td className="px-6 py-3 text-slate-700 font-medium">{s.groups_processed}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
