# 热点自动流水线 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现热点自动流水线，定时拉取/筛选/打分热点，自动生成视频。

**Architecture:** HotspotProvider 抽象（Mock/Douyin）→ HotspotFilter → QueueManager → AutoGenerator，由 HotspotPipeline 编排。

**Tech Stack:** Python 3.14, asyncio, pytest, JSON DB

## Global Constraints

- 所有新文件在 `backend/app/hotspot/` 下
- Priority_Score 公式：`(hot_value/100万×0.4 + growth_rate/500×0.3 + duration/12×0.2 + tag_match×0.1) × 100`
- 决策：>80 高优队列，60-80 普通队列，<60 不入池
- 黑名单关键词：政治/领导人/抗议/示威/出轨/离婚/绯闻/医疗/癌症/手术/投资/色情/赌博/暴力
- 每日最大生成量：3 条（03-publish-workflow）
- MockProvider 不需要 API Key，内置 20 条数据
- 所有评分四舍五入保留 1 位小数

---
### Task 1: Models + Provider 抽象

**Files:**
- Create: `backend/app/hotspot/__init__.py`
- Create: `backend/app/hotspot/models.py`
- Create: `backend/app/hotspot/providers/__init__.py`
- Create: `backend/tests/test_hotspot_models.py`

**Produces:**
```python
@dataclass
class Hotspot:
    title: str
    hot_value: int
    growth_rate: float
    duration: float
    tags: list[str]
    source: str

class HotspotProvider(ABC):
    async def fetch(self) -> list[Hotspot]
```

Write tests, implement, verify, commit.

---
### Task 2: MockProvider（20 条模拟数据）

**Files:**
- Create: `backend/app/hotspot/providers/mock_provider.py`
- Create: `backend/tests/test_mock_provider.py`

MockProvider 内置 20 条热点数据：
- 5 条高分（>80，含 AI/科技类）
- 8 条中分（60-80）
- 4 条低分（<60）
- 3 条黑名单（应被过滤）

每条有合理的 `hot_value`、`growth_rate`、`duration`、`tags`。

Write tests, implement, verify, commit.

---
### Task 3: HotspotFilter

**Files:**
- Create: `backend/app/hotspot/filter.py`
- Create: `backend/tests/test_filter.py`

**Features:**
1. `filter_blacklist(hotspots)` — 关键词匹配剔除
2. `filter_criteria(hotspots)` — 四项标准（任一即入池）
3. `calculate_score(hotspot)` — Priority_Score 公式
4. `process(hotspots)` → `(high_priority, normal_priority, rejected)`

Write tests (blacklist, criteria, score calculation edge cases), implement, commit.

---
### Task 4: QueueManager

**Files:**
- Create: `backend/app/hotspot/queue.py`
- Create: `backend/tests/test_queue.py`

**Interfaces:**
```python
class QueueManager:
    def __init__(self, db)
    def enqueue(self, hotspot, score, priority) -> dict
    def dequeue(self) -> dict | None
    def peek(self) -> dict | None
    def list(self, status=None) -> list[dict]
    def update_status(self, item_id, status) -> dict | None
    def daily_count(self) -> int
```

队列项 JSON 结构：`{id, hotspot_id, title, score, priority, status, created_at}`

Write tests (enqueue/dequeue ordering, daily_count limit), implement, commit.

---
### Task 5: AutoGenerator

**Files:**
- Create: `backend/app/hotspot/generator.py`
- Create: `backend/tests/test_generator.py`

```python
class AutoGenerator:
    def __init__(self, db, video_service)
    async def process_queue(self) -> list[dict]
    async def process_item(self, item) -> dict
```

`process_queue` 循环 dequeue → 调用 VideoService.create → 更新状态。每日不超过 3 条。

Write tests (mock VideoService), implement, commit.

---
### Task 6: HotspotPipeline 编排器

**Files:**
- Create: `backend/app/hotspot/pipeline.py`
- Create: `backend/tests/test_pipeline.py`

```python
class HotspotPipeline:
    def __init__(self, db, video_service)
    async def run(self) -> PipelineResult
```

`run()` 串联：fetch → filter → enqueue → process_queue。返回统计结果。

Write tests (full pipeline with all mocks), implement, commit.

---
### Task 7: 集成到 FastAPI + 定时调度

**Files:**
- Modify: `backend/app/main.py` — 注册定时任务
- Modify: `backend/app/api/hotspots.py` — 新增流水线控制路由

新增路由：
- `POST /api/pipeline/run` — 手动触发流水线
- `GET /api/pipeline/status` — 流水线运行状态
- `POST /api/pipeline/schedule` — 设置定时间隔

定时方案：用 `asyncio.create_task` + `while True: await asyncio.sleep(7200)` 实现每 2 小时运行。

Write tests, implement, verify smoke test, commit.

---
### 自审清单

- [x] Spec 覆盖：models, providers, filter, queue, generator, pipeline 都有对应 Task
- [x] 无占位符
- [x] 类型一致：Hotspot dataclass 在 Task 1 定义，Task 2-7 共享
- [x] 依赖顺序：Task 1→2→3→4→5→6→7
