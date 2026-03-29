import { useEffect, useState } from 'react'
import { RefreshCw, Settings, Server, Database, Clock } from 'lucide-react'
import { adminAPI } from '../services/api'

function ConfigCard({ title, icon, entries }) {
  return (
    <div className="bg-white rounded-xl shadow-sm overflow-hidden">
      <div className="px-5 py-3 bg-slate-800 text-white flex items-center gap-2">
        {icon}
        <span className="text-sm font-semibold">{title}</span>
      </div>
      <div className="divide-y divide-slate-100">
        {entries.map(([key, value]) => (
          <div key={key} className="px-5 py-3 flex items-center justify-between gap-4">
            <span className="text-xs text-slate-500 uppercase tracking-wide">{key}</span>
            <span className="text-sm text-slate-800 font-mono break-all text-right">
              {String(value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function AdminConfig() {
  const [config, setConfig] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchConfig = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await adminAPI.getConfig()
      setConfig(res.data.config)
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to load configuration')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchConfig() }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <RefreshCw size={28} className="animate-spin text-blue-500" />
      </div>
    )
  }

  if (error || !config) {
    return (
      <div className="p-6">
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-4 py-3 text-sm">
          {error || 'Configuration is unavailable'}
        </div>
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Admin Configuration</h1>
          <p className="text-slate-500 text-sm mt-1">Read-only operational settings for LDAP Portal</p>
        </div>
        <button
          onClick={fetchConfig}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-semibold transition"
        >
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <ConfigCard
          title="Application"
          icon={<Settings size={16} />}
          entries={Object.entries(config.application || {})}
        />
        <ConfigCard
          title="LDAP"
          icon={<Server size={16} />}
          entries={Object.entries(config.ldap || {})}
        />
        <ConfigCard
          title="Database"
          icon={<Database size={16} />}
          entries={Object.entries(config.database || {})}
        />
        <ConfigCard
          title="Sync"
          icon={<Clock size={16} />}
          entries={Object.entries(config.sync || {})}
        />
      </div>

      <div className="mt-5">
        <ConfigCard
          title="Delta Sync"
          icon={<Clock size={16} />}
          entries={Object.entries(config.delta_sync || {})}
        />
      </div>
    </div>
  )
}
