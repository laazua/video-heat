# 视频生成引擎设计文档

- **日期**: 2026-06-24
- **项目**: Video-Heat 自动化AI视频生成系统
- **主题**: 视频生成技术选型与引擎设计

---

## 1. 选型结论

### 最终方案：图文转视频（专业混合方案）

| 维度 | 选择 |
|------|------|
| **视频风格** | 图文转视频 — 脚本 + 免版权图片 + TTS配音 + 背景音乐 |
| **渲染引擎** | Python `moviepy` + `Pillow`（本地渲染） |
| **TTS引擎** | MVP: Edge-TTS（免费） → 正式: 火山引擎 TTS |
| **图片来源** | Unsplash/Pexels API（免版权），无匹配时用预设模板背景兜底 |
| **背景音乐** | 抖音开放平台免版权音乐库 |
| **AI标识** | 画面右上角固定显示"🤖 AI生成"，全程可见 |
| **输出规格** | 1920×1080, 30fps, H.264, MP4 |

### 方案对比

| 方案 | 成本 | 速度 | 合规风险 | 推荐度 |
|------|------|------|---------|-------|
| ✅ **图文转视频（混合方案）** | 极低 | 快（分钟级） | 低 | ⭐ 推荐 |
| ❌ 数字人播报 | 中 | 中 | **高**（仿冒真人红线） | 禁止 |
| ❌ AI动画生视频 | 高 | 慢（排队） | 低 | 不推荐 |
| ⚠️ 纯文字背景 | 极低 | 快 | 低 | 备选（完播率差） |

**不采用数字人的合规依据**：项目规则 `00-global-compliance.md` 第1条明确禁止"AI生成/替换任何真实人物的肖像、声音、身份信息"。

---

## 2. 系统架构

### 2.1 视频引擎在整体系统中的位置

```
脚本生成模块 ──→ 视频生成引擎 ──→ 发布前合规检查 ──→ 自动发布
                      ↑
                 火山引擎 TTS (正式)
                 Edge-TTS (MVP)
```

### 2.2 视频引擎内部架构

```
┌─────────────────────────────────────────────────────┐
│                 Video Engine                          │
│                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │  Subtitle     │  │  Media        │  │  Frame        │ │
│  │  Parser       │─→│  Fetcher      │─→│  Renderer     │ │
│  │  (字幕解析)   │  │  (素材获取)   │  │  (画面渲染)   │ │
│  └──────────────┘  └──────────────┘  └──────┬───────┘ │
│                                              │         │
│  ┌──────────────┐  ┌──────────────┐          │         │
│  │  TTS Engine   │  │  BGM Engine   │         │         │
│  │  (配音)       │  │  (背景音乐)   │─────────┘         │
│  └──────────────┘  └──────────────┘                     │
│                                              │         │
│                                       ┌──────▼───────┐ │
│                                       │  Compositor   │ │
│                                       │  (最终合成)   │ │
│                                       └──────────────┘ │
└─────────────────────────────────────────────────────┘
```

### 2.3 核心模块职责

| 模块 | 职责 | 关键技术 |
|------|------|---------|
| **SubtitleParser** | 脚本文本 → 字幕片段列表，每句附带时间戳 | NLP按句分割 + 语速估算 |
| **MediaFetcher** | 每句字幕 → 关键词 → 搜索/下载配图 | Unsplash/Pexels API, 本地LRU缓存 |
| **FrameRenderer** | 背景图 + 字幕文字 → 单帧画面 | Pillow (PIL), 文字渲染, 水印叠加 |
| **TTSEngine** | 逐句文本 → 语音音频片段 | `TTSProvider` 接口抽象 |
| **BGMEngine** | 加载背景音乐，音量调整 | pydub/moviepy |
| **Compositor** | 音视频多轨合成 → 最终MP4 | moviepy |

---

## 3. TTS 接口抽象设计（MVP→正式切换）

### 3.1 统一接口

