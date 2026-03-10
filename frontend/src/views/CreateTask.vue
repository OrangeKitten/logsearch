<template>
  <div class="create-task">
    <el-card shadow="never">
      <template #header>
        <span style="font-size: 18px; font-weight: bold;">创建分析任务</span>
      </template>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="140px"
        style="max-width: 800px;"
      >
        <!-- Bug ID -->
        <el-form-item label="Bug ID" prop="bug_id">
          <el-input
            v-model="form.bug_id"
            placeholder="例如: BUG-2026-001"
            clearable
          />
        </el-form-item>

        <!-- 问题描述 -->
        <el-form-item label="问题描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="请详细描述遇到的问题..."
            clearable
          />
        </el-form-item>

        <!-- 关键字 -->
        <el-form-item label="关键字" prop="keywords">
          <el-tag
            v-for="keyword in keywords"
            :key="keyword"
            closable
            @close="removeKeyword(keyword)"
            style="margin-right: 10px;"
          >
            {{ keyword }}
          </el-tag>
          <el-input
            v-if="keywordInputVisible"
            ref="keywordInputRef"
            v-model="keywordInput"
            size="small"
            style="width: 120px;"
            @keyup.enter="addKeyword"
            @blur="addKeyword"
          />
          <el-button
            v-else
            size="small"
            @click="showKeywordInput"
          >
            + 添加关键字
          </el-button>
          <div style="color: #999; font-size: 12px; margin-top: 5px;">
            例如: AudioTrack, MediaPlayer, ERROR
          </div>
        </el-form-item>

        <!-- Bug 发生时间 -->
        <el-form-item label="Bug 发生时间">
          <el-date-picker
            v-model="form.timestamp"
            type="datetime"
            placeholder="选择日期时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DDTHH:mm:ss"
            style="width: 100%;"
          />
        </el-form-item>

        <!-- 时间范围 -->
        <el-form-item label="日志时间范围">
          <el-date-picker
            v-model="timeRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DDTHH:mm:ss"
            style="width: 100%;"
          />
        </el-form-item>

        <!-- 模板选择 -->
        <el-form-item label="分析模板">
          <el-select
            v-model="form.template"
            placeholder="留空自动选择"
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="template in templates"
              :key="template.name"
              :label="template.title"
              :value="template.name"
            >
              <div>
                <div>{{ template.title }}</div>
                <div style="font-size: 12px; color: #999;">
                  {{ template.description }}
                </div>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <!-- RAG 检索 -->
        <el-form-item label="RAG 知识检索">
          <el-switch v-model="form.use_rag" />
          <div style="color: #999; font-size: 12px; margin-top: 5px;">
            启用后将从历史案例中检索相关知识
          </div>
        </el-form-item>

        <!-- 日志文件上传 -->
        <el-form-item label="日志文件" prop="log_files" required>
          <FileUpload v-model="form.log_files" />
        </el-form-item>

        <!-- 提交按钮 -->
        <el-form-item>
          <el-button
            type="primary"
            :loading="submitting"
            @click="submitTask"
            size="large"
          >
            {{ submitting ? '提交中...' : '开始分析' }}
          </el-button>
          <el-button @click="resetForm" size="large">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import FileUpload from '@/components/FileUpload.vue'

const router = useRouter()
const formRef = ref(null)
const keywordInputRef = ref(null)

const form = reactive({
  bug_id: '',
  description: '',
  timestamp: null,
  template: null,
  use_rag: false,
  log_files: []
})

const keywords = ref([])
const keywordInput = ref('')
const keywordInputVisible = ref(false)
const timeRange = ref(null)
const templates = ref([])
const submitting = ref(false)

const rules = {
  bug_id: [
    { required: true, message: '请输入 Bug ID', trigger: 'blur' }
  ],
  description: [
    { required: true, message: '请输入问题描述', trigger: 'blur' }
  ],
  log_files: [
    {
      validator: (rule, value, callback) => {
        if (!form.log_files || form.log_files.length === 0) {
          callback(new Error('请至少上传一个日志文件'))
        } else {
          callback()
        }
      },
      trigger: 'change'
    }
  ]
}

// 显示关键字输入框
const showKeywordInput = () => {
  keywordInputVisible.value = true
  nextTick(() => {
    keywordInputRef.value?.focus()
  })
}

// 添加关键字
const addKeyword = () => {
  const value = keywordInput.value.trim()
  if (value && !keywords.value.includes(value)) {
    keywords.value.push(value)
  }
  keywordInput.value = ''
  keywordInputVisible.value = false
}

// 移除关键字
const removeKeyword = (keyword) => {
  const index = keywords.value.indexOf(keyword)
  if (index > -1) {
    keywords.value.splice(index, 1)
  }
}

// 加载模板列表
const loadTemplates = async () => {
  try {
    templates.value = await api.getTemplates()
  } catch (error) {
    console.error('加载模板失败:', error)
  }
}

// 提交任务
const submitTask = async () => {
  // 验证表单
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }

  submitting.value = true

  try {
    // 构建 FormData
    const formData = new FormData()
    formData.append('bug_id', form.bug_id)
    formData.append('description', form.description)
    formData.append('keywords', keywords.value.join(','))

    if (form.timestamp) {
      formData.append('timestamp', form.timestamp)
    }

    if (timeRange.value && timeRange.value.length === 2) {
      formData.append('time_range_start', timeRange.value[0])
      formData.append('time_range_end', timeRange.value[1])
    }

    if (form.template) {
      formData.append('template', form.template)
    }

    formData.append('use_rag', form.use_rag)

    // 添加文件
    form.log_files.forEach(file => {
      formData.append('log_files', file.raw)
    })

    // 提交
    const response = await api.createTask(formData)

    ElMessage.success('任务创建成功！')

    // 跳转到任务详情页
    router.push(`/tasks/${response.task_id}`)

  } catch (error) {
    console.error('提交失败:', error)
  } finally {
    submitting.value = false
  }
}

// 重置表单
const resetForm = () => {
  formRef.value.resetFields()
  keywords.value = []
  timeRange.value = null
  form.log_files = []
}

onMounted(() => {
  loadTemplates()
})
</script>

<style scoped>
.create-task {
  max-width: 900px;
  margin: 0 auto;
}
</style>
