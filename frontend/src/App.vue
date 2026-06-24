<!-- frontend/src/App.vue -->
<template>
  <el-container style="height: 100vh">
    <AppSidebar />
    <el-container>
      <el-header style="background: #fff; border-bottom: 1px solid #eee; display: flex; align-items: center; padding: 0 20px;">
        <h2 style="margin: 0; font-size: 18px;">Video-Heat 管理后台</h2>
      </el-header>
      <el-main style="background: #f5f7fa;">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import AppSidebar from './components/AppSidebar.vue'
</script>
