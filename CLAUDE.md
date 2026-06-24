# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🎯 项目目标
自动捕获抖音热点 → AI生成视频 → 自动发布，实现"追热点"全流程自动化。可通过管理后台对发布流程进行干预和监控。

## 🔧 技术栈
- **运行时**: Python 3.14 (uv 包管理)
- **后端**: FastAPI
- **前端**: Vue.js (Vite)
- **AI视频生成**: 待选型
- **部署**: 待定

## 📁 当前项目状态
**项目处于初期设计阶段**，尚无可运行代码。代码库只包含 `.claude/rules/` 下的规则定义文件。

## 🏗️ 架构总览（基于规则定义）

系统由以下核心流水线阶段组成，每阶段对应一个规则文件：

```
抖音开放平台 API
    │
    ▼
┌─────────────────────────────┐
│  Stage 1: 热点获取与筛选     │  ← 01-hotspot-pipeline.md
│  (每2小时拉取 / 打分排序)    │
└─────────────┬───────────────┘
              │ 得分 > 80 → 立即生成
              │ 60-80  → 排入队列
              ▼
┌─────────────────────────────┐
│  Stage 2: AI视频内容生成     │  ← 02-content-generation.md
│  (脚本生成 / 视频渲染)       │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│  Stage 3: 合规检查           │  ← 00-global-compliance.md
│  (AI标识 / 侵权检测 / 时长)   │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│  Stage 4: 自动发布           │  ← 03-publish-workflow.md
│  (发布策略 / 监控 / 撤回)    │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│  Stage 5: 异常熔断与审计      │  ← 04-error-handling.md
│  (三级告警 / 重试 / 日志)     │
└─────────────────────────────┘
```

### 关键设计要点
- **并行处理**: 热点获取→脚本生成可并行处理3-5个热点；视频渲染与发布审核通过消息队列异步解耦
- **缓存策略**: 热搜数据缓存2h，脚本缓存24h，渲染缓存7天清理
- **熔断机制**: 任何环节违规立即停止，P0/P1/P2 三级告警
- **合规红线**: AI内容必须全程标注"AI生成"；禁止Deepfake/仿冒真人/版权侵权

## 📐 建议的项目目录结构

当开始实现时，建议采用以下结构：

```
video-heat/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 配置管理
│   │   ├── api/                 # API 路由
│   │   ├── core/                # 核心业务逻辑
│   │   │   ├── hotspot/         # 热点获取与筛选
│   │   │   ├── script/          # 脚本生成
│   │   │   ├── video/           # 视频渲染
│   │   │   └── publisher/       # 发布管理
│   │   ├── models/              # 数据模型
│   │   ├── schemas/             # Pydantic 模型
│   │   └── utils/               # 工具函数
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── views/               # 页面
│   │   ├── components/          # 组件
│   │   ├── api/                 # API 调用
│   │   └── router/              # 路由
│   └── package.json
├── .claude/rules/               # 不要修改——项目规则文件
│   ├── 00-global-compliance.md
│   ├── 01-hotspot-pipeline.md
│   ├── 02-content-generation.md
│   ├── 03-publish-workflow.md
│   ├── 04-error-handling.md
│   └── 05-performance-optimization.md
└── CLAUDE.md
```

## 💻 常用开发命令

### 后端（uv + Python 3.14）
```bash
# 启动虚拟环境并安装依赖
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"

# 启动开发服务器
uv run uvicorn app.main:app --reload --port 8000

# 运行测试
uv run pytest
uv run pytest tests/test_specific.py -k "test_name"  # 单个测试

# 代码检查
uv run ruff check .
uv run ruff format --check .
uv run mypy .

# 依赖管理
uv add fastapi httpx  # 添加依赖
uv remove httpx       # 移除依赖
uv sync               # 同步依赖锁
```

### 前端（Vue + Vite）
```bash
# 安装依赖
pnpm install   # 或 npm install

# 启动开发服务器
pnpm dev       # 或 npm run dev

# 构建
pnpm build     # 或 npm run build

# 运行测试
pnpm test:unit  # 单元测试

# 代码检查
pnpm lint
```

### 全栈开发
```bash
# 同时启动前后端开发服务器（需在项目根目录配置）
# 建议使用 tmux 或 concurrently 分别启动前后端
```

## 📋 关键规则速查

所有项目规则文件在 `.claude/rules/` 目录下，实现任何功能前务必阅读：

| 文件 | 内容 | 优先度 |
|------|------|--------|
| `00-global-compliance.md` | 合规红线（AI标识/版权/熔断） | 🔴 最高 |
| `01-hotspot-pipeline.md` | 热点获取/筛选/打分 | 🟠 高 |
| `02-content-generation.md` | 脚本生成/视频渲染规范 | 🟠 高 |
| `03-publish-workflow.md` | 发布前检查/策略/监控/撤回 | 🟡 中 |
| `04-error-handling.md` | 告警体系/重试/审计日志 | 🟡 中 |
| `05-performance-optimization.md` | 并行/缓存/配额管理 | 🟢 标准 |

## ⚙️ 热门话题优先级评分公式
```
Priority_Score = (热度值 × 0.4) + (增长率 × 0.3) + (在榜时长 × 0.2) + (标签匹配度 × 0.1)
```

## 🔒 发布前检查清单（全部通过才能发布）
- [ ] AI标识已正确添加（位置/尺寸/透明度/时长）
- [ ] 脚本已通过侵权检测（无高亮标记）
- [ ] 视频时长在允许范围内（热点快讯15-30s / 深度解读45-60s，严禁>90s）
- [ ] 画面无闪屏/撕裂/低画质
- [ ] 背景音乐已授权（仅用抖音免版权音乐库）
- [ ] 文案描述包含"本视频由AI生成"声明

## ⏰ 发布窗口
- **黄金时段**: 工作日 18:00-22:00
- **冷启动时段**: 节假日 10:00-12:00
- **限流**: 同一账号每日不超过3条

## 🚨 告警级别
| 级别 | 触发条件 | 响应方式 |
|------|----------|----------|
| **P0** | API密钥失效/违规内容发布 | 立即熔断，短信+电话 |
| **P1** | 接口超时3次/渲染失败5次 | 暂停该环节，邮件+钉钉 |
| **P2** | 热点获取延迟/AI响应慢 | 记录日志，仅邮件 |

## 📝 开发规范
- 所有对话必须以 `[主人]` 开头
- 回复使用中文
- API密钥/令牌等敏感信息不得提交到代码库
- 每个环节必须记录审计日志：`timestamp \| operation \| input_hash \| output_hash \| duration \| status \| error_code`
- 日志保留至少30天
