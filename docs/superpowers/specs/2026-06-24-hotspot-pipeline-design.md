# Phase 4: 热点自动流水线设计文档

- **日期**: 2026-06-24
- **项目**: Video-Heat 自动化AI视频生成系统
- **主题**: 热点自动流水线（定时拉取 + 筛选打分 + 自动生成）

---

## 1. 架构总览

```
定时触发(每2h) → HotspotFetcher → HotspotFilter → QueueManager → AutoGenerator → VideoEngine
                      ↑                              ↑
              MockProvider/DouyinProvider          JSON DB (队列)
```

### 核心模块

| 模块 | 职责 |
|------|------|
| `HotspotProvider` | 抽象接口，MockProvider（MVP）/ DouyinProvider（正式） |
| `HotspotFetcher` | 调用 Provider 获取热点数据 |
| `HotspotFilter` | 黑名单过滤 + 筛选标准 + Priority_Score 打分 |
| `QueueManager` | 管理待生成队列（高优/普通） |
| `AutoGenerator` | 消费队列，调用 VideoService 生成视频 |
| `HotspotPipeline` | 编排器，串联全流程 |

## 2. 数据模型

```python
@dataclass
class Hotspot:
    title: str
    hot_value: int
    growth_rate: float      # 百分比
    duration: float         # 在榜时长（小时）
    tags: list[str]
    source: str             # "mock" / "douyin"
```

## 3. HotspotProvider 接口

```python
class HotspotProvider(ABC):
    @abstractmethod
    async def fetch(self) -> list[Hotspot]: ...
```

MockProvider 内置 20 条模拟热点数据（覆盖高分/中分/低分区间），无需 API Key。

## 4. 筛选逻辑

### 4.1 黑名单过滤

关键词库（可配置）：
- 政治敏感：政治、领导人、抗议、示威
- 名人绯闻：出轨、离婚、绯闻、丑闻
- 强监管：医疗、癌症、手术、投资、金融
- 违规：色情、赌博、暴力

### 4.2 筛选标准（满足任一即入池）

- 热度 > 50万
- 增长率 > 200%
- 在榜时长 > 4小时
- 标签包含预设关键词（科技/AI/影视/生活）

### 4.3 Priority_Score 计算

```
score = (hot_value/100万 min 1.0 × 0.4)
      + (growth_rate/500 min 1.0 × 0.3)
      + (duration/12 min 1.0 × 0.2)
      + (tag_match × 0.1)
      × 100
```

### 4.4 决策规则

| 得分 | 处理 |
|------|------|
| > 80 | 立即生成（高优先级队列） |
| 60-80 | 排入队列（普通优先级） |
| < 60 | 不入池，仅记录 |

## 5. 文件结构

```
backend/app/
└── hotspot/
    ├── __init__.py
    ├── models.py              # Hotspot dataclass
    ├── providers/
    │   ├── __init__.py        # HotspotProvider 抽象
    │   ├── mock_provider.py   # MockProvider 模拟数据
    │   └── douyin_provider.py # DouyinProvider 存根
    ├── filter.py              # HotspotFilter 黑名单+筛选+打分
    ├── queue.py               # QueueManager 队列管理
    ├── generator.py           # AutoGenerator 消费队列
    └── pipeline.py            # HotspotPipeline 编排器
```

## 6. 依赖关系

```
HotspotPipeline
  ├── HotspotFetcher → HotspotProvider(Mock|Douyin)
  ├── HotspotFilter
  ├── QueueManager → JSON Database
  └── AutoGenerator → VideoService
```

## 7. 自审清单

- [x] 无 "TBD" 占位符
- [x] 各模块接口清晰，职责分离
- [x] 范围聚焦热点流水线，未混入其他功能
- [x] 规则覆盖：所有 01-hotspot-pipeline.md 的规则已实现
- [x] MockProvider 可单独测试，不依赖外部 API
