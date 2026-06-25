import asyncio
import hashlib
import logging
import time
from pathlib import Path

from app.video.subtitle import SubtitleParser
from app.video.media_fetcher import MediaFetcher
from app.video.frame_renderer import FrameRenderer
from app.video.tts import create_tts_provider, TTSProvider
from app.video.bgm import BGMEngine, BGMAsset
from app.video.compositor import Compositor
from app.video.compliance import ComplianceChecker

logger = logging.getLogger(__name__)


class VideoEngine:
    """视频生成引擎编排器：协调所有子模块完成视频生成"""

    # 视频时长上限（秒）
    MAX_DURATION = 90

    def __init__(self, config: dict):
        self._config = config
        cache_dir = Path(config.get("cache_dir", "./cache"))
        music_dir = Path(config.get("music_dir", "./music"))

        # 模块初始化
        self._subtitle_parser = SubtitleParser()
        self._media_fetcher = MediaFetcher(
            cache_dir=cache_dir / "images",
            unsplash_key=config.get("unsplash_key", ""),
        )
        self._frame_renderer = FrameRenderer()
        self._tts: TTSProvider = create_tts_provider(config)
        self._bgm = BGMEngine(music_dir=music_dir)
        self._compositor = Compositor()
        self._compliance_checker = ComplianceChecker()

    async def generate(self, script: str, output_path: Path) -> Path:
        """执行完整视频生成流程"""
        start_time = time.time()
        input_hash = hashlib.md5(script.encode()).hexdigest()[:16]

        try:
            # Step 1: 字幕解析
            logger.info("Parsing subtitles...")
            segments = self._subtitle_parser.parse(script)
            total_duration = sum(s.duration for s in segments)
            if total_duration > self.MAX_DURATION:
                raise ValueError(
                    f"Estimated duration {total_duration:.1f}s exceeds maximum duration "
                    f"{self.MAX_DURATION}s"
                )
            if total_duration < 15:
                raise ValueError(
                    f"Estimated duration {total_duration:.1f}s is below minimum duration of 15s"
                )

            # Step 2: 素材获取
            logger.info("Fetching media assets...")
            assets = await self._media_fetcher.fetch(segments)

            # Step 3: 画面渲染
            logger.info("Rendering frames...")
            frame_sequences = self._frame_renderer.render(assets, segments)

            # Step 4: TTS 配音
            logger.info("Generating TTS audio...")
            tts_dir = output_path.parent / "tts_cache"
            tts_dir.mkdir(parents=True, exist_ok=True)
            tts_paths: list[Path] = []
            for seg in segments:
                # 同名文本缓存
                tts_hash = hashlib.md5(seg.text.encode()).hexdigest()[:16]
                tts_path = tts_dir / f"tts_{seg.index}_{tts_hash}.mp3"
                if not tts_path.exists():
                    await self._tts_with_retry(seg.text, tts_path)
                tts_paths.append(tts_path)

            # Step 5: 背景音乐
            logger.info("Selecting background music...")
            try:
                bgm = self._bgm.select()
            except FileNotFoundError:
                bgm = BGMAsset(path=Path("/dev/null/nonexistent"), volume=0.0)

            # Step 6: 合成
            logger.info("Composing final video...")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            result = await self._compositor.compose(
                frame_sequences=frame_sequences,
                tts_audio_paths=tts_paths,
                bgm=bgm,
                output_path=output_path,
            )

            # Step 7: 合规检查
            check_result = self._compliance_checker.check(video_path=result)

            if not check_result.passed:
                logger.warning(f"Compliance check failed: {check_result.issues}")

            duration = time.time() - start_time
            logger.info(f"Video generated: {result} ({duration:.1f}s)")

            return result

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Video generation failed: {e}")
            raise

    async def _tts_with_retry(self, text: str, output_path: Path) -> Path:
        """TTS 生成带指数退避重试（1s, 2s, 4s, 8s，最多4次）"""
        last_exception = None
        for attempt in range(4):
            try:
                return await self._tts.generate(text, output_path)
            except Exception as e:
                last_exception = e
                if attempt < 3:
                    wait = 2 ** attempt  # 1, 2, 4
                    logger.warning(
                        "TTS attempt %d failed, retrying in %ds: %s",
                        attempt + 1, wait, e,
                    )
                    await asyncio.sleep(wait)
        raise last_exception
