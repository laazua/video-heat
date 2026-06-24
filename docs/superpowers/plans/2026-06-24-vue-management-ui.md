# Vue 管理后台 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 Vue 3 + TypeScript + Element Plus 管理后台，对接 FastAPI 接口层，提供视频管理/生成/热点/合规检查页面。

**Architecture:** SPA 单页应用，左侧侧边栏导航 + 右侧内容区（router-view），Axios 统一管理 API 调用和 Token 注入。

**Tech Stack:** Vite 6, Vue 3 (Composition API), TypeScript, Element Plus, Vue Router 4, Axios, pnpm

## Global Constraints

- 所有页面在 `frontend/src/views/` 下
- API 调用封装在 `frontend/src/api/` 下，views 不直接调 axios
- TS 类型定义在 `frontend/src/types/index.ts`
- 路由定义在 `frontend/src/router/index.ts`
- Element Plus 全局注册
- API base URL 默认 `http://localhost:8000`，通过 `VITE_API_BASE` 环境变量覆盖
- Token 默认 `video-heat-default-token`，从 localStorage 读取

---
### Task 1: 项目脚手架搭建

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tsconfig.node.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/env.d.ts`
- Create: `frontend/src/main.ts`
- Create: `frontend/src/App.vue`

**Interfaces:**
- Produces: 可运行的基础 Vite 开发服务器

- [ ] **Step 1: 创建 package.json**

```json
{
  "name": "video-heat-frontend",
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.5.0",
    "vue-router": "^4.5.0",
    "element-plus": "^2.9.0",
    "@element-plus/icons-vue": "^2.3.0",
    "axios": "^1.7.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.2.0",
    "typescript": "~5.7.0",
    "vite": "^6.2.0",
    "vue-tsc": "^2.2.0"
  }
}
```

- [ ] **Step 2: 创建 Vite 配置**

```typescript
// frontend/vite.config.ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 3: 创建 TypeScript 配置**

```json
// frontend/tsconfig.json
{
  "compilerOptions": {
    "target": "ES2020",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "jsx": "preserve",
    "paths": { "@/*": ["./src/*"] },
    "skipLibCheck": true
  },
  "include": ["src/**/*.ts", "src/**/*.vue", "env.d.ts"]
}
```

- [ ] **Step 4: 创建 index.html**

```html
<!-- frontend/index.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Video-Heat 管理后台</title>
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.ts"></script>
</body>
</html>
```

- [ ] **Step 5: 创建 main.ts（Vue 入口 + Element Plus 注册）**

```typescript
// frontend/src/main.ts
import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(ElementPlus)
app.use(router)
// 注册所有图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}
app.mount('#app')
```

- [ ] **Step 6: 创建 App.vue（根布局）**

```vue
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
```

- [ ] **Step 7: 初始化并验证开发服务器**

```bash
cd /opt/codes/video-heat/frontend
pnpm install
# 暂时注释掉 router 导入（Task 3 会创建），先确认页面能渲染
# 直接修改 main.ts，暂时注释 router 相关
# 验证：pnpm dev 启动后访问 http://localhost:5173
```

- [ ] **Step 8: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/
git commit -m "feat: scaffold Vue 3 + Vite + Element Plus frontend"
```

---
### Task 2: TypeScript 类型定义 + API 客户端

**Files:**
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/videos.ts`
- Create: `frontend/src/api/hotspots.ts`
- Create: `frontend/src/api/compliance.ts`
- Create: `frontend/src/utils/format.ts`

**Interfaces:**
- Produces: API 调用函数，供 views 使用

- [ ] **Step 1: 创建类型定义**

```typescript
// frontend/src/types/index.ts
export type VideoStatus = 'pending' | 'generating' | 'completed' | 'failed'

export interface VideoResponse {
  id: string
  title: string
  script: string
  status: VideoStatus
  video_path: string | null
  duration: number | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface VideoCreateRequest {
  script: string
  title?: string
}

export interface PaginatedResponse<T> {
  total: number
  items: T[]
}

export interface HotspotResponse {
  id: string
  title: string
  priority_score: number
  created_at: string
}

export interface ComplianceCheckResult {
  video_id: string
  passed: boolean
  issues: string[]
  checks: Record<string, boolean>
}
```

