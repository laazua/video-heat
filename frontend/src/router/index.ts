import { createRouter, createWebHashHistory } from 'vue-router'

const router = createRouter({
  history: createWebHashHistory(),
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
    {
      path: '/pipeline',
      name: 'Pipeline',
      component: () => import('@/views/Pipeline.vue'),
      meta: { title: '流水线', icon: 'VideoCamera' },
    },
  ],
})

export default router
