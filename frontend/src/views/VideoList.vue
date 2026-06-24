<template>
  <div>
    <div style="display: flex; justify-content: space-between; margin-bottom: 20px;">
      <h3 style="margin: 0;">视频列表</h3>
      <el-button type="primary" @click="$router.push('/videos/generate')">
        <el-icon><Plus /></el-icon> 生成视频
      </el-button>
    </div>

    <el-table :data="videos" v-loading="loading" stripe style="width: 100%">
      <el-table-column prop="id" label="ID" width="100" />
      <el-table-column prop="title" label="标题" min-width="200" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <StatusBadge :status="row.status" />
        </template>
      </el-table-column>
      <el-table-column label="时长" width="80">
        <template #default="{ row }">{{ formatDuration(row.duration) }}</template>
      </el-table-column>
      <el-table-column label="创建时间" width="180">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="250" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/videos/${row.id}`)">详情</el-button>
          <el-button size="small" @click="handleRegenerate(row)">重新生成</el-button>
          <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 20px; text-align: right;">
      <el-pagination
        v-model:current-page="page"
        :page-size="20"
        :total="total"
        layout="prev, pager, next"
        @current-change="loadVideos"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { listVideos, deleteVideo, generateVideo } from '@/api/videos'
import type { VideoResponse } from '@/types'
import StatusBadge from '@/components/StatusBadge.vue'
import { formatDuration, formatDateTime } from '@/utils/format'

const videos = ref<VideoResponse[]>([])
const loading = ref(false)
const page = ref(1)
const total = ref(0)

async function loadVideos() {
  loading.value = true
  try {
    const res = await listVideos((page.value - 1) * 20, 20)
    videos.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

async function handleDelete(row: VideoResponse) {
  try {
    await ElMessageBox.confirm(`确定删除视频「${row.title}」？`, '确认')
    await deleteVideo(row.id)
    ElMessage.success('已删除')
    await loadVideos()
  } catch { /* cancelled */ }
}

async function handleRegenerate(row: VideoResponse) {
  await generateVideo({ script: row.script, title: row.title })
  ElMessage.success('已重新生成')
  await loadVideos()
}

onMounted(loadVideos)
</script>
