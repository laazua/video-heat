import asyncio
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import httpx
from PIL import Image, ImageDraw

from app.video.subtitle import SubtitleSegment


@dataclass
class MediaAsset:
    segment_index: int
    image_path: Path
    source: str  # "unsplash" | "template"


class MediaFetcher:
    """素材获取器：根据字幕文本搜索配图，无匹配时用模板兜底"""

    # 预设模板背景颜色（无真实图片时的纯色背景）
    TEMPLATE_COLORS = [
        (25, 25, 45),    # 深蓝黑（科技）
        (30, 45, 30),    # 深绿（自然）
        (45, 35, 30),    # 深棕（城市）
        (40, 30, 45),    # 深紫（抽象）
        (45, 40, 35),    # 暖灰（通用）
    ]
    TEMPLATE_CATEGORY_KEYWORDS = {
        "tech": ["AI", "科技", "数据", "互联网", "软件", "芯片", "手机", "电脑"],
        "nature": ["自然", "环境", "天气", "动物", "植物", "地球", "海洋"],
        "urban": ["城市", "交通", "建筑", "经济", "商业", "市场"],
    }

    def __init__(self, cache_dir: Path, unsplash_key: str = ""):
        self._cache_dir = cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._unsplash_key = unsplash_key

    async def fetch(self, segments: list[SubtitleSegment]) -> list[MediaAsset]:
        """获取所有字幕段落的配图（并行获取）"""
        tasks = [self._fetch_single(seg) for seg in segments]
        results = await asyncio.gather(*tasks)
        # 按 segment_index 排序保持顺序
        results.sort(key=lambda x: x.segment_index)
        return results

    async def _fetch_single(self, segment: SubtitleSegment) -> MediaAsset:
        """获取单条字幕的配图"""
        # 尝试 Unsplash
        image_path = await self._search_unsplash_with_download(segment)
        if image_path:
            return MediaAsset(
                segment_index=segment.index,
                image_path=image_path,
                source="unsplash",
            )
        # 兜底：生成模板背景
        image_path = self._generate_template(segment)
        return MediaAsset(
            segment_index=segment.index,
            image_path=image_path,
            source="template",
        )

    async def _search_unsplash_with_download(self, segment: SubtitleSegment) -> Optional[Path]:
        """搜索 Unsplash 并下载图片"""
        if not self._unsplash_key:
            return None  # 无 API key 时跳过

        keywords = self._extract_keywords(segment.text)
        search_result = await self._search_unsplash(keywords)
        if not search_result:
            return None

        # 取搜索结果的第一张图
        photo = search_result.get("results", [])
        if not photo:
            return None

        image_url = photo[0]["urls"]["regular"]
        photo_id = photo[0]["id"]

        # 下载图片
        cache_path = self._cache_dir / f"unsplash_{photo_id}.jpg"
        if cache_path.exists():
            return cache_path

        async with httpx.AsyncClient() as client:
            response = await client.get(image_url, timeout=10)
            if response.status_code != 200:
                return None
            cache_path.write_bytes(response.content)
        return cache_path

    async def _search_unsplash(self, keywords: list[str]) -> Optional[dict]:
        """调用 Unsplash 搜索 API"""
        query = " ".join(keywords[:3])  # 最多用3个关键词
        url = "https://api.unsplash.com/search/photos"
        headers = {"Authorization": f"Client-ID {self._unsplash_key}"}
        params = {"query": query, "per_page": 1, "orientation": "landscape"}

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params, timeout=10)
                response.raise_for_status()
                return response.json()
        except Exception:
            return None

    def _extract_keywords(self, text: str) -> list[str]:
        """从文本中提取关键词"""
        # 移除标点
        for ch in "。！？；.!?;，,、":
            text = text.replace(ch, " ")
        # jieba 懒加载，避免测试时模块级别导入影响 monkeypatch
        import jieba
        words = jieba.lcut(text)
        # 过滤单字和停用词
        return [w for w in words if len(w) > 1]

    def _generate_template(self, segment: SubtitleSegment) -> Path:
        """生成模板背景图"""
        # 根据文本内容选择分类
        category = self._detect_category(segment.text)
        color_index = list(self.TEMPLATE_CATEGORY_KEYWORDS.keys()).index(category)
        bg_color = self.TEMPLATE_COLORS[color_index % len(self.TEMPLATE_COLORS)]

        # 生成本地缓存路径
        hash_key = hashlib.md5(segment.text.encode()).hexdigest()[:8]
        image_path = self._cache_dir / f"template_{segment.index}_{hash_key}.jpg"

        if image_path.exists():
            return image_path

        # 创建纯色背景
        img = Image.new("RGB", (1920, 1080), bg_color)
        # 添加简单的装饰性横线（模拟渐变感）
        draw = ImageDraw.Draw(img)
        for i in range(5):
            y_offset = 1080 // 5 * i
            brightness = int(25 + i * 8)
            line_color = (brightness, brightness, brightness)
            draw.line([(0, y_offset), (1920, y_offset)], fill=line_color, width=2)
        img.save(image_path, "JPEG", quality=85)
        return image_path

    def _detect_category(self, text: str) -> str:
        """检测文本所属类别"""
        for category, keywords in self.TEMPLATE_CATEGORY_KEYWORDS.items():
            for kw in keywords:
                if kw in text:
                    return category
        return "tech"  # 默认科技类
