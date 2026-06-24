# Phase 2: Vue 管理后台设计文档

- **日期**: 2026-06-24
- **项目**: Video-Heat 自动化AI视频生成系统
- **主题**: Vue 3 + TypeScript + Element Plus 管理后台

---

## 1. 技术栈

| 维度 | 选择 |
|------|------|
| 框架 | Vue 3 (Composition API) |
| 语言 | TypeScript |
| 构建 | Vite 6 |
| UI 组件 | Element Plus |
| 路由 | Vue Router 4 |
| HTTP | Axios |
| 包管理 | pnpm |

## 2. 目录结构

```
frontend/
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── env.d.ts
├── src/
│   ├── main.ts
│   ├── App.vue                  # 根组件：el-container 布局
│   ├── router/
│   │   └── index.ts             # 路由定义（5 个页面）
│   ├── api/
│   │   ├── client.ts            # Axios 实例（Token 拦截器）
│   │   ├── videos.ts            # 视频 API
│   │   ├── hotspots.ts          # 热点 API
│   │   └── compliance.ts        # 合规 API
│   ├── views/
│   │   ├── VideoList.vue        # 视频列表
│   │   ├── VideoDetail.vue      # 视频详情
│   │   ├── VideoGenerate.vue    # 生成视频
│   │   ├── HotspotBoard.vue     # 热点看板
│   │   └── Compliance.vue       # 合规检查
│   ├── components/
│   │   ├── AppSidebar.vue       # 侧边栏(el-menu)
│   │   ├── VideoCard.vue        # 视频卡片
│   │   └── StatusBadge.vue      # 状态徽标
│   ├── types/
│   │   └── index.ts             # TS 类型定义
│   └── utils/
│       └── format.ts            # 格式化工具
```

## 3. 路由设计

| 路径 | 页面 | 侧边栏显示 |
|------|------|-----------|
| `/videos` | VideoList | ✅ 视频管理 |
| `/videos/generate` | VideoGenerate | ✅ 生成视频 |
| `/videos/:id` | VideoDetail | ❌ 隐藏 |
| `/hotspots` | HotspotBoard | ✅ 热点看板 |
| `/compliance` | Compliance | ✅ 合规检查 |

首页 `/` 重定向到 `/videos`。

## 4. 页面功能说明

### 4.1 视频列表 (VideoList)
- Element Plus `el-table` 分页表格
- 列：ID、标题、状态（StatusBadge）、时长、创建时间、操作
- 操作：查看详情、重新生成、删除（确认对话框）
- 顶部：搜索框 + "生成视频" 按钮

### 4.2 生成视频 (VideoGenerate)
- 表单：脚本输入框（el-input type="textarea"）+ 标题（可选）
- 提交后调用 `POST /api/videos/generate`
- 轮询视频状态，显示进度
- 完成后跳转到详情页

### 4.3 视频详情 (VideoDetail)
- 显示视频元信息（标题、脚本、状态、时长）
- 如果有视频文件，显示视频播放器（`<video>`）
- 合规检查结果
- 操作按钮：重新生成、删除、返回列表

### 4.4 热点看板 (HotspotBoard)
- 热点列表（el-table）
- 列：标题、热度、优先级分、时间
- 操作："生成视频" 按钮
- Phase 3 将接入真实热点数据

### 4.5 合规检查 (Compliance)
- 视频选择器（el-select，加载已完成的视频）
- 点击检查，显示结果（通过/失败 + 详细检查项）

## 5. 布局设计

```
┌────────────────────────────────────────┐
│  Header: Video-Heat 管理后台            │
├──────┬─────────────────────────────────┤
│      │                                 │
│ Side │        Content (router-view)     │
│ bar  │                                 │
│      │                                 │
│      │                                 │
└──────┴─────────────────────────────────┘
```

使用 Element Plus Container 布局：
- `el-container` → `el-aside`(侧边栏, 240px) + `el-container` → `el-header` + `el-main`

## 6. API 接口对接

| 前端 API 文件 | 后端接口 |
|--------------|---------|
| `api/videos.ts` | GET/POST/DELETE `/api/videos/*` |
| `api/hotspots.ts` | GET `/api/hotspots` / POST `/api/hotspots/:id/generate` |
| `api/compliance.ts` | POST `/api/compliance/check` |

所有请求自动通过 Axios 拦截器注入 `X-API-Token` Header。

## 7. 认证与配置

- Token 存储在 `localStorage` 中，key: `api_token`
- 默认值从 `VITE_API_TOKEN` 环境变量读取
- API base URL 从 `VITE_API_BASE` 环境变量读取（默认 `http://localhost:8000`）
- 401 响应时跳转到 Token 设置界面

## 8. 自审清单

- [x] 无 "TBD" 占位符
- [x] 各节之间一致（路由、页面、API 对应关系匹配）
- [x] 范围聚焦 Vue 前端，未混入后端改动
- [x] 所有需求明确（框架选型、页面功能、API 对接）