- [ ] **Step 2: 创建 Axios 客户端**

```typescript
// frontend/src/api/client.ts
import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
})

client.interceptors.request.use((config) => {
  const token = localStorage.getItem('api_token') || 'video-heat-default-token'
  config.headers['X-API-Token'] = token
  return config
})

export default client
```

- [ ] **Step 3: 创建 API 封装**

```typescript
// frontend/src/api/videos.ts
import client from './client'
import type { VideoResponse, VideoCreateRequest, PaginatedResponse } from '@/types'

export async function listVideos(skip = 0, limit = 20) {
  const res = await client.get<PaginatedResponse<VideoResponse>>('/videos', { params: { skip, limit } })
  return res.data
}

export async function getVideo(id: string) {
  const res = await client.get<VideoResponse>(`/videos/${id}`)
  return res.data
}

export async function generateVideo(data: VideoCreateRequest) {
  const res = await client.post<VideoResponse>('/videos/generate', data)
  return res.data
}

export async function deleteVideo(id: string) {
  const res = await client.delete(`/videos/${id}`)
  return res.data
}
```

```typescript
// frontend/src/api/hotspots.ts
import client from './client'
import type { HotspotResponse, PaginatedResponse, VideoResponse } from '@/types'

export async function listHotspots(skip = 0, limit = 20) {
  const res = await client.get<PaginatedResponse<HotspotResponse>>('/hotspots', { params: { skip, limit } })
  return res.data
}

export async function generateFromHotspot(hotspotId: string) {
  const res = await client.post<VideoResponse>(`/hotspots/${hotspotId}/generate`)
  return res.data
}
```

```typescript
// frontend/src/api/compliance.ts
import client from './client'
import type { ComplianceCheckResult } from '@/types'

export async function checkCompliance(videoId: string) {
  const res = await client.post<ComplianceCheckResult>('/compliance/check', { video_id: videoId })
  return res.data
}
```

- [ ] **Step 4: 创建格式化工具**

```typescript
// frontend/src/utils/format.ts
export function formatDuration(seconds: number | null): string {
  if (seconds === null) return '-'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export function formatDateTime(iso: string | null): string {
  if (!iso) return '-'
  const d = new Date(iso)
  return d.toLocaleString('zh-CN')
}

export const statusLabels: Record<string, string> = {
  pending: '等待中',
  generating: '生成中',
  completed: '已完成',
  failed: '失败',
}
```

- [ ] **Step 5: 验证编译通过**

```bash
cd /opt/codes/video-heat/frontend
npx vue-tsc --noEmit  # 类型检查
```

- [ ] **Step 6: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/types/ frontend/src/api/ frontend/src/utils/
git commit -m "feat: add TypeScript types, API client layer, and utils"
```

---
### Task 3: 路由 + 侧边栏 + 布局

**Files:**
- Create: `frontend/src/router/index.ts`
- Create: `frontend/src/components/AppSidebar.vue`
- Create: `frontend/src/components/StatusBadge.vue`
- Create: `frontend/src/components/VideoCard.vue`
- Modify: `frontend/src/main.ts`（取消 router 注释）

**Interfaces:**
- Produces: 可导航的完整布局，页面占位

- [ ] **Step 1: 创建路由定义**

```typescript
// frontend/src/router/index.ts
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/videos' },
    {
      path: '/videos',
      name: 'VideoList',
      component: () => import('@/views/VideoList.vue'),
      meta: { title: '视频管理', icon: 'VideoCamera' },
    },
    {
      path: '/videos/generate',
      name: 'VideoGenerate',
      component: () => import('@/views/VideoGenerate.vue'),
      meta: { title: '生成视频', icon: 'Plus' },
    },
    {
      path: '/videos/:id',
      name: 'VideoDetail',
      component: () => import('@/views/VideoDetail.vue'),
      meta: { title: '视频详情', hidden: true },
    },
    {
      path: '/hotspots',
      name: 'HotspotBoard',
      component: () => import('@/views/HotspotBoard.vue'),
      meta: { title: '热点看板', icon: 'TrendingUp' },
    },
    {
      path: '/compliance',
      name: 'Compliance',
      component: () => import('@/views/Compliance.vue'),
      meta: { title: '合规检查', icon: 'Checked' },
    },
  ],
})

