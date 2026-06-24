import random
from dataclasses import dataclass
from pathlib import Path


@dataclass
class BGMAsset:
    path: Path
    volume: float


class BGMEngine:
    """背景音乐引擎"""

    # 支持的音频格式
    SUPPORTED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg"}

    def __init__(self, music_dir: Path, volume: float = 0.35):
        self._music_dir = music_dir
        # BGM 音量不超过人声的 60%
        self._volume = min(volume, 0.6)

    def select(self, category: str = "general") -> BGMAsset:
        """从指定类别中随机选择一首BGM"""
        category_dir = self._music_dir / category
        if not category_dir.exists():
            category_dir = self._music_dir

        music_files = [
            f for f in category_dir.iterdir()
            if f.is_file() and f.suffix in self.SUPPORTED_EXTENSIONS
        ]
        if not music_files:
            # 尝试从根目录找
            music_files = [
                f for f in self._music_dir.iterdir()
                if f.is_file() and f.suffix in self.SUPPORTED_EXTENSIONS
            ]
        if not music_files:
            raise FileNotFoundError(f"No music files found in {self._music_dir}")

        chosen = random.choice(music_files)
        return BGMAsset(path=chosen, volume=self._volume)

    def adjust_volume(self, audio_path: Path, target_volume: float) -> Path:
        """调整音频文件音量，返回新文件路径"""
        target_volume = min(target_volume, 0.6)
        from moviepy.audio.io.AudioFileClip import AudioFileClip

        output_path = audio_path.parent / f"vol_{audio_path.stem}{audio_path.suffix}"

        with AudioFileClip(str(audio_path)) as clip:
            ratio = target_volume / self._volume if self._volume > 0 else 1.0
            adjusted = clip.volumex(ratio)
            adjusted.write_audiofile(str(output_path), logger=None)
            adjusted.close()

        return output_path
