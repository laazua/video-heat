<template>
  <el-aside :width="isCollapse ? '64px' : '220px'" style="background: #304156;">
    <div style="height: 60px; display: flex; align-items: center; justify-content: center; color: #fff; font-size: 16px; border-bottom: 1px solid rgba(255,255,255,0.1);">
      <span v-if="!isCollapse">Video-Heat</span>
      <span v-else>VH</span>
    </div>
    <el-menu
      :default-active="route.path"
      :collapse="isCollapse"
      background-color="#304156"
      text-color="#bfcbd9"
      active-text-color="#409EFF"
      router
    >
      <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
        <el-icon><component :is="item.icon" /></el-icon>
        <template #title>{{ item.title }}</template>
      </el-menu-item>
    </el-menu>
    <div style="position: absolute; bottom: 20px; width: 100%; text-align: center;">
      <el-button text style="color: #bfcbd9;" @click="toggleCollapse">
        <el-icon>{{ isCollapse ? 'Expand' : 'Fold' }}</el-icon>
      </el-button>
    </div>
  </el-aside>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import router from '@/router'

const route = useRoute()
const isCollapse = ref(false)
const toggleCollapse = () => (isCollapse.value = !isCollapse.value)

const menuItems = computed(() =>
  router.getRoutes()
    .filter(r => r.meta?.title && !r.meta?.hidden)
    .map(r => ({ path: r.path, title: r.meta.title as string, icon: r.meta.icon as string }))
)
</script>
