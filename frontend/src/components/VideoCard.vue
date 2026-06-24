<template>
  <el-card shadow="hover" style="margin-bottom: 16px;">
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <span>{{ title }}</span>
        <StatusBadge :status="status" />
      </div>
    </template>
    <p style="color: #666; font-size: 14px;">{{ description }}</p>
    <div style="font-size: 12px; color: #999;">
      {{ createdAt }}
    </div>
  </el-card>
</template>

<script setup lang="ts">
import StatusBadge from './StatusBadge.vue'

defineProps<{
  title: string
  status: string
  description?: string
  createdAt?: string
}>()
</script>
