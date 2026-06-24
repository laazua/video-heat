<template>
  <div v-loading="loading">
    <el-button text @click="$router.back()" style="margin-bottom: 20px;">
      <el-icon><ArrowLeft /></el-icon> 返回
    </el-button>

    <el-descriptions v-if="video" title="视频详情" :column="2" border>
      <el-descriptions-item label="ID">{{ video.id }}</el-descriptions-item>
      <el-descriptions-item label="状态">
        <StatusBadge :status="video.status" />
      </el-descriptions-item>
      <el-descriptions-item label="标题" :span="2">{{ video.title }}</el-descriptions-item>
      <el-descriptions-item label="脚本" :span="2">
        <pre style="white-space: pre-wrap; margin: 0;">{{ video.script }}</pre>
      </el-descriptions-item>
      <el-descriptions-item label="时长">{{ formatDuration(video.duration) }}</el-descriptions-item>
      <el-descriptions-item label="创建时间">{{ formatDateTime(video.created_at) }}</el-descriptions-item>
      <el-descriptions-item label="错误信息" v-if="video.error_message" :span="2">
        <span style="color: #f56c6c;">{{ video.error_message }}</span>
      </el-descriptions-item>
    </el-descriptions>

    <!-- 视频播放 -->
    <el-card v-if="video?.video_path" style="margin-top: 20px;">
      <video :src="video.video_path" controls style="width: 100%; max-height: 500px;" />
    </el-card>

    <!-- 合规检查 -->
    <el-card style="margin-top: 20px;">
      <template #header>
        <span>合规检查</span>
        <el-button size="small" style="float: right;" @click="runComplianceCheck">执行检查</el-button>
      </template>
      <div v-if="complianceResult">
        <el-tag :type="complianceResult.passed ? 'success' : 'danger'">
          {{ complianceResult.passed ? '通过' : '未通过' }}
        </el-tag>
        <ul v-if="complianceResult.issues.length" style="margin-top: 10px;">
          <li v-for="issue in complianceResult.issues" :key="issue">{{ issue }}</li>
        </ul>
      </div>
      <div v-else style="color: #999;">点击「执行检查」按钮运行合规检查</div>
    </el-card>

    <div style="margin-top: 20px;">
      <el-button @click="$router.push('/videos')">返回列表</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { getVideo } from '@/api/videos'
import { checkCompliance } from '@/api/compliance'
import type { VideoResponse, ComplianceCheckResult } from '@/types'
import { ElMessage } from 'element-plus'
import StatusBadge from '@/components/StatusBadge.vue'
import { formatDuration, formatDateTime } from '@/utils/format'

const route = useRoute()
const video = ref<VideoResponse | null>(null)
const loading = ref(true)
const complianceResult = ref<ComplianceCheckResult | null>(null)

async function loadVideo() {
  loading.value = true
  try {
    video.value = await getVideo(route.params.id as string)
  } finally {
    loading.value = false
  }
}

async function runComplianceCheck() {
  try {
    complianceResult.value = await checkCompliance(route.params.id as string)
  } catch {
    ElMessage.error('合规检查失败')
  }
}

onMounted(loadVideo)
</script>