```python
from abc import ABC, abstractmethod
from pathlib import Path

class TTSProvider(ABC):
    """TTS 引擎统一抽象接口"""

    @abstractmethod
    async def generate(self, text: str, output_path: Path) -> Path:
        """将文本合成为音频文件，返回音频文件路径"""
        ...

    @abstractmethod
    def supported_languages(self) -> list[str]:
        """返回支持的语言列表"""
        ...

    def estimate_cost(self, text: str) -> float:
        """估算该文本的TTS费用（正式版实现）"""
        return 0.0
```

### 3.2 MVP 实现：EdgeTTSProvider

```python
import edge_tts

class EdgeTTSProvider(TTSProvider):
    def __init__(self, voice: str = "zh-CN-XiaoxiaoNeural"):
        self.voice = voice

    async def generate(self, text: str, output_path: Path) -> Path:
        communicate = edge_tts.Communicate(text, self.voice)
        await communicate.save(str(output_path))
        return output_path

    def supported_languages(self) -> list[str]:
        return ["zh-CN", "en-US"]
```

### 3.3 正式实现：VolcanoTTSProvider

```python
import volcengine.Client

class VolcanoTTSProvider(TTSProvider):
    def __init__(self, app_id: str, access_token: str):
        self.client = volcengine.Client(app_id, access_token)

    async def generate(self, text: str, output_path: Path) -> Path:
        result = await self.client.synthesis(text)
        output_path.write_bytes(result.audio_data)
        return output_path

    def supported_languages(self) -> list[str]:
        return ["zh-CN"]

    def estimate_cost(self, text: str) -> float:
        # 火山引擎按字符计费
        return len(text) * 0.0001  # 示例费率
```

### 3.4 配置切换

```python
# config.py
TTS_PROVIDER = os.getenv("TTS_PROVIDER", "edge")  # MVP默认

# factory
PROVIDERS = {
    "edge": EdgeTTSProvider,
    "volcano": VolcanoTTSProvider,
}
tts = PROVIDERS[TTS_PROVIDER](**provider_configs[TTS_PROVIDER])
```

切换条件：
- 全流程跑通并稳定运行 1 周
- 确认 MVP 视频质量和完播率符合预期
- 此时切到火山引擎 TTS 提升配音质量，**代码变更仅改配置和安装依赖**

---

## 4. 视频渲染流程

### 4.1 逐步骤流程

```
Input: 脚本文本（string）
       ───────────
Step 1: 字幕解析
        - 按句号/问号/感叹号分句
        - 每句估算朗读时长（字数 × 0.25秒/字 + 0.3秒间隔）
        - 输出: [{index, text, duration}]
       ───────────
Step 2: 素材获取（并发）
        - 每句提取关键词（jieba分词 + TF-IDF）
        - 并发调用 Unsplash API 搜索图片（asyncio.gather）
        - 下载图片到本地缓存目录
        - 无匹配 → 按话题类别选择预设模板背景
       ───────────
Step 3: 画面渲染（逐帧）
        - 背景图缩放裁剪到 1920×1080
        - 叠加半透明暗色遮罩（黑色, alpha=0.3）
        - 底部1/3区域绘制白色字幕文字（带半透明黑底）
        - 右上角绘制"🤖 AI生成"水印（宽度5%）
        - 输出: PIL Image 列表
       ───────────
Step 4: TTS 配音
        - 逐句调用 TTSProvider.generate()
        - 同名文本缓存（不重复调用）
       ───────────
Step 5: 背景音乐加载
        - 从免版权音乐库随机选曲
        - 长度裁剪到视频总时长 ± fade
       ───────────
Step 6: 最终合成 (moviepy)
        - ImageSequenceClip(帧列表, fps=30)
        - concatenate_audioclip(TTS片段列表)
        - BGM 音量降至 35%（≤60%规则）
        - CompositeVideoClip([视频, 配音, BGM])
        - 输出: output.mp4
```

