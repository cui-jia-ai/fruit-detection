import axios from 'axios'

// 所有请求统一走 /api，由 Vite 代理转发到 FastAPI（8008）
const api = axios.create({ baseURL: '/api', timeout: 90000 })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('fr_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      localStorage.removeItem('fr_token')
      localStorage.removeItem('fr_user')
      if (!location.hash.includes('/login')) {
        location.hash = '#/login'
      }
    }
    return Promise.reject(error)
  }
)

// 把后端返回的错误信息整理成一句话，供页面直接展示
export function errorText(error) {
  const detail = error?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) return detail[0].msg || '请求参数有误'
  if (error?.message?.includes('timeout')) return '请求超时，请稍后重试'
  if (error?.message === 'Network Error') return '无法连接后端服务，请确认 8008 端口已启动'
  return error?.message || '请求失败'
}

export const authApi = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
  updateMe: (data) => api.put('/auth/me', data)
}

export const modelApi = {
  list: () => api.get('/models'),
  comparison: () => api.get('/models/comparison'),
  fruits: () => api.get('/models/fruits'),
  fruitDetail: (name) => api.get(`/models/fruits/${encodeURIComponent(name)}`)
}

export const predictApi = {
  // file: File 对象；modelKey / source 一并提交
  predict: (file, modelKey, source = 'upload') => {
    const form = new FormData()
    form.append('file', file)
    form.append('model_key', modelKey)
    form.append('source', source)
    return api.post('/predict', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  }
}

export const recordApi = {
  list: (params) => api.get('/records', { params }),
  detail: (id) => api.get(`/records/${id}`),
  remove: (id) => api.delete(`/records/${id}`)
}

export const statsApi = {
  overview: () => api.get('/stats/overview')
}

export const adminApi = {
  overview: () => api.get('/admin/overview'),
  users: (params) => api.get('/admin/users', { params }),
  setUserStatus: (id, isActive) => api.put(`/admin/users/${id}/status`, { is_active: isActive }),
  removeUser: (id) => api.delete(`/admin/users/${id}`),
  records: (params) => api.get('/admin/records', { params }),
  removeRecord: (id) => api.delete(`/admin/records/${id}`)
}

export default api
