<template>
  <div>
    <h3>流水线管理</h3>

    <!-- 运行状态 -->
    <el-card style="margin-bottom: 20px;">
      <template #header>
        <span>流水线状态</span>
        <el-button size="small" style="float: right;" @click="loadStatus">刷新</el-button>
      </template>
      <el-descriptions :column="3" v-if="status">
        <el-descriptions-item label="队列待处理">{{ status.queue_pending }} 条</el-descriptions-item>
        <el-descriptions-item label="今日已生成">{{ status.today_generated }} 条</el-descriptions-item>
        <el-descriptions-item label="每日上限">{{ status.daily_limit }} 条</el-descriptions-item>
      </el-descriptions>
      <div v-else style="color: #999;">正在加载状态...</div>
    </el-card>

    <!-- 触发流水线 -->
    <el-card style="margin-bottom: 20px;">
      <template #header>
        <span>触发流水线</span>
      </template>
      <p style="color: #666; margin-bottom: 16px;">
        手动执行热点获取 → 筛选打分 → 自动生成视频全流程。
        流水线每 2 小时也会自动执行。
      </p>
      <el-button type="primary" :loading="running" :disabled="running" @click="handleRunPipeline">
        <el-icon style="margin-right: 5px;"><VideoCamera /></el-icon>
        {{ running ? '流水线执行中...' : '▶ 执行流水线' }}
      </el-button>
    </el-card>

    <!-- 运行结果 -->
    <el-card v-if="result">
      <template #header>
        <span>执行结果</span>
      </template>
      <el-result
        :status="result.generated > 0 ? 'success' : 'warning'"
        :title="`生成了 ${result.generated} 个视频`"
      >
        <template #extra>
          <el-table :data="resultItems" stripe>
            <el-table-column prop="label" label="指标" />
            <el-table-column prop="value" label="数量" width="120" />
          </el-table>
        </template>
      </el-result>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { runPipeline, getPipelineStatus } from '@/api/hotspots'
import type { PipelineRunResult, PipelineStatusResult } from '@/api/hotspots'

const running = ref(false)
const status = ref<PipelineStatusResult | null>(null)
const result = ref<PipelineRunResult | null>(null)

const resultItems = computed(() => {
  if (!result.value) return []
  return [
    { label: '热点总数', value: result.value.total },
    { label: '通过筛选', value: result.value.passed_filter },
    { label: '高优先级', value: result.value.high_priority },
    { label: '普通优先级', value: result.value.normal_priority },
    { label: '已生成视频', value: result.value.generated },
  ]
})

async function loadStatus() {
  try {
    status.value = await getPipelineStatus()
  } catch {
    // 忽略加载失败
  }
}

async function handleRunPipeline() {
  running.value = true
  result.value = null
  try {
    result.value = await runPipeline()
    ElMessage.success(`流水线执行完成，生成了 ${result.value.generated} 个视频`)
    await loadStatus()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '流水线执行失败')
  } finally {
    running.value = false
  }
}

onMounted(loadStatus)
</script>
