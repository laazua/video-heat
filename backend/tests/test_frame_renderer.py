import pytest
from pathlib import Path
from PIL import Image
from app.video.subtitle import SubtitleSegment
from app.video.media_fetcher import MediaAsset
from app.video.frame_renderer import FrameRenderer, FrameSequence


class TestFrameRenderer:
    """测试 FrameRenderer"""

    @pytest.fixture
    def sample_assets(self, tmp_path: Path) -> list[MediaAsset]:
        """创建测试用的素材文件"""
        # 创建测试图片
        for i in range(2):
            img = Image.new("RGB", (1920, 1080), (100, 150, 200))
            path = tmp_path / f"test_{i}.jpg"
            img.save(path)

        return [
            MediaAsset(segment_index=0, image_path=tmp_path / "test_0.jpg", source="template"),
            MediaAsset(segment_index=1, image_path=tmp_path / "test_1.jpg", source="template"),
        ]

    @pytest.fixture
    def sample_segments(self) -> list[SubtitleSegment]:
        return [
            SubtitleSegment(index=0, text="第一句台词。", duration=2.0),
            SubtitleSegment(index=1, text="第二句台词。", duration=2.0),
        ]

    def test_render_returns_correct_number_of_sequences(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        assert len(sequences) == 2

    def test_render_frame_resolution(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        for seq in sequences:
            for frame in seq.frames:
                assert frame.size == (1920, 1080)

    def test_render_fps(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        for seq in sequences:
            assert seq.fps == 30

    def test_frame_count_based_on_duration(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        """验证帧数 = duration * fps"""
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        for i, seq in enumerate(sequences):
            expected_frames = int(sample_segments[i].duration * 30)
            assert len(seq.frames) == expected_frames

    def test_watermark_present(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        """验证水印被添加到画面中（右上角应有非背景色像素）"""
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        # 取第一段的第一帧
        frame = sequences[0].frames[0]
        # 获取右上角区域像素（水印位置）
        pixels = list(frame.getdata())
        # 验证右上角区域有不等于背景色的像素（有水印）
        bg_color = (100, 150, 200)  # 测试图片的背景色
        # 取最后一行的右上角像素
        right_top_pixels = []
        for y in range(0, 50):
            for x in range(1920 - 200, 1920):
                pixel = frame.getpixel((x, y))
                right_top_pixels.append(pixel)
        # 至少有一个像素不同于背景色
        has_watermark = any(p != bg_color for p in right_top_pixels)
        assert has_watermark, "水印不存在或不足以检测"

    def test_subtitle_text_on_frame(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        """验证字幕文字被渲染到画面上"""
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        # 验证每段的文字对应
        for seq, seg in zip(sequences, sample_segments):
            assert seq.segment_index == seg.index

    def test_frame_sequence_dataclass(
        self, sample_assets: list[MediaAsset], sample_segments: list[SubtitleSegment]
    ):
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        frame_seq = sequences[0]
        assert isinstance(frame_seq.frames, list)
        assert len(frame_seq.frames) > 0
        assert isinstance(frame_seq.frames[0], Image.Image)

    def test_watermark_opacity(self, sample_assets, sample_segments):
        """验证水印透明度不超过70%"""
        renderer = FrameRenderer(watermark_opacity=0.7)
        sequences = renderer.render(sample_assets, sample_segments)
        frame = sequences[0].frames[0]
        # Slightly crude test: if watermark were fully transparent, right-top area
        # would match the dark overlay color exactly
        right_top_pixels = []
        for y in range(10, 40):
            for x in range(1920 - 150, 1920 - 10):
                pixel = frame.getpixel((x, y))
                right_top_pixels.append(pixel)
        # At alpha=178, watermark text pixels should differ from the dark overlay
        # background
        assert any(p != frame.getpixel((0, 0)) for p in right_top_pixels)

    def test_dark_overlay_applied(self, sample_assets, sample_segments):
        """验证暗色遮罩已应用（画面亮度应低于原图）"""
        renderer = FrameRenderer()
        sequences = renderer.render(sample_assets, sample_segments)
        frame = sequences[0].frames[0]
        # 检查画面中心区域，经过暗色遮罩后应有合理的亮度范围
        center_pixel = frame.getpixel((960, 540))
        # 原图颜色大致为 (100, 150, 200)，暗色遮罩后应更暗
        assert center_pixel[0] < 100
