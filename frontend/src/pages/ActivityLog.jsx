import { useEffect, useState } from 'react'
import { RefreshCw } from 'lucide-react'
import api from '../services/api'

export default function ActivityLog() {
  const [logs, setLogs]       = useState([])
  const [total, setTotal]     = useState(0)
  const [loading, setLoading] = useState(true)
  const [page, setPage]       = useState(1)
  const perPage = 20

  const fetchLogs = async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * perPage
      const res = await api.get(`/api/activity?limit=${perPage}&offset=${offset}`)
      setLogs(res.data.logs)
      setTotal(res.data.total)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { fetchLogs() }, [page])

  const formatTs = (ts) => {
    if (!ts) return ''
    return new Date(ts).toLocaleString('en-GB').replace(',', '')
  }

  const totalPages = Math.ceil(total / perPage)

  return (
    <div className="p-6">
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-bold text-slate-800">↺ Activity Log</h1>
        <span className="bg-yellow-400 text-white text-xs font-bold px-3 py-1 rounded-full">
          {total} Records
        </span>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        {/* Table header bar */}
        <div className="px-5 py-3 bg-yellow-400">
          <span className="text-white text-sm font-semibold">≡ Recent Activity</span>
        </div>

        <table className="w-full text-sm">
          <thead>
            <tr style={{ background: '#2563eb' }}>
              <th className="text-left px-5 py-3 text-white font-semibold">
                <span className="flex items-center gap-1">👤 USERNAME</span>
              </th>
              <th className="text-left px-5 py-3 text-white font-semibold">
                <span className="flex items-center gap-1">⚡ ACTION</span>
              </th>
              <th className="text-left px-5 py-3 text-white font-semibold">
                <span className="flex items-center gap-1">ℹ️ DETAILS</span>
              </th>
              <th className="text-left px-5 py-3 text-white font-semibold">
                <span className="flex items-center gap-1">🕐 TIMESTAMP</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={4} className="text-center py-10 text-slate-400">
                <RefreshCw size={20} className="animate-spin inline mr-2" />Loading...
              </td></tr>
            ) : logs.length === 0 ? (
              <tr><td colSpan={4} className="text-center py-10 text-slate-400">No activity records found</td></tr>
            ) : logs.map((log, i) => (
              <tr key={i}
                className={`border-b border-slate-100 hover:bg-blue-50 transition
                  ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50'}`}>
                <td className="px-5 py-3 font-mono font-bold text-slate-800">{log.username}</td>
                <td className="px-5 py-3">
                  <span className={`text-xs font-bold px-2.5 py-1 rounded-full
                    ${log.action === 'LOGIN'        ? 'bg-green-500 text-white'  :
                      log.action === 'LOGOUT'       ? 'bg-slate-500 text-white'  :
                      log.action === 'LOGIN_FAILED' ? 'bg-red-500 text-white'    :
                      log.action === 'LOGIN_DENIED' ? 'bg-orange-500 text-white' :
                      'bg-blue-500 text-white'}`}>
                    {log.action}
                  </span>
                </td>
                <td className="px-5 py-3 text-slate-600">{log.details}</td>
                <td className="px-5 py-3 text-slate-500 font-mono text-xs">{formatTs(log.timestamp)}</td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Pagination */}
        <div className="flex items-center justify-between px-5 py-3 border-t border-slate-100 bg-slate-50">
          <span className="text-sm text-slate-500">
            Showing {((page-1)*perPage)+1}–{Math.min(page*perPage, total)} of {total} records
          </span>
          <div className="flex gap-2">
            {Array.from({ length: totalPages }, (_, i) => i + 1).map(p => (
              <button key={p} onClick={() => setPage(p)}
                className={`w-8 h-8 rounded-lg text-sm font-semibold transition
                  ${p === page
                    ? 'bg-blue-600 text-white'
                    : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'}`}>
                {p}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
