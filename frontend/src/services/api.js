import axios from 'axios'

const api = axios.create({ baseURL: '' })

// Attach JWT token to every request
api.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto logout on 401 only
api.interceptors.response.use(
  res => res,
  err => {
    const requestUrl = err.config?.url || ''
    const isLoginRequest = requestUrl.includes('/auth/login')
    if (err.response?.status === 401 && !isLoginRequest) {
      localStorage.removeItem('token')
      localStorage.removeItem('username')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export const authAPI = {
  login: (username, password) =>
    api.post('/auth/login', { username, password })
}

export const usersAPI = {
  getAll: (params) => api.get('/api/users', { params }),
  getOne: (username) => api.get(`/api/users/${username}`)
}

export const groupsAPI = {
  getAll: () => api.get('/api/groups')
}

export const dashboardAPI = {
  getStats: () => api.get('/api/dashboard/stats')
}

export const syncAPI = {
  getStatus: () => api.get('/api/sync/status'),
  trigger: (type = 'full') => api.post('/api/sync/trigger', { type })
}

export const adminAPI = {
  getConfig: () => api.get('/api/admin/config')
}

export default api
