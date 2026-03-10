<template>
  <div class="file-upload">
    <el-upload
      ref="uploadRef"
      v-model:file-list="fileList"
      :auto-upload="false"
      :on-change="handleChange"
      :on-remove="handleRemove"
      :before-remove="beforeRemove"
      multiple
      drag
      :accept="acceptTypes"
    >
      <el-icon class="el-icon--upload"><upload-filled /></el-icon>
      <div class="el-upload__text">
        拖拽文件到此处或 <em>点击上传</em>
      </div>
      <template #tip>
        <div class="el-upload__tip">
          支持 .txt, .log, .gz 格式，单个文件最大 500MB，可同时上传多个文件
        </div>
      </template>
    </el-upload>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue'])

const uploadRef = ref(null)
const fileList = ref([])
const acceptTypes = '.txt,.log,.gz,.md'
const maxSize = 500 * 1024 * 1024 // 500MB

// 文件改变
const handleChange = (file, files) => {
  // 检查文件大小
  if (file.size > maxSize) {
    ElMessage.error(`文件 ${file.name} 超过 500MB 限制`)
    files.splice(files.indexOf(file), 1)
    return
  }

  // 检查文件类型
  const ext = '.' + file.name.split('.').pop().toLowerCase()
  if (!acceptTypes.includes(ext)) {
    ElMessage.error(`不支持的文件类型: ${ext}`)
    files.splice(files.indexOf(file), 1)
    return
  }

  fileList.value = files
  emit('update:modelValue', files)
}

// 移除文件
const handleRemove = (file, files) => {
  fileList.value = files
  emit('update:modelValue', files)
}

// 移除前确认
const beforeRemove = (file) => {
  return ElMessageBox.confirm(`确定移除 ${file.name}？`).then(
    () => true,
    () => false
  )
}

// 监听外部值变化
watch(() => props.modelValue, (newValue) => {
  if (newValue !== fileList.value) {
    fileList.value = newValue
  }
})
</script>

<style scoped>
.file-upload {
  width: 100%;
}

:deep(.el-upload-dragger) {
  padding: 40px;
}

:deep(.el-upload__tip) {
  color: #999;
  font-size: 12px;
  margin-top: 10px;
}
</style>
