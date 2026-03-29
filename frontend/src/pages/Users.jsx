import { useEffect, useState, useCallback } from 'react'
import { usersAPI } from '../services/api'
import { Search, RefreshCw, X } from 'lucide-react'

export default function Users() {
  const [allUsers, setAllUsers]   = useState([])
  const [filtered, setFiltered]   = useState([])
  const [total, setTotal]         = useState(0)
  const [loading, setLoading]     = useState(true)
  const [search, setSearch]       = useState('')
  const [selected, setSelected]   = useState(null)

  // Fetch all users once on mount
  const fetchUsers = async () => {
    setLoading(true)
    try {
      const res = await usersAPI.getAll({ per_page: 100 })
      setAllUsers(res.data.users)
      setFiltered(res.data.users)
      setTotal(res.data.total)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { fetchUsers() }, [])

  // Real-time filter as user types
  useEffect(() => {
    if (!search.trim()) {
      setFiltered(allUsers)
      return
    }
    const q = search.toLowerCase()
    const results = allUsers.filter(u =>
      u.username?.toLowerCase().includes(q) ||
      u.full_name?.toLowerCase().includes(q) ||
      u.email?.toLowerCase().includes(q) ||
      u.groups?.some(g => g.toLowerCase().includes(q))
    )
    setFiltered(results)
  }, [search, allUsers])

  const fetchUser = async (username) => {
    try {
      const res = await usersAPI.getOne(username)
      setSelected(res.data.user)
    } catch (e) { console.error(e) }
  }

  return (
    <div className="p-6">
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-bold text-slate-800">👥 User Management</h1>
        <span className="bg-blue-600 text-white text-xs font-bold px-3 py-1 rounded-full">
          {filtered.length} {search ? 'results' : 'Users'}
        </span>
      </div>

      {/* Real-time Search */}
      <div className="flex gap-2 mb-4">
        <div className="relative flex-1 max-w-lg">
          <Search size={15} className="absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search users by name, email, or username..."
            className="w-full pl-9 pr-9 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            autoFocus
          />
          {search && (
            <button onClick={() => setSearch('')}
              className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600">
              <X size={15} />
            </button>
          )}
        </div>
        <button onClick={() => { setSearch(''); fetchUsers() }}
          className="flex items-center gap-1.5 px-4 py-2 text-sm border border-slate-300 rounded-lg hover:bg-slate-50 transition text-slate-600">
          <RefreshCw size={13} /> Refresh
        </button>
      </div>

      {/* Live results hint */}
      {search && (
        <p className="text-xs text-slate-400 mb-3">
          🔍 Showing {filtered.length} of {total} users matching "{search}"
        </p>
      )}

      {/* Table */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden">
        <div className="px-5 py-3 bg-blue-600">
          <span className="text-white text-sm font-semibold">≡ All Users</span>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr style={{ background: '#2563eb' }}>
              <th className="text-left px-4 py-3 text-white font-semibold">👤 USERNAME</th>
              <th className="text-left px-4 py-3 text-white font-semibold">📛 DISPLAY NAME</th>
              <th className="text-left px-4 py-3 text-white font-semibold">✉️ EMAIL</th>
              <th className="text-left px-4 py-3 text-white font-semibold">👥 GROUPS</th>
              <th className="text-left px-4 py-3 text-white font-semibold">⚙️ ACTIONS</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="text-center py-10 text-slate-400">
                <RefreshCw size={20} className="animate-spin inline mr-2" />Loading...
              </td></tr>
            ) : filtered.length === 0 ? (
              <tr><td colSpan={5} className="text-center py-10 text-slate-400">
                No users found matching "{search}"
              </td></tr>
            ) : filtered.map((u, i) => (
              <tr key={u.username}
                className={`border-b border-slate-100 hover:bg-blue-50 transition
                  ${i % 2 === 0 ? 'bg-white' : 'bg-slate-50'}`}>
                <td className="px-4 py-2.5 font-mono font-bold text-slate-800">{u.username}</td>
                <td className="px-4 py-2.5 text-slate-700">{u.full_name}</td>
                <td className="px-4 py-2.5 text-slate-500">{u.email || `${u.username}@company.local`}</td>
                <td className="px-4 py-2.5">
                  <span className="bg-blue-100 text-blue-700 text-xs font-semibold px-2.5 py-1 rounded-full">
                    {u.groups?.length || 0} {u.groups?.length === 1 ? 'group' : 'groups'}
                  </span>
                </td>
                <td className="px-4 py-2.5">
                  <button onClick={() => fetchUser(u.username)}
                    className="text-white text-xs font-semibold px-4 py-1.5 rounded-lg transition hover:opacity-80"
                    style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)' }}>
                    Show
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Footer */}
        <div className="px-5 py-3 bg-slate-50 border-t border-slate-100 text-xs text-slate-400">
          {search
            ? `${filtered.length} result${filtered.length !== 1 ? 's' : ''} for "${search}"`
            : `${total} total users in directory`}
        </div>
      </div>

      {/* User Detail Modal */}
      {selected && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
          onClick={() => setSelected(null)}>
          <div className="bg-white rounded-2xl shadow-2xl p-7 w-full max-w-md"
            onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-5">
              <h2 className="text-lg font-bold text-slate-800">{selected.full_name}</h2>
              <button onClick={() => setSelected(null)}
                className="p-1 rounded-full hover:bg-slate-100 transition">
                <X size={18} className="text-slate-400" />
              </button>
            </div>
            <div className="space-y-3 text-sm">
              {[
                ['Username',    <span className="font-mono font-bold text-blue-700">{selected.username}</span>],
                ['Full Name',   selected.full_name],
                ['Email',       selected.email || `${selected.username}@company.local`],
                ['Status',      <span className={`font-bold ${selected.status === 'ACTIVE' ? 'text-green-600' : 'text-red-500'}`}>{selected.status}</span>],
                ['Last Synced', new Date(selected.last_synced).toLocaleString()],
              ].map(([label, value]) => (
                <div key={label} className="flex justify-between items-center py-1.5 border-b border-slate-100">
                  <span className="text-slate-500">{label}</span>
                  <span className="text-slate-800">{value}</span>
                </div>
              ))}
              <div className="pt-1">
                <span className="text-slate-500 block mb-2">Groups</span>
                <div className="flex flex-wrap gap-2">
                  {selected.groups?.length
                    ? selected.groups.map(g => (
                        <span key={g} className="bg-blue-100 text-blue-700 text-xs px-3 py-1 rounded-full font-semibold">{g}</span>
                      ))
                    : <span className="text-slate-400 text-xs">No groups assigned</span>}
                </div>
              </div>
              <div className="pt-1 text-xs text-slate-400 break-all">
                <span className="font-medium">DN: </span>{selected.ldap_dn}
              </div>
            </div>
            <button onClick={() => setSelected(null)}
              className="mt-5 w-full bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium py-2 rounded-lg transition text-sm">
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
