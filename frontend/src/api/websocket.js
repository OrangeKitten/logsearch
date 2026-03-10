export class WebSocketClient {
  constructor(taskId) {
    this.taskId = taskId
    this.ws = null
    this.listeners = {
      progress: [],
      completed: [],
      error: [],
      connected: []
    }
  }

  connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const wsUrl = `${protocol}//${host}/ws/tasks/${this.taskId}`

    this.ws = new WebSocket(wsUrl)

    this.ws.onopen = () => {
      console.log('WebSocket 已连接')
    }

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        console.log('收到消息:', data)

        // 触发对应类型的监听器
        const type = data.type
        if (this.listeners[type]) {
          this.listeners[type].forEach(callback => callback(data))
        }
      } catch (error) {
        console.error('解析 WebSocket 消息失败:', error)
      }
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket 错误:', error)
      this.emit('error', { error: 'WebSocket 连接错误' })
    }

    this.ws.onclose = () => {
      console.log('WebSocket 已关闭')
    }
  }

  on(eventType, callback) {
    if (this.listeners[eventType]) {
      this.listeners[eventType].push(callback)
    }
  }

  emit(eventType, data) {
    if (this.listeners[eventType]) {
      this.listeners[eventType].forEach(callback => callback(data))
    }
  }

  close() {
    if (this.ws) {
      this.ws.close()
    }
  }
}
