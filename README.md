# Video-Heat 自动化AI视频生成系统

自动捕获抖音热点 → AI生成视频 → 自动发布，实现"追热点"全流程自动化。可通过管理后台对发布流程进行干预和监控。

## 📦 项目结构

```
video-heat/
├── backend/                    # Python 后端
│   ├── app/
│   │   ├── main.py             # FastAPI 应用入口
│   │   ├── config.py           # 配置管理（pydantic-settings）
│   │   ├── api/                # REST API 路由
│   │   │   ├── auth.py         # Bearer Token 认证
│   │   │   ├── videos.py       # 视频 CRUD
│   │   │   ├── hotspots.py     # 热点接口
│   │   │   └── compliance.py   # 合规检查
│   │   ├── schemas/            # Pydantic 数据模型
│   │   ├── services/           # 业务逻辑层
│   │   ├── db/                 # 数据存储
│   │   │   └── json_db.py      # JSON 文件存储（可替换为 SQLite）
│   │   └── video/              # 视频生成引擎
│   │       ├── engine.py       # 全流程编排器
│   │       ├── subtitle.py     # 字幕解析
│   │       ├── media_fetcher.py# 素材获取（Unsplash + 模板兜底）
│   │       ├── frame_renderer.py # 画面渲染（字幕+水印）
│   │       ├── tts/            # TTS 接口（Edge-TTS MVP / 火山引擎正式）
│   │       ├── bgm.py          # 背景音乐
│   │       ├── compositor.py   # moviepy 视频合成
│   │       └── compliance.py   # 合规检查器
│   └── tests/                  # 测试（92 个）
├── frontend/                   # Vue 3 管理后台
│   ├── src/
│   │   ├── views/              # 5 个页面
│   │   │   ├── VideoList.vue    # 视频列表
│   │   │   ├── VideoGenerate.vue# 生成视频
│   │   │   ├── VideoDetail.vue  # 视频详情
│   │   │   ├── HotspotBoard.vue # 热点看板
│   │   │   └── Compliance.vue   # 合规检查
│   │   ├── api/                # API 客户端（Axios）
│   │   ├── components/         # 通用组件
│   │   ├── router/             # 路由定义
│   │   └── types/              # TypeScript 类型
│   └── ...
├── docs/superpowers/
│   ├── specs/                  # 设计文档
│   └── plans/                  # 实施计划
└── .claude/rules/              # 项目规则（合规/热点/发布/告警）
```

## 🚀 快速启动

### 后端

```bash
cd backend
# 安装依赖
uv venv && source .venv/bin/activate
uv pip install -e .

# 启动 API 服务
VH_API_TOKEN=your-token uv run uvicorn app.main:app --reload --port 8000

# 运行测试
source .venv/bin/activate && python -m pytest tests/ -v
```

### 前端

```bash
cd frontend
pnpm install

# 启动开发服务器（自动代理 /api 到后端）
pnpm dev

# 构建生产版本
pnpm build
```

### 配置

所有配置通过 `VH_` 前缀的环境变量设置：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `VH_API_TOKEN` | `video-heat-default-token` | API 访问密钥 |
| `VH_VIDEO_OUTPUT_DIR` | `./output` | 视频输出目录 |
| `VH_MUSIC_DIR` | `./music` | 背景音乐目录 |
| `VH_CACHE_DIR` | `./cache` | 缓存目录 |
| `VH_DB_PATH` | `./data/db.json` | 数据库路径 |
| `VH_TTS_PROVIDER` | `edge` | TTS 引擎（edge/volcano） |
| `VITE_API_BASE` | `/api` | 前端 API 地址 |

## 🧪 测试

后端共 **92 个测试**，覆盖全部模块：

```bash
cd backend && source .venv/bin/activate
python -m pytest tests/ -v           # 全部测试
python -m pytest tests/test_xxx.py   # 单个文件
```

前端通过 TypeScript 类型检查：

```bash
cd frontend && npx vue-tsc --noEmit  # 类型检查
```

## 🏗️ 项目状态

| 阶段 | 版本 | 状态 | 说明 |
|------|------|------|------|
| Phase 1 | `v0.1.0-mvp` | ✅ 完成 | 视频生成引擎（Python） |
| Phase 2 | `v0.2.0-api` | ✅ 完成 | FastAPI 接口层 |
| Phase 3 | `v0.3.0-frontend` | ✅ 完成 | Vue 管理后台 |
| Phase 4 | — | ⏳ 待开始 | 热点自动流水线 |
| 部署 | — | ⏳ 待开始 | Docker Compose |

## 📋 后续计划（待实现）

### Phase 4: 热点自动流水线

- [ ] 热点定时拉取（每 2 小时）
- [ ] Priority_Score 筛选与排序
- [ ] 黑名单过滤
- [ ] 自动触发视频生成
- [ ] 发布策略管理（黄金时段推送）

### 部署方案

- [ ] Docker Compose（后端 + 前端 + 依赖）
- [ ] CI/CD 流水线
- [ ] 日志归档与监控告警

## ⚙️ 技术栈

- **运行时**: Python 3.14 (uv)
- **后端框架**: FastAPI
- **前端**: Vue 3 + TypeScript + Element Plus + Vite
- **视频渲染**: moviepy + Pillow
- **TTS**: Edge-TTS（MVP）/ 火山引擎 TTS（正式）
- **素材**: Unsplash API + 模板背景兜底
- **存储**: JSON 文件（可升级为 SQLite）

## 🚨 合规须知

详见 `.claude/rules/00-global-compliance.md`，核心红线：
- 🔴 禁止 AI 仿冒真人肖像/声音
- 🔴 禁止使用未经授权的素材
- 🔴 所有 AI 内容必须全程标注"🤖 AI生成"
- 🔴 视频时长严禁超过 90 秒
