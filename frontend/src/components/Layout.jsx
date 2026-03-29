import { useState, useEffect } from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { LayoutDashboard, Users, UsersRound, RefreshCw, LogOut, Shield, Activity, Settings } from 'lucide-react'

export default function Layout() {
  const navigate = useNavigate()
  const username  = localStorage.getItem('username')
  const fullName  = localStorage.getItem('full_name')

  // Listen for logout from other tabs
  useEffect(() => {
    const handleStorageChange = (e) => {
      if (e.key === 'token' && !e.newValue) {
        navigate('/login')
      }
    }
    window.addEventListener('storage', handleStorageChange)
    return () => window.removeEventListener('storage', handleStorageChange)
  }, [])

  const logout = async () => {
    try {
      await fetch('/auth/logout', {
        method: 'POST',
        headers: { Authorization: `Bearer ${localStorage.getItem('token')}` }
      })
    } catch {}
    localStorage.clear()
    navigate('/login')
  }

  const navItems = [
    { to: '/dashboard', icon: <LayoutDashboard size={18} />, label: 'Dashboard'    },
    { to: '/users',     icon: <Users size={18} />,           label: 'Users'        },
    { to: '/groups',    icon: <UsersRound size={18} />,      label: 'Groups'       },
    { to: '/activity',  icon: <Activity size={18} />,        label: 'Activity Log' },
    { to: '/sync',      icon: <RefreshCw size={18} />,       label: 'Sync'         },
    { to: '/admin/config', icon: <Settings size={18} />,     label: 'Admin Config' },
  ]

  return (
    <div className="flex h-screen bg-slate-100">
      {/* SIDEBAR */}
      <aside className="w-60 bg-slate-900 text-white flex flex-col">
        {/* Logo */}
        <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-700">
          <Shield size={22} className="text-blue-400" />
          <span className="font-bold text-lg tracking-wide">LDAP Portal</span>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-1">
          {navItems.map(item => (
            <NavLink key={item.to} to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all
                ${isActive
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-white'}`
              }>
              {item.icon}{item.label}
            </NavLink>
          ))}
        </nav>

        {/* User + Logout */}
        <div className="px-4 py-4 border-t border-slate-700">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400">Logged in as</p>
              <p className="text-sm font-semibold text-white">{fullName || username}</p>
              <p className="text-xs text-slate-500">{username}</p>
            </div>
            <button onClick={logout}
              className="p-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-slate-800 transition"
              title="Logout">
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      {/* MAIN */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  )
}
