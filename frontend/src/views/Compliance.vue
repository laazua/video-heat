<template>
  <div>
    <h3>合规检查</h3>
    <el-card style="max-width: 600px; margin-top: 20px;">
      <el-form label-position="top">
        <el-form-item label="选择视频">
          <el-select v-model="selectedVideoId" placeholder="选择要检查的视频" filterable style="width: 100%;">
            <el-option
              v-for="v in videos"
              :key="v.id"
              :label="`${v.title} (${v.id})`"
              :value="v.id"
            />
          </el-select>
        </el-form-item>
        <el-button type="primary" :disabled="!selectedVideoId" @click="runCheck" :loading="checking">
          执行检查
        </el-button>
      </el-form>

      <el-divider />

      <div v-if="result">
        <h4>检查结果</h4>
        <el-tag :type="result.passed ? 'success' : 'danger'" size="large">
          {{ result.passed ? '✅ 通过' : '❌ 未通过' }}
        </el-tag>
        <el-table :data="checkItems" style="margin-top: 20px;">
          <el-table-column prop="name" label="检查项" />
          <el-table-column label="结果" width="100">
            <template #default="{ row }">
              <el-tag :type="row.passed ? 'success' : 'danger'" size="small">
                {{ row.passed ? '通过' : '未通过' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <ul v-if="result.issues.length" style="margin-top: 10px; color: #f56c6c;">
          <li v-for="issue in result.issues" :key="issue">{{ issue }}</li>
        </ul>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { listVideos } from '@/api/videos'
import { checkCompliance } from '@/api/compliance'
import type { VideoResponse, ComplianceCheckResult } from '@/types'

interface CheckItem {
  name: string
  passed: boolean
}

const videos = ref<VideoResponse[]>([])
const selectedVideoId = ref('')
const checking = ref(false)
const result = ref<ComplianceCheckResult | null>(null)

const checkItems = computed<CheckItem[]>(() => {
  if (!result.value) return []
  return Object.entries(result.value.checks).map(([name, passed]) => ({
    name,
    passed,
  }))
})

async function loadVideos() {
  try {
    const res = await listVideos(0, 100)
    videos.value = res.items.filter(v => v.status === 'completed')
  } catch { /* ignore */ }
}

async function runCheck() {
  if (!selectedVideoId.value) return
  checking.value = true
  try {
    result.value = await checkCompliance(selectedVideoId.value)
  } catch {
    ElMessage.error('合规检查请求失败')
  } finally {
    checking.value = false
  }
}

onMounted(loadVideos)
</script>
