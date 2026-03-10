<template>
  <div class="task-detail">
    <el-card shadow="never" v-loading="loading">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <div>
            <el-button @click="$router.back()" text>
              <el-icon><ArrowLeft /></el-icon>
              返回
            </el-button>
            <span style="font-size: 18px; font-weight: bold; margin-left: 10px;">
              {{ task?.bug_id }}
            </span>
          </div>
          <div>
            <el-button
              v-if="task?.status === 'completed'"
              type="success"
              @click="downloadResult"
            >
              <el-icon><Download /></el-icon>
              下载结果
            </el-button>
          </div>
        </div>
      </template>

      <div v-if="task">
        <!-- 任务信息 -->
        <el-descriptions :column="2" border>
          <el-descriptions-item label="Bug ID">
            {{ task.bug_id }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(task.status)">
              {{ getStatusText(task.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="问题描述" :span="2">
            {{ task.description }}
          </el-descriptions-item>
          <el-descriptions-item label="关键字">
            <el-tag
              v-for="keyword in task.keywords"
              :key="keyword"
              size="small"
              style="margin-right: 5px;"
            >
              {{ keyword }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="模板">
            {{ task.template || '自动选择' }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDate(task.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="更新时间">
            {{ formatDate(task.updated_at) }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 进度条 -->
        <div style="margin-top: 30px;" v-if="task.status !== 'completed'">
          <h3>分析进度</h3>
          <el-progress
            :percentage="task.progress"
            :status="task.status === 'failed' ? 'exception' : ''"
            :stroke-width="20"
          >
            <template #default="{ percentage }">
              <span style="font-size: 14px;">{{ percentage }}%</span>
            </template>
          </el-progress>
          <div style="margin-top: 10px; color: #666;">
            {{ task.current_step || '等待处理...' }}
          </div>
        </div>

        <!-- 错误信息 -->
        <el-alert
          v-if="task.status === 'failed' && task.error"
          type="error"
          :title="task.error"
          style="margin-top: 20px;"
          show-icon
          :closable="false"
        />

        <!-- 分析结果 -->
        <div v-if="task.status === 'completed' && task.result_content" style="margin-top: 30px;">
          <h3>分析结果</h3>
          <MarkdownViewer :content="task.result_content" />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Download } from '@element-plus/icons-vue'
import { api } from '@/api'
import { WebSocketClient } from '@/api/websocket'
import MarkdownViewer from '@/components/MarkdownViewer.vue'
import dayjs from 'dayjs'

const route = useRoute()
const taskId = route.params.taskId

const loading = ref(false)
const task = ref(null)
let ws = null

// 加载任务详情
const loadTask = async () => {
  loading.value = true
  try {
    task.value = await api.getTaskDetail(taskId)
  } catch (error) {
    console.error('加载任务详情失败:', error)
  } finally {
    loading.value = false
  }
}

// 连接 WebSocket
const connectWebSocket = () => {
  if (task.value?.status === 'pending' || task.value?.status === 'processing') {
    ws = new WebSocketClient(taskId)

    ws.on('progress', (data) => {
      if (task.value) {
        task.value.progress = data.progress
        task.value.current_step = data.current_step
        task.value.status = 'processing'
      }
    })

    ws.on('completed', (data) => {
      if (task.value) {
        task.value.status = 'completed'
        task.value.progress = 100
        task.value.current_step = '分析完成'
        task.value.result_content = data.result_content
      }
      ElMessage.success('分析完成！')
      ws.close()
    })

    ws.on('error', (data) => {
      if (task.value) {
        task.value.status = 'failed'
        task.value.error = data.error
      }
      ElMessage.error('分析失败: ' + data.error)
      ws.close()
    })

    ws.connect()
  }
}

// 格式化日期
const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss')
}

// 获取状态类型
const getStatusType = (status) => {
  const map = {
    pending: 'info',
    processing: 'primary',
    completed: 'success',
    failed: 'danger'
  }
  return map[status] || 'info'
}

// 获取状态文本
const getStatusText = (status) => {
  const map = {
    pending: '待处理',
    processing: '处理中',
    completed: '已完成',
    failed: '失败'
  }
  return map[status] || status
}

// 下载结果
const downloadResult = async () => {
  try {
    const blob = await api.downloadTask(taskId)
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${task.value.bug_id}_analysis.md`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
  } catch (error) {
    console.error('下载失败:', error)
  }
}

onMounted(async () => {
  await loadTask()
  connectWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
})
</script>

<style scoped>
.task-detail {
  max-width: 1200px;
  margin: 0 auto;
}
</style>
