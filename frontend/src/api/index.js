import axios from 'axios'
import { ElMessage } from 'element-plus'

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 300000, // 5分钟超时（AI 分析可能比较慢）
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败'
    ElMessage.error(message)
    return Promise.reject(error)
  }
)

// API 方法
export const api = {
  // 创建分析任务
  createTask(formData) {
    return apiClient.post('/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 获取任务列表
  getTaskList(page = 1, pageSize = 20, status = null) {
    return apiClient.get('/tasks', {
      params: {
        page,
        page_size: pageSize,
        status_filter: status
      }
    })
  },

  // 获取任务详情
  getTaskDetail(taskId) {
    return apiClient.get(`/tasks/${taskId}`)
  },

  // 下载任务结果
  downloadTask(taskId) {
    return apiClient.get(`/tasks/${taskId}/download`, {
      responseType: 'blob'
    })
  },

  // 删除任务
  deleteTask(taskId) {
    return apiClient.delete(`/tasks/${taskId}`)
  },

  // 获取模板列表
  getTemplates() {
    return apiClient.get('/templates')
  }
}

export default apiClient
