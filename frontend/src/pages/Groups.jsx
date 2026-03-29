import { useEffect, useState } from 'react'
import { groupsAPI } from '../services/api'
import { RefreshCw } from 'lucide-react'

export default function Groups() {
  const [groups, setGroups]   = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    groupsAPI.getAll()
      .then(res => setGroups(res.data.groups))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <RefreshCw size={28} className="animate-spin text-blue-500" />
    </div>
  )

  return (
    <div className="p-6">
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-bold text-slate-800">⊞ Group Management</h1>
        <span className="bg-green-500 text-white text-xs font-bold px-3 py-1 rounded-full">
          {groups.length} Groups
        </span>
      </div>

      {/* Group Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {groups.map(g => (
          <div key={g.group_name} className="bg-white rounded-xl shadow-sm overflow-hidden">

            {/* Card Header - green */}
            <div className="px-5 py-3 flex items-center justify-between"
              style={{ background: '#16a34a' }}>
              <span className="text-white font-semibold text-sm">
                👥 {g.group_name}
              </span>
              <span className="bg-white text-green-700 text-xs font-bold px-2 py-0.5 rounded-full">
                {g.member_count}
              </span>
            </div>

            {/* Members list */}
            <div className="px-5 py-3">
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2 flex items-center gap-1">
                👤 Members
                <span className="bg-blue-100 text-blue-700 text-xs font-bold px-1.5 py-0.5 rounded-full ml-1">
                  {g.members.length}
                </span>
              </p>
              <div className="divide-y divide-slate-100">
                {g.members.map(m => (
                  <div key={m.username}
                    className="flex items-center gap-2 py-1.5 hover:bg-slate-50 transition rounded">
                    <span className={`w-2 h-2 rounded-full flex-shrink-0
                      ${m.status === 'ACTIVE' ? 'bg-green-500' : 'bg-red-400'}`} />
                    <span className="font-mono text-sm text-slate-700 font-semibold">
                      {m.username}
                    </span>
                    {m.full_name && (
                      <span className="text-xs text-slate-400">— {m.full_name}</span>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* DN footer */}
            <div className="px-5 py-2 bg-slate-50 border-t border-slate-100">
              <p className="text-xs text-slate-400 truncate">
                DN: {g.ldap_dn}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
