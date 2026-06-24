import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock, PropertyMock
from app.video.bgm import BGMEngine, BGMAsset


class TestBGMEngine:
    """测试 BGMEngine"""

    def test_select_returns_bgm_asset_empty_dir(self, tmp_path: Path):
        """验证空目录时抛出异常"""
        music_dir = tmp_path / "music"
        music_dir.mkdir()
        engine = BGMEngine(music_dir=music_dir)
        with pytest.raises(FileNotFoundError, match="No music files found"):
            engine.select()

    def test_select_returns_random_file(self, tmp_path: Path):
        """验证从音乐目录随机选曲"""
        music_dir = tmp_path / "music"
        music_dir.mkdir()
        # 创建几个假的音乐文件
        for name in ["bgm1.mp3", "bgm2.mp3", "bgm3.mp3"]:
            (music_dir / name).write_text("fake audio")

        engine = BGMEngine(music_dir=music_dir)
        asset = engine.select()
        assert isinstance(asset, BGMAsset)
        assert asset.path.parent == music_dir
        assert asset.path.suffix in [".mp3"]
        assert asset.volume == 0.35  # 默认音量

    def test_select_different_category(self, tmp_path: Path):
        """验证按类别选择（不同子目录）"""
        music_dir = tmp_path / "music"
        general_dir = music_dir / "general"
        general_dir.mkdir(parents=True)
        (general_dir / "bgm.mp3").write_text("fake")

        engine = BGMEngine(music_dir=music_dir)
        asset = engine.select(category="general")
        assert asset.path.parent == general_dir

    def test_bgm_asset_dataclass(self):
        asset = BGMAsset(path=Path("/test/bgm.mp3"), volume=0.35)
        assert asset.volume == 0.35
        assert str(asset.path) == "/test/bgm.mp3"

    def test_default_volume_60_percent_rule(self, tmp_path: Path):
        """验证默认音量不超过 0.6（≤60% 规则）"""
        music_dir = tmp_path / "music"
        music_dir.mkdir()
        (music_dir / "bgm.mp3").write_text("fake")

        engine = BGMEngine(music_dir=music_dir, volume=0.35)
        assert engine._volume <= 0.6
        assert engine._volume == 0.35

        engine_high = BGMEngine(music_dir=music_dir, volume=0.8)
        assert engine_high._volume == 0.6  # 被 clamp 到 0.6

    def test_adjust_volume(self, tmp_path: Path):
        """验证音量调整方法返回新文件路径"""
        music_dir = tmp_path / "music"
        music_dir.mkdir()
        source = music_dir / "source.mp3"
        source.write_text("fake audio data")

        engine = BGMEngine(music_dir=music_dir)

        # 由于没有真实音频文件，这里测试路径生成逻辑
        with patch("moviepy.audio.io.AudioFileClip.AudioFileClip") as MockClip:
            mock_clip_instance = MagicMock()
            mock_clip_instance_ctx = MagicMock()
            mock_clip_instance_ctx.__enter__.return_value = mock_clip_instance_ctx
            MockClip.return_value = mock_clip_instance_ctx
            mock_clip_instance_ctx.volumex.return_value = mock_clip_instance_ctx
            mock_clip_instance_ctx.write_audiofile = MagicMock()

            result = engine.adjust_volume(source, 0.5)
            assert result is not None
            assert result != source
            mock_clip_instance_ctx.volumex.assert_called_once_with(0.5 / engine._volume)
