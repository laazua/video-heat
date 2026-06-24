from pathlib import Path
import logging

import numpy as np
from moviepy import ImageSequenceClip, AudioFileClip, concatenate_audioclips, CompositeAudioClip

from app.video.frame_renderer import FrameSequence
from app.video.bgm import BGMAsset

logger = logging.getLogger(__name__)


class Compositor:
    """视频合成器：将帧序列、配音、背景音乐合成为最终视频"""

    CODEC = "libx264"
    BITRATE = "5000k"
    AUDIO_CODEC = "aac"

    async def compose(
        self,
        frame_sequences: list[FrameSequence],
        tts_audio_paths: list[Path],
        bgm: BGMAsset,
        output_path: Path,
    ) -> Path:
        """合成最终视频

        Args:
            frame_sequences: 画面帧序列列表
            tts_audio_paths: TTS配音音频文件路径列表
            bgm: 背景音乐资产
            output_path: 输出视频文件路径

        Returns:
            输出文件路径

        Raises:
            ValueError: frame_sequences 为空时
        """
        if not frame_sequences:
            raise ValueError("No frame sequences to compose")

        # 1. 拼接所有帧为完整列表并转为 numpy 数组
        all_frames_np: list[np.ndarray] = []
        for seq in frame_sequences:
            for frame in seq.frames:
                all_frames_np.append(np.array(frame))

        fps = frame_sequences[0].fps

        # 2. 创建视频剪辑
        video_clip = ImageSequenceClip(sequence=all_frames_np, fps=fps)

        # 3. 初始化音频容器
        tts_clips: list[AudioFileClip] = []
        bgm_clip: AudioFileClip | None = None

        try:
            # 4. 加载 TTS 配音片段
            for audio_path in tts_audio_paths:
                if audio_path.exists():
                    clip = AudioFileClip(str(audio_path))
                    tts_clips.append(clip)
                else:
                    logger.warning("TTS audio file not found: %s", audio_path)

            # 5. 加载背景音乐
            if bgm.path.exists():
                bgm_clip = AudioFileClip(str(bgm.path))
                bgm_clip = bgm_clip.with_duration(video_clip.duration)
                bgm_clip = bgm_clip.volumex(bgm.volume)
            else:
                logger.warning("BGM file not found: %s, skipping background music", bgm.path)

            # 6. 混合音频
            if tts_clips and bgm_clip:
                tts_audio = concatenate_audioclips(tts_clips)
                final_audio = CompositeAudioClip([tts_audio, bgm_clip])
                video_clip = video_clip.with_audio(final_audio)
            elif tts_clips:
                tts_audio = concatenate_audioclips(tts_clips)
                video_clip = video_clip.with_audio(tts_audio)
            elif bgm_clip:
                video_clip = video_clip.with_audio(bgm_clip)

            # 7. 写入文件
            video_clip.write_videofile(
                str(output_path),
                codec=self.CODEC,
                bitrate=self.BITRATE,
                audio_codec=self.AUDIO_CODEC,
                fps=fps,
                logger=None,
            )
        finally:
            # 8. 清理资源
            video_clip.close()
            for clip in tts_clips:
                clip.close()
            if bgm_clip is not None:
                bgm_clip.close()

        return output_path

    def _calculate_total_duration(self, frame_sequences: list[FrameSequence]) -> float:
        """计算总时长（秒）"""
        if not frame_sequences:
            return 0.0
        total_frames = sum(len(seq.frames) for seq in frame_sequences)
        return total_frames / frame_sequences[0].fps
