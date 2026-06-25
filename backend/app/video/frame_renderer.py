from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageFont

from app.video.subtitle import SubtitleSegment
from app.video.media_fetcher import MediaAsset


@dataclass
class FrameSequence:
    segment_index: int
    frames: list[Image.Image]
    fps: int = 30


class FrameRenderer:
    """画面渲染器：背景图 + 字幕文字 + AI水印"""

    OUTPUT_SIZE = (1920, 1080)
    FPS = 30

    # 字幕区域（底部1/3）
    SUBTITLE_BOX = (100, 720, 1820, 1000)
    # AI水印（右上角）
    WATERMARK_TEXT = "🤖 AI生成"
    WATERMARK_MARGIN = (20, 20)

    def __init__(self, watermark_opacity: float = 0.7):
        # 强制不超过70%
        self._watermark_opacity = min(watermark_opacity, 0.7)
        # 尝试加载中文字体，失败则用默认
        self._font_subtitle: Optional[ImageFont.FreeTypeFont] = None
        self._font_watermark: Optional[ImageFont.FreeTypeFont] = None
        self._init_fonts()

    def _init_fonts(self):
        """初始化字体"""
        font_paths = [
            "/usr/share/fonts/google-droid-sans-fonts/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for path in font_paths:
            font = Path(path)
            if font.exists():
                try:
                    self._font_subtitle = ImageFont.truetype(str(font), 48)
                    self._font_watermark = ImageFont.truetype(str(font), 32)
                    return
                except Exception:
                    continue
        # 无可用字体时使用默认
        self._font_subtitle = ImageFont.load_default()
        self._font_watermark = ImageFont.load_default()

    def render(
        self,
        assets: list[MediaAsset],
        segments: list[SubtitleSegment],
    ) -> list[FrameSequence]:
        """渲染所有字幕段落的帧序列"""
        # 构建 segment_index → 数据的映射
        asset_map = {a.segment_index: a for a in assets}
        seg_map = {s.index: s for s in segments}
        all_indices = sorted(set(a.segment_index for a in assets) | set(s.index for s in segments))

        sequences: list[FrameSequence] = []
        for idx in all_indices:
            asset = asset_map.get(idx)
            seg = seg_map.get(idx)
            if asset is None or seg is None:
                continue
            frames = self._render_segment(asset, seg)
            sequences.append(FrameSequence(
                segment_index=idx,
                frames=frames,
                fps=self.FPS,
            ))

        return sequences

    def _render_segment(self, asset: MediaAsset, segment: SubtitleSegment) -> list[Image.Image]:
        """渲染单条字幕的全部帧"""
        # 加载背景图
        bg = Image.open(asset.image_path).convert("RGB")
        bg = self._resize_to_fill(bg, self.OUTPUT_SIZE)

        # 应用暗色遮罩
        bg = self._apply_dark_overlay(bg, alpha=80)

        # 计算帧数
        frame_count = max(1, int(segment.duration * self.FPS))

        frames: list[Image.Image] = []
        for _ in range(frame_count):
            frame = bg.copy()
            # 绘制字幕
            frame = self._draw_subtitle(frame, segment.text)
            # 绘制水印
            frame = self._draw_watermark(frame)
            frames.append(frame)

        return frames

    def _resize_to_fill(self, image: Image.Image, target: tuple[int, int]) -> Image.Image:
        """缩放裁剪图片到目标尺寸（cover 模式）"""
        image = image.convert("RGB")
        # 计算缩放比例
        ratio = max(target[0] / image.width, target[1] / image.height)
        new_size = (int(image.width * ratio), int(image.height * ratio))
        image = image.resize(new_size, Image.LANCZOS)
        # 居中裁剪
        left = (image.width - target[0]) // 2
        top = (image.height - target[1]) // 2
        return image.crop((left, top, left + target[0], top + target[1]))

    def _apply_dark_overlay(self, image: Image.Image, alpha: int = 80) -> Image.Image:
        """叠加半透明暗色遮罩，提高文字可读性"""
        overlay = Image.new("RGBA", image.size, (0, 0, 0, alpha))
        image = image.convert("RGBA")
        image = Image.alpha_composite(image, overlay)
        return image.convert("RGB")

    def _draw_subtitle(self, frame: Image.Image, text: str) -> Image.Image:
        """在画面底部绘制字幕（白字 + 半透明黑底）"""
        draw = ImageDraw.Draw(frame, "RGBA")
        font = self._font_subtitle or ImageFont.load_default()

        # 先测量文字尺寸
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        # 字幕区域居中
        x = (self.OUTPUT_SIZE[0] - text_w) // 2
        y = self.SUBTITLE_BOX[1] + (self.SUBTITLE_BOX[3] - self.SUBTITLE_BOX[1] - text_h) // 2

        # 半透明黑底
        padding = 20
        draw.rectangle(
            [x - padding, y - padding, x + text_w + padding, y + text_h + padding],
            fill=(0, 0, 0, 140),
        )

        # 白色文字
        draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))

        return frame

    def _draw_watermark(self, frame: Image.Image) -> Image.Image:
        """在右上角绘制 AI 生成标识"""
        draw = ImageDraw.Draw(frame, "RGBA")
        font = self._font_watermark or ImageFont.load_default()

        text = self.WATERMARK_TEXT
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        # 水印宽度 >= 画面宽度 5% (96px)
        min_w = int(self.OUTPUT_SIZE[0] * 0.05)
        if text_w < min_w:
            scale = min_w / text_w
            new_size = int(font.size * scale)
            try:
                font = ImageFont.truetype(font.path, new_size)
                bbox = draw.textbbox((0, 0), text, font=font)
                text_w = bbox[2] - bbox[0]
                text_h = bbox[3] - bbox[1]
            except Exception:
                pass

        x = self.OUTPUT_SIZE[0] - text_w - self.WATERMARK_MARGIN[0]
        y = self.WATERMARK_MARGIN[1]

        # 半透明黑底衬
        padding = 6
        draw.rectangle(
            [x - padding, y - padding, x + text_w + padding, y + text_h + padding],
            fill=(0, 0, 0, 100),
        )
        # 白色水印，透明度根据配置（严格 ≤70%）
        alpha = int(255 * self._watermark_opacity)
        draw.text((x, y), text, font=font, fill=(255, 255, 255, alpha))

        return frame
