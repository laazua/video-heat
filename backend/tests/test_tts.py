import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from app.video.tts import TTSProvider, create_tts_provider
from app.video.tts.edge_provider import EdgeTTSProvider


class TestTTSProvider:
    """测试 TTSProvider 抽象接口"""

    def test_cannot_instantiate_abstract(self):
        """验证抽象类不能直接实例化"""
        with pytest.raises(TypeError):
            TTSProvider()  # type: ignore

    def test_estimate_cost_default(self):
        """验证 estimate_cost 默认返回 0"""
        provider = EdgeTTSProvider()
        assert provider.estimate_cost("测试文本") == 0.0

    def test_supported_languages_edge(self):
        provider = EdgeTTSProvider()
        langs = provider.supported_languages()
        assert "zh-CN" in langs
        assert "en-US" in langs


class TestEdgeTTSProvider:
    """测试 EdgeTTSProvider"""

    @pytest.mark.asyncio
    async def test_generate_success(self, output_dir: Path):
        """验证 generate 调用 edge_tts 并写入文件"""
        text = "这是一段测试文本"
        output_path = output_dir / "test.mp3"

        with patch("edge_tts.Communicate") as mock_comm:
            mock_instance = AsyncMock()
            mock_comm.return_value = mock_instance

            provider = EdgeTTSProvider()
            result = await provider.generate(text, output_path)

            # 验证调用参数
            mock_comm.assert_called_once_with(text, "zh-CN-XiaoxiaoNeural")
            mock_instance.save.assert_called_once_with(str(output_path))
            assert result == output_path

    @pytest.mark.asyncio
    async def test_generate_with_custom_voice(self, output_dir: Path):
        """验证自定义 voice 参数生效"""
        output_path = output_dir / "test.mp3"

        with patch("edge_tts.Communicate") as mock_comm:
            mock_instance = AsyncMock()
            mock_comm.return_value = mock_instance

            provider = EdgeTTSProvider(voice="zh-CN-YunxiNeural")
            await provider.generate("测试", output_path)

            mock_comm.assert_called_once_with("测试", "zh-CN-YunxiNeural")

    @pytest.mark.asyncio
    async def test_generate_empty_text(self, output_dir: Path):
        """验证空文本"""
        output_path = output_dir / "empty.mp3"

        with patch("edge_tts.Communicate") as mock_comm:
            mock_instance = AsyncMock()
            mock_comm.return_value = mock_instance

            provider = EdgeTTSProvider()
            await provider.generate("", output_path)
            mock_comm.assert_called_once_with("", "zh-CN-XiaoxiaoNeural")


class TestCreateTTSProvider:
    """测试工厂函数"""

    def test_create_edge_provider(self):
        provider = create_tts_provider({"tts_provider": "edge"})
        assert isinstance(provider, EdgeTTSProvider)

    def test_create_edge_with_voice(self):
        provider = create_tts_provider({
            "tts_provider": "edge",
            "edge_voice": "zh-CN-YunxiNeural",
        })
        assert provider._EdgeTTSProvider__voice == "zh-CN-YunxiNeural"

    def test_default_provider_is_edge(self):
        provider = create_tts_provider({})
        assert isinstance(provider, EdgeTTSProvider)

    def test_unknown_provider_raises(self):
        with pytest.raises(ValueError, match="Unknown TTS provider"):
            create_tts_provider({"tts_provider": "unknown"})