export default router
```

- [ ] **Step 2: 创建侧边栏组件**

```vue
<!-- frontend/src/components/AppSidebar.vue -->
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

const route = useRoute()
const isCollapse = ref(false)
const toggleCollapse = () => (isCollapse.value = !isCollapse.value)

const menuItems = computed(() =>
  router.getRoutes()
    .filter(r => r.meta?.title && !r.meta?.hidden)
    .map(r => ({ path: r.path, title: r.meta.title, icon: r.meta.icon }))
)
</script>
```

- [ ] **Step 3: 创建 StatusBadge 组件**

```vue
<!-- frontend/src/components/StatusBadge.vue -->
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
```

- [ ] **Step 4: 创建各页面占位文件**

```vue
<!-- frontend/src/views/VideoList.vue -->
<template><div>视频管理（待实现）</div></template>

<!-- frontend/src/views/VideoGenerate.vue -->
<template><div>生成视频（待实现）</div></template>

<!-- frontend/src/views/VideoDetail.vue -->
<template><div>视频详情（待实现）</div></template>

<!-- frontend/src/views/HotspotBoard.vue -->
<template><div>热点看板（待实现）</div></template>

<!-- frontend/src/views/Compliance.vue -->
<template><div>合规检查（待实现）</div></template>
```

- [ ] **Step 5: 验证开发服务器**

```bash
cd /opt/codes/video-heat/frontend
pnpm dev &  # 后台运行
curl -s http://localhost:5173 | head -5
kill %1
```

Expected: Vue 应用正确响应，能看到 HTML 骨架

- [ ] **Step 6: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/router/ frontend/src/components/ frontend/src/views/
git commit -m "feat: add router, sidebar, and page stubs"
```

---
### Task 4: 视频管理列表页 (VideoList)

**Files:**
- Modify: `frontend/src/views/VideoList.vue`

**Interfaces:**
- Consumes: `listVideos()`, `deleteVideo()` from `api/videos`

- [ ] **Step 1: 实现 VideoList.vue**

```vue
<!-- frontend/src/views/VideoList.vue -->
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
import { listVideos, deleteVideo, generateVideo } from '@/api/videos'
import type { VideoResponse } from '@/types'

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
```

- [ ] **Step 2: 验证编译**

```bash
cd /opt/codes/video-heat/frontend
npx vue-tsc --noEmit
```

- [ ] **Step 3: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/views/VideoList.vue
git commit -m "feat: implement video list page with table, pagination, and actions"
```

---
### Task 5: 生成视频页 (VideoGenerate)

**Files:**
- Modify: `frontend/src/views/VideoGenerate.vue`

**Interfaces:**
- Consumes: `generateVideo()` from `api/videos`

- [ ] **Step 1: 实现 VideoGenerate.vue**

```vue
<!-- frontend/src/views/VideoGenerate.vue -->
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
```

- [ ] **Step 2: 验证编译**

```bash
cd /opt/codes/video-heat/frontend
npx vue-tsc --noEmit
```

- [ ] **Step 3: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/views/VideoGenerate.vue
git commit -m "feat: implement video generate page with form and result display"
```

---
### Task 6: 视频详情页 (VideoDetail)

**Files:**
- Modify: `frontend/src/views/VideoDetail.vue`

**Interfaces:**
- Consumes: `getVideo()` from `api/videos`, `checkCompliance()` from `api/compliance`

- [ ] **Step 1: 实现 VideoDetail.vue**

