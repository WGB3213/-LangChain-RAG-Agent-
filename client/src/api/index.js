import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router/index.js'

// 创建 axios 实例，配置基础路径
const api = axios.create({
  baseURL: '/api',
  timeout: 60000, // 60s 超时（长文本生成可能需要较长时间）
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器 —— 自动添加 JWT Token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = 'Bearer ' + token
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截器 —— 统一处理错误
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const msg = error.response?.data?.message || '请求失败'
    const code = error.response?.status

    if (code === 401) {
      // Token 过期，清除登录信息并跳转到登录页
      localStorage.removeItem('token')
      localStorage.removeItem('userInfo')
      localStorage.removeItem('userRole')
      ElMessage.error('登录已过期，请重新登录')
      router.push('/login')
    } else if (code === 403) {
      ElMessage.error('权限不足')
    } else {
      ElMessage.error(msg)
    }
    return Promise.reject(error)
  }
)

export default api