### 4.2 渲染参数

| 参数 | 值 | 规则来源 |
|------|-----|---------|
| 分辨率 | 1920×1080 | 02-content-generation |
| 帧率 | 30fps | 02-content-generation |
| 编码 | H.264 | 业界标准 |
| 时长 | 15-60s（严禁>90s） | 02-content-generation |
| 水印 | "🤖 AI生成"，右上角，宽度≥5%，透明度≤70% | 02-content-generation |
| BGM音量 | 不超过人声的60% | 02-content-generation |

---

## 5. 合规检查点

渲染完成后自动执行以下检查：

| 检查项 | 方法 | 不通过处理 |
|--------|------|-----------|
| 🔲 AI水印存在 | 检查帧图像右上角是否包含水印像素 | 触发 P1告警，重新渲染 |
| ⏱️ 时长合规 | 检查视频总时长 ≤ 90s | 触发 P2 告警，截断或重新生成 |
| 📐 分辨率正确 | 检查 1920×1080 | 触发 P2 告警，重新渲染 |
| 🔊 BGM音量合规 | 检查音频 RMS 比值 | 触发 P2 告警，混音调整 |

---

## 6. 错误处理

| 错误场景 | 处理方式 |
|---------|---------|
| Unsplash API 超时 | 重试1次 → 失败则走模板兜底 |
| TTS 调用失败 | 指数退避重试 (1s, 2s, 4s)，4次失败 → P2告警 |
| 图片下载失败 | 直接走模板兜底，不阻塞流程 |
| moviepy 合成失败 | 降低画质重试1次，仍失败 → P1告警 |
| 渲染超时（>5分钟） | 中断任务，P2告警，记录日志 |

---

## 7. MVP 依赖清单

```toml
# pyproject.toml
[project]
dependencies = [
    "moviepy>=1.0.3",
    "Pillow>=10.0.0",
    "edge-tts>=6.0.0",        # MVP TTS
    "httpx>=0.27.0",           # API调用
    "jieba>=0.42.1",           # 中文分词
]

[project.optional-dependencies]
volcano = [
    "volcengine-python-sdk",   # 正式版火山引擎TTS
]
```

**总依赖体积**：轻量，纯 Python 无需系统级依赖（ffmpeg 需额外安装）。

---

## 8. 目录结构（视频生成模块）

```
backend/
└── app/
    └── video/
        ├── __init__.py
        ├── engine.py            # 主入口：VideoEngine 编排类
        ├── subtitle.py          # SubtitleParser 字幕解析
        ├── media_fetcher.py     # MediaFetcher 素材获取
        ├── frame_renderer.py    # FrameRenderer 画面渲染
        ├── tts/
        │   ├── __init__.py      # TTSProvider 抽象 + factory
        │   ├── edge_provider.py # EdgeTTSProvider
        │   └── volcano_provider.py # VolcanoTTSProvider（正式）
        ├── compositor.py        # Compositor 最终合成
        └── templates/           # 预设模板背景图片
            ├── tech/
            ├── nature/
            └── urban/
```

---

## 9. 后续可优化方向（当前不做）

- **AI 生成配图**：用 Stable Diffusion 替代 Unsplash（成本高，MVP 不需要）
- **多语言 TTS 缓存**：同一段文本在多语言间共享缓存
- **视频模板引擎**：预设多种动态模板（文字飞入、转场动画等）
- **GPU 加速渲染**：OpenCL 加速，当前 CPU 渲染 30s 视频约 10-20s，MVP 阶段够用

---

## 10. 自审清单

- [x] 无 "TBD" 占位符
- [x] 各节之间一致（参数、接口、流程互相匹配）
- [x] 范围聚焦于"视频生成模块"一个可实施的单元
- [x] 所有需求明确无歧义（TTS 切换方式、渲染参数、错误处理）
- [x] 与项目规则无冲突（合规红线全部覆盖）
