<template>
  <div>
    <div style="display: flex; justify-content: space-between; margin-bottom: 20px;">
      <h3 style="margin: 0;">热点看板</h3>
      <el-button @click="loadHotspots" :loading="loading">刷新</el-button>
    </div>

    <el-table :data="hotspots" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="title" label="热点标题" min-width="300" />
      <el-table-column label="优先级分" width="120">
        <template #default="{ row }">
          <el-tag :type="row.priority_score > 80 ? 'danger' : row.priority_score > 60 ? 'warning' : 'info'">
            {{ row.priority_score }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="时间" width="180">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button size="small" type="primary" :loading="generatingId === row.id" @click="handleGenerate(row)">
            生成视频
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { listHotspots, generateFromHotspot } from '@/api/hotspots'
import { formatDateTime } from '@/utils/format'
import type { HotspotResponse } from '@/types'

const hotspots = ref<HotspotResponse[]>([])
const loading = ref(false)
const generatingId = ref<string | null>(null)

async function loadHotspots() {
  loading.value = true
  try {
    const res = await listHotspots()
    hotspots.value = res.items
  } finally {
    loading.value = false
  }
}

async function handleGenerate(hotspot: HotspotResponse) {
  generatingId.value = hotspot.id
  try {
    await generateFromHotspot(hotspot.id)
    ElMessage.success('视频生成任务已创建')
  } catch {
    ElMessage.error('生成失败')
  } finally {
    generatingId.value = null
  }
}

onMounted(loadHotspots)
</script>
