# Phase 1: FastAPI 接口层设计文档

- **日期**: 2026-06-24
- **项目**: Video-Heat 自动化AI视频生成系统
- **主题**: FastAPI 后端 API 层设计与实现

---

## 1. 概述

在已有的视频生成引擎（`backend/app/video/`）之上，构建 FastAPI 接口层，将引擎功能封装为 REST API，供后续 Vue 管理后台调用。

### 范围

Phase 1 仅构建**后端 API 层**，包括：
- 视频生成/列表/详情/删除
- 热点列表与从热点生成视频
- 合规检查
- Bearer Token 认证
- JSON 文件存储（后续可替换为数据库）

### 非范围（后续 Phase）

- Vue 管理后台前端（Phase 2）
- 热点自动拉取/筛选流水线（Phase 3）
- 数据库升级（SQLite/PostgreSQL）

---

## 2. 新增文件结构

```
backend/app/
├── main.py                  # FastAPI 应用入口
├── config.py                # 配置管理（pydantic-settings）
├── api/
│   ├── __init__.py
│   ├── auth.py              # Bearer Token 认证依赖
│   ├── videos.py            # 视频 CRUD 路由
│   ├── hotspots.py          # 热点路由（存根）
│   └── compliance.py        # 合规检查路由
├── schemas/
│   ├── __init__.py
│   ├── common.py            # 分页/通用 Pydantic 模型
│   ├── video.py             # 视频请求/响应模型
│   └── hotspot.py           # 热点模型
├── services/
│   ├── __init__.py
│   ├── video_service.py     # 视频业务逻辑
│   ├── hotspot_service.py   # 热点业务逻辑
│   └── compliance_service.py# 合规检查逻辑
└── db/
    ├── __init__.py
    └── json_db.py           # JSON 文件存储
```

---

## 3. API 接口列表

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | `/api/auth/verify` | 否 | 验证 API Token |
| POST | `/api/videos/generate` | 是 | 提交脚本生成视频 |
| GET | `/api/videos` | 是 | 视频列表（分页） |
| GET | `/api/videos/{id}` | 是 | 视频详情 |
| DELETE | `/api/videos/{id}` | 是 | 删除视频 |
| POST | `/api/videos/{id}/regenerate` | 是 | 重新生成 |
| GET | `/api/hotspots` | 是 | 热点列表 |
| POST | `/api/hotspots/{id}/generate` | 是 | 从热点创建视频 |
| POST | `/api/compliance/check` | 是 | 手动触发合规检查 |

所有 `/api/videos/*`、`/api/hotspots/*`、`/api/compliance/*` 路由通过全局 `Depends(auth.verify_token)` 保护。

---

## 4. 认证设计

Bearer Token 认证，通过请求头 `X-API-Token` 传递。

```python
# api/auth.py
async def verify_token(x_api_token: str = Header(...)):
    if x_api_token != settings.api_token:
        raise HTTPException(401, "Invalid token")
```

Token 默认值 `video-heat-default-token`，通过环境变量 `VH_API_TOKEN` 覆盖。

---

## 5. 配置管理

基于 `pydantic-settings`，所有配置通过 `VH_` 前缀的环境变量覆盖：

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|---------|--------|------|
| `api_token` | `VH_API_TOKEN` | `video-heat-default-token` | API 访问令牌 |
| `video_output_dir` | `VH_VIDEO_OUTPUT_DIR` | `./output` | 视频输出目录 |
| `music_dir` | `VH_MUSIC_DIR` | `./music` | 背景音乐目录 |
| `cache_dir` | `VH_CACHE_DIR` | `./cache` | 缓存目录 |
| `db_path` | `VH_DB_PATH` | `./data/db.json` | JSON 数据库路径 |
| `unsplash_key` | `VH_UNSPLASH_KEY` | `""` | Unsplash API Key |
| `tts_provider` | `VH_TTS_PROVIDER` | `edge` | TTS 引擎 |

---

## 6. 数据存储设计

### 6.1 JSON 数据库接口

```python
class JSONDatabase:
    def __init__(self, db_path: str)           # 加载/创建 JSON 文件
    def insert(collection, item) -> dict        # 插入记录
    def list(collection, skip, limit) -> list   # 分页列表
    def get(collection, id) -> dict | None      # 按 ID 查询
    def update(collection, id, updates) -> dict # 更新记录
    def delete(collection, id) -> bool          # 删除记录
```

### 6.2 视频记录结构

```json
{
  "id": "a1b2c3d4",
  "title": "今日AI圈大新闻",
  "script": "...",
  "status": "completed",
  "video_path": "./output/a1b2c3d4.mp4",
  "duration": 30.5,
  "error_message": null,
  "created_at": "2026-06-24T10:00:00",
  "updated_at": "2026-06-24T10:01:30"
}
```

---

## 7. 服务层设计

### 7.1 VideoService

```python
class VideoService:
    async def create(script, title) -> dict     # 异步生成视频并记录
    def list(skip, limit) -> list               # 列表
    def get(video_id) -> dict | None            # 详情
    def delete(video_id) -> bool                # 删除文件+记录
```

`create()` 流程：
1. `db.insert(videos, ...)` 创建记录（status=generating）
2. `engine.generate(script, output_path)` 调用引擎
3. 成功 → `db.update(status=completed, video_path=...)`
4. 失败 → `db.update(status=failed, error_message=...)`

### 7.2 HotspotService（Phase 1 存根）

```python
class HotspotService:
    def list(skip, limit) -> list               # 返回空列表（Phase 3 实现）
```

### 7.3 ComplianceService

```python
class ComplianceService:
    def check_video(video_id) -> ComplianceResult  # 调用 ComplianceChecker
```

---

## 8. 错误处理

| 场景 | HTTP 状态码 | 响应体 |
|------|------------|--------|
| 认证失败 | 401 | `{"detail": "Invalid token"}` |
| 资源不存在 | 404 | `{"detail": "Video not found"}` |
| 生成失败 | 200 + status=failed | `{"id": "...", "status": "failed", "error_message": "..."}` |
| 参数校验失败 | 422 | FastAPI 默认校验错误 |

---

## 9. 依赖清单

```toml
# pyproject.toml 新增依赖
[project.dependencies]
# ... 已有依赖 ...
fastapi = ">=0.115.0"
uvicorn = {extras = ["standard"], version = ">=0.32.0"}
pydantic-settings = ">=2.6.0"
```

---

## 10. 启动方式

```bash
# 安装依赖
cd backend && source .venv/bin/activate
uv pip install fastapi uvicorn pydantic-settings

# 开发启动
uv run uvicorn app.main:app --reload --port 8000

# 生产启动
VH_API_TOKEN=my-secret-token uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 11. 自审清单

- [x] 无 "TBD" 占位符
- [x] 各节之间一致（接口签名、数据模型、配置项互相对应）
- [x] 范围聚焦于 Phase 1 API 层，未混入 Phase 2/3 的内容
- [x] 所有需求明确（认证方式、路由路径、存储方案、错误处理）
- [x] 与已有视频引擎模块的接口清晰
