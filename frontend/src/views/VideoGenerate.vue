<template>
  <div style="max-width: 800px;">
    <h3>生成视频</h3>
    <el-form :model="form" label-position="top" style="margin-top: 20px;">
      <el-form-item label="标题（可选）">
        <el-input v-model="form.title" placeholder="视频标题" />
      </el-form-item>
      <el-form-item label="脚本内容" required>
        <el-input
          v-model="form.script"
          type="textarea"
          :rows="8"
          placeholder="输入热点脚本内容，每句话用句号分隔..."
        />
        <div style="color: #999; font-size: 12px; margin-top: 5px;">
          预计时长：约 {{ estimatedDuration }} 秒
        </div>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="generating" :disabled="!form.script.trim()" @click="handleGenerate">
          {{ generating ? '生成中...' : '开始生成' }}
        </el-button>
      </el-form-item>
    </el-form>

    <el-result v-if="result" :status="result.status === 'completed' ? 'success' : 'warning'" :title="resultTitle">
      <template #extra>
        <el-button type="primary" @click="$router.push(`/videos/${result.id}`)">查看详情</el-button>
        <el-button @click="reset">继续生成</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { generateVideo } from '@/api/videos'
import type { VideoResponse } from '@/types'

const form = ref({ title: '', script: '' })
const generating = ref(false)
const result = ref<VideoResponse | null>(null)

const estimatedDuration = computed(() => {
  const chars = form.value.script.replace(/\s/g, '').length
  return Math.round(chars * 0.25 + 0.3)
})

const resultTitle = computed(() => {
  if (!result.value) return ''
  return result.value.status === 'completed' ? '生成成功！' : `生成失败：${result.value.error_message || '未知错误'}`
})

async function handleGenerate() {
  generating.value = true
  result.value = null
  try {
    result.value = await generateVideo({
      script: form.value.script,
      title: form.value.title || undefined,
    })
    if (result.value.status === 'completed') {
      ElMessage.success('视频生成成功')
    } else if (result.value.status === 'failed') {
      ElMessage.error('视频生成失败')
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '请求失败')
  } finally {
    generating.value = false
  }
}

function reset() {
  form.value = { title: '', script: '' }
  result.value = null
}
</script>
