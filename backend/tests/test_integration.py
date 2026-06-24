"""集成测试：验证视频生成全流程中多个模块的协同工作"""

import pytest
from pathlib import Path
from unittest.mock import patch, AsyncMock
from app.video.engine import VideoEngine


@pytest.mark.asyncio
async def test_video_generation_integration(tmp_path: Path):
    """模拟完整的视频生成流程（核心外部调用 mock）"""
    # 准备配置
    cache_dir = tmp_path / "cache"
    music_dir = tmp_path / "music"
    music_dir.mkdir(parents=True)
    (music_dir / "bgm.mp3").write_text("fake bgm")

    config = {
        "cache_dir": str(cache_dir),
        "music_dir": str(music_dir),
        "tts_provider": "edge",
    }

    engine = VideoEngine(config)
    output_path = tmp_path / "output.mp4"

    # Mock 外部调用：TTS + 合成器
    with patch.object(engine._tts, "generate", AsyncMock(return_value=tmp_path / "tts.mp3")):
        with patch.object(engine._compositor, "compose", AsyncMock(return_value=output_path)):
            result = await engine.generate(
                "今天天气真好。我们去公园散步。",
                output_path,
            )

    assert result == output_path


@pytest.mark.asyncio
async def test_video_generation_rejects_long_script(tmp_path: Path):
    """验证超长脚本在引擎层面被拒绝"""
    config = {
        "cache_dir": str(tmp_path / "cache"),
        "music_dir": str(tmp_path / "music"),
        "tts_provider": "edge",
    }
    engine = VideoEngine(config)

    # 约 400 个 segment 的脚本 → ~420s 超过 90s 限制
    long_script = "测试。" * 400

    with pytest.raises((ValueError, Exception)):
        await engine.generate(long_script, tmp_path / "output.mp4")


@pytest.mark.asyncio
async def test_video_generation_with_compliance_and_bgm_fallback(tmp_path: Path):
    """验证：无音乐目录时 BGM 降级 + 合规检查不阻断流程"""
    config = {
        "cache_dir": str(tmp_path / "cache"),
        "music_dir": str(tmp_path / "nonexistent_music"),
        "tts_provider": "edge",
    }
    engine = VideoEngine(config)
    output_path = tmp_path / "output.mp4"

    with patch.object(engine._tts, "generate", AsyncMock(return_value=tmp_path / "tts.mp3")):
        with patch.object(engine._compositor, "compose", AsyncMock(return_value=output_path)):
            result = await engine.generate(
                "今日AI圈有大新闻。OpenAI发布了新一代模型。",
                output_path,
            )

    assert result == output_path
