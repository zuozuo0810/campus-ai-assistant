import axios from 'axios'
import { getToken, logout } from './.auth'
import router from '@/router'
import { ElMessage } from 'element-plus'

const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 5000
})

;(service.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`
  }
  return config
}),
  (err) => Promise.reject(err))

service.interceptors.response.use(
  (res) => {
    const data = res.data
    if (data.code !== 200) {
      ElMessage.error(data.message || '请求失败')
      if (data.code === 401) {
        logout()
        router.push('/login')
      }
      return Promise.reject(data) // ← 非 200 一律 reject（修复问题 2）
    }
    return data
  },
  // ---------- HTTP 状态码处理 ----------
  (err) => {
    if (err.response) {
      const httpStatusCode = err.response.status
      switch (httpStatusCode) {
        case 400:
          ElMessage.error('请求参数错误')
          break
        case 401:
          ElMessage.error('登录已过期，请重新登录')
          logout()
          router.push('/login')
          break
        case 403:
          ElMessage.error('没有权限访问该资源')
          break
        case 404:
          ElMessage.error('请求的资源不存在')
          break
        case 500:
          ElMessage.error('服务器内部错误')
          break
        case 502:
        case 503:
          ElMessage.error('服务器暂时不可用，请稍后再试')
          break
        default:
          ElMessage.error(`请求失败（${httpStatusCode}）`)
      }
    } else if (err.request) {
      // 请求已发出但没收到响应（网络断开、超时等）
      ElMessage.error('网络异常，请检查网络连接')
    } else {
      // 请求配置阶段就出错
      ElMessage.error('请求配置错误')
    }
    return Promise.reject(err)
  }
)
export default service
