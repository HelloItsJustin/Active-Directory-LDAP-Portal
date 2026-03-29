import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Login       from './pages/Login'
import Dashboard   from './pages/Dashboard'
import Users       from './pages/Users'
import Groups      from './pages/Groups'
import SyncStatus  from './pages/SyncStatus'
import ActivityLog from './pages/ActivityLog'
import AdminConfig from './pages/AdminConfig'
import Layout      from './components/Layout'

const PrivateRoute = ({ children }) => {
  const token = localStorage.getItem('token')
  return token ? children : <Navigate to="/login" />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
          <Route index element={<Navigate to="/dashboard" />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="users"     element={<Users />} />
          <Route path="groups"    element={<Groups />} />
          <Route path="sync"      element={<SyncStatus />} />
          <Route path="activity"  element={<ActivityLog />} />
          <Route path="admin/config" element={<AdminConfig />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
