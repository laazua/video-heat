<template>
  <el-tag :type="tagType" size="small">{{ label }}</el-tag>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ status: string }>()

const tagType = computed(() => {
  const map: Record<string, string> = { completed: 'success', generating: 'warning', failed: 'danger', pending: 'info' }
  return map[props.status] || 'info'
})

const label = computed(() => {
  const map: Record<string, string> = { completed: '已完成', generating: '生成中', failed: '失败', pending: '等待中' }
  return map[props.status] || props.status
})
</script>
