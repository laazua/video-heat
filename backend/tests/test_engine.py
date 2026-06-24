import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock, PropertyMock
from app.video.engine import VideoEngine


class TestVideoEngine:
    """测试 VideoEngine 编排器"""

    @pytest.fixture
    def engine_config(self, tmp_path: Path) -> dict:
        return {
            "tts_provider": "edge",
            "edge_voice": "zh-CN-XiaoxiaoNeural",
            "cache_dir": str(tmp_path / "cache"),
            "music_dir": str(tmp_path / "music"),
        }

    @pytest.mark.asyncio
    async def test_generate_success(
        self, engine_config: dict, output_dir: Path
    ):
        """验证完整生成流程"""
        # 创建音乐目录
        music_dir = Path(engine_config["music_dir"])
        music_dir.mkdir(parents=True, exist_ok=True)
        (music_dir / "bgm.mp3").write_text("fake")

        engine = VideoEngine(engine_config)

        # ~18s estimated duration (每字0.25s + 句尾0.3s)
        script = "今天天气真好。我们去公园散步。然后我们一起看电影。晚上回家做饭吃。周末计划去旅行。今天过得真开心。明天还要出去玩。后天准备去爬山。下周想去海边度假。"

        # Mock 所有子模块
        with patch.object(engine, "_tts") as mock_tts:
            mock_tts.generate = AsyncMock(return_value=output_dir / "tts.mp3")

            with patch.object(engine, "_media_fetcher") as mock_fetcher:
                mock_fetcher.fetch = AsyncMock(return_value=[])

                with patch.object(engine, "_compositor") as mock_compositor:
                    mock_compositor.compose = AsyncMock(return_value=output_dir / "final.mp4")

                    result = await engine.generate(script, output_dir / "final.mp4")

        assert result == output_dir / "final.mp4"

    @pytest.mark.asyncio
    async def test_generate_duration_limit(self, engine_config: dict, output_dir: Path):
        """验证超过 90s 的脚本被拒绝"""
        engine = VideoEngine(engine_config)
        # 模拟超长脚本（每字0.25s，91s需要约364字）
        long_script = "字。" * 365

        with pytest.raises(ValueError, match="exceeds maximum duration"):
            await engine.generate(long_script, output_dir / "final.mp4")

    @pytest.mark.asyncio
    async def test_generate_min_duration_limit(self, engine_config: dict, output_dir: Path):
        """验证低于 15s 的脚本被拒绝"""
        engine = VideoEngine(engine_config)
        short_script = "hi"

        with pytest.raises(ValueError, match="below minimum duration"):
            await engine.generate(short_script, output_dir / "final.mp4")

    @pytest.mark.asyncio
    async def test_engine_initializes_modules(self, engine_config: dict):
        """验证引擎正确初始化所有子模块"""
        engine = VideoEngine(engine_config)
        assert engine._subtitle_parser is not None
        assert engine._media_fetcher is not None
        assert engine._frame_renderer is not None
        assert engine._tts is not None
        assert engine._bgm is not None
        assert engine._compositor is not None
        assert engine._compliance_checker is not None

    def test_engine_config_defaults(self, tmp_path: Path):
        """验证默认配置"""
        config = {"cache_dir": str(tmp_path / "c"), "music_dir": str(tmp_path / "m")}
        engine = VideoEngine(config)
        # TTS 默认 edge
        from app.video.tts.edge_provider import EdgeTTSProvider
        assert isinstance(engine._tts, EdgeTTSProvider)
