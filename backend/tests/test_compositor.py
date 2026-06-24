import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from PIL import Image
from app.video.frame_renderer import FrameSequence
from app.video.bgm import BGMAsset
from app.video.compositor import Compositor


class TestCompositor:
    """测试 Compositor"""

    @pytest.fixture
    def frame_sequences(self) -> list[FrameSequence]:
        frames = [[Image.new("RGB", (1920, 1080), (i * 50, 100, 200)) for _ in range(30)] for i in range(2)]
        return [
            FrameSequence(segment_index=0, frames=frames[0], fps=30),
            FrameSequence(segment_index=1, frames=frames[1], fps=30),
        ]

    @pytest.fixture
    def tts_paths(self, tmp_path: Path) -> list[Path]:
        paths = []
        for i in range(2):
            p = tmp_path / f"tts_{i}.mp3"
            p.write_text("fake audio")
            paths.append(p)
        return paths

    @pytest.fixture
    def bgm_asset(self, tmp_path: Path) -> BGMAsset:
        p = tmp_path / "bgm.mp3"
        p.write_text("fake bgm")
        return BGMAsset(path=p, volume=0.35)

    @pytest.mark.asyncio
    async def test_compose_success(
        self,
        frame_sequences: list[FrameSequence],
        tts_paths: list[Path],
        bgm_asset: BGMAsset,
        output_dir: Path,
    ):
        compositor = Compositor()
        output_path = output_dir / "output.mp4"

        with (
            patch("app.video.compositor.ImageSequenceClip") as MockClip,
            patch("app.video.compositor.AudioFileClip") as MockAudio,
            patch("app.video.compositor.concatenate_audioclips") as mock_concat,
            patch("app.video.compositor.CompositeAudioClip") as MockComposite,
        ):
            mock_clip = MagicMock()
            MockClip.return_value = mock_clip
            mock_clip.with_duration.return_value = mock_clip
            mock_clip.with_audio.return_value = mock_clip
            mock_clip.write_videofile = MagicMock()

            mock_audio = MagicMock()
            MockAudio.return_value = mock_audio
            mock_audio.with_duration.return_value = mock_audio

            mock_concat.return_value = mock_audio
            MockComposite.return_value = mock_audio

            result = await compositor.compose(
                frame_sequences=frame_sequences,
                tts_audio_paths=tts_paths,
                bgm=bgm_asset,
                output_path=output_path,
            )

        assert result == output_path
        mock_clip.write_videofile.assert_called_once()

    @pytest.mark.asyncio
    async def test_compose_empty_frame_sequences(
        self,
        tts_paths: list[Path],
        bgm_asset: BGMAsset,
        output_dir: Path,
    ):
        compositor = Compositor()
        with pytest.raises(ValueError, match="No frame sequences to compose"):
            await compositor.compose(
                frame_sequences=[],
                tts_audio_paths=tts_paths,
                bgm=bgm_asset,
                output_path=output_dir / "output.mp4",
            )

    def test_calculate_total_duration(self, frame_sequences: list[FrameSequence]):
        compositor = Compositor()
        # 30帧 at 30fps = 1秒 per segment, 2 segments = 2秒
        duration = compositor._calculate_total_duration(frame_sequences)
        assert duration == 2.0