```vue
<!-- frontend/src/views/VideoDetail.vue -->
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
import { getVideo } from '@/api/videos'
import { checkCompliance } from '@/api/compliance'
import type { VideoResponse, ComplianceCheckResult } from '@/types'
import { ElMessage } from 'element-plus'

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
```

- [ ] **Step 2: 验证编译**

```bash
cd /opt/codes/video-heat/frontend
npx vue-tsc --noEmit
```

- [ ] **Step 3: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/views/VideoDetail.vue
git commit -m "feat: implement video detail page with player and compliance check"
```

---
### Task 7: 热点看板页 (HotspotBoard)

**Files:**
- Modify: `frontend/src/views/HotspotBoard.vue`

**Interfaces:**
- Consumes: `listHotspots()`, `generateFromHotspot()` from `api/hotspots`

- [ ] **Step 1: 实现 HotspotBoard.vue**

```vue
<!-- frontend/src/views/HotspotBoard.vue -->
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
```

- [ ] **Step 2: 验证编译**

```bash
cd /opt/codes/video-heat/frontend
npx vue-tsc --noEmit
```

- [ ] **Step 3: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/views/HotspotBoard.vue
git commit -m "feat: implement hotspot board page with list and generate action"
```

---
### Task 8: 合规检查页 (Compliance) + Token 设置

**Files:**
- Modify: `frontend/src/views/Compliance.vue`

**Interfaces:**
- Consumes: `listVideos()` from `api/videos`, `checkCompliance()` from `api/compliance`

- [ ] **Step 1: 实现 Compliance.vue**

```vue
<!-- frontend/src/views/Compliance.vue -->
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

const videos = ref<VideoResponse[]>([])
const selectedVideoId = ref('')
const checking = ref(false)
const result = ref<ComplianceCheckResult | null>(null)

const checkItems = computed(() => {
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
```

- [ ] **Step 2: 验证编译**

```bash
cd /opt/codes/video-heat/frontend
npx vue-tsc --noEmit
```

- [ ] **Step 3: Commit**

```bash
cd /opt/codes/video-heat
git add frontend/src/views/Compliance.vue
git commit -m "feat: implement compliance check page with video selector and results"
```

---
### Task 9: 前后端联调验证

**Action:** 启动后端 + 前端，验证全流程可运行

- [ ] **Step 1: 启动后端 API**

```bash
cd /opt/codes/video-heat/backend
source .venv/bin/activate
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 &
sleep 3
# 验证
curl -s http://localhost:8000/health
# 预期: {"status": "ok"}
```

- [ ] **Step 2: 启动前端开发服务器**

```bash
cd /opt/codes/video-heat/frontend
pnpm dev &
sleep 3
curl -s http://localhost:5173 | head -5
# 预期: 返回 HTML 页面内容
```

- [ ] **Step 3: 验证前后端连通**

```bash
# 通过 Vite proxy 调用后端 API
curl -s http://localhost:5173/api/health
# 预期: {"status": "ok"}

# 获取视频列表
curl -s http://localhost:5173/api/videos -H "X-API-Token: video-heat-default-token"
# 预期: {"total": 0, "items": []}
```

- [ ] **Step 4: 停止服务**

```bash
kill %2 %1 2>/dev/null
```

- [ ] **Step 5: 最终 Commit（如果联调中有修复）**

```bash
cd /opt/codes/video-heat
git add -A
git commit -m "fix: integration adjustments from end-to-end verification"
```

---
### 自审清单

- [x] **Spec 覆盖**: 所有 spec 中的页面（VideoList, VideoGenerate, VideoDetail, HotspotBoard, Compliance）都有对应 Task
- [x] **占位符检查**: 无 "TBD"/"TODO"，所有代码完整
- [x] **类型一致性**: `VideoResponse`, `PaginatedResponse<T>` 等类型在各 Task 中一致
- [x] **依赖顺序**: Task 1（脚手架）→ Task 2（types + api）→ Task 3（router + layout）→ Task 4-8（各页面）→ Task 9（联调）
