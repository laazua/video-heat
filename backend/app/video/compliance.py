import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
import json


@dataclass
class ComplianceResult:
    passed: bool
    issues: list[str] = field(default_factory=list)
    checks: dict[str, bool] = field(default_factory=dict)


class ComplianceChecker:
    """发布前合规检查器"""

    MAX_DURATION = 90  # 秒
    MIN_DURATION = 15  # 秒
    EXPECTED_WIDTH = 1920
    EXPECTED_HEIGHT = 1080

    def check(self, video_path: Path) -> ComplianceResult:
        """执行所有合规检查"""
        issues: list[str] = []
        checks: dict[str, bool] = {}

        # 检查时长
        duration_ok = self._check_duration(video_path)
        checks["duration"] = duration_ok
        if not duration_ok:
            issues.append(f"Video duration outside allowed range ({self.MIN_DURATION}s-{self.MAX_DURATION}s)")

        # 检查分辨率
        resolution_ok = self._check_resolution(video_path)
        checks["resolution"] = resolution_ok
        if not resolution_ok:
            issues.append(f"Resolution is not {self.EXPECTED_WIDTH}x{self.EXPECTED_HEIGHT}")

        # 检查水印（基于FFmpeg关键帧采样）
        watermark_ok = self._check_watermark(video_path)
        checks["watermark"] = watermark_ok
        if not watermark_ok:
            issues.append("AI watermark not detected in video frames")

        return ComplianceResult(
            passed=len(issues) == 0,
            issues=issues,
            checks=checks,
        )

    def _check_duration(self, video_path: Path) -> bool:
        """用 ffprobe 检查视频时长是否在允许范围内"""
        if not video_path.exists():
            return False
        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "csv=p=0",
                    str(video_path),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return False
            duration = float(result.stdout.strip())
            return self.MIN_DURATION <= duration <= self.MAX_DURATION
        except Exception:
            return False

    def _check_resolution(self, video_path: Path) -> bool:
        """用 ffprobe 检查分辨率"""
        if not video_path.exists():
            return False
        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-select_streams", "v:0",
                    "-show_entries", "stream=width,height",
                    "-of", "json",
                    str(video_path),
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                return False
            data = json.loads(result.stdout)
            streams = data.get("streams", [])
            if not streams:
                return False
            width = streams[0].get("width", 0)
            height = streams[0].get("height", 0)
            return width == self.EXPECTED_WIDTH and height == self.EXPECTED_HEIGHT
        except Exception:
            return False

    def _check_watermark(self, video_path: Path) -> bool:
        """通过FFmpeg提取关键帧检查水印是否存在"""
        if not video_path.exists():
            return False
        thumb_path = None
        try:
            # 提取视频第1秒帧作为水印检查样本
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                thumb_path = Path(f.name)

            result = subprocess.run(
                [
                    "ffmpeg", "-ss", "00:00:01",
                    "-i", str(video_path),
                    "-vframes", "1",
                    str(thumb_path),
                    "-y",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                return False

            # 检查图片右上角是否有非黑像素（水印）
            from PIL import Image
            img = Image.open(thumb_path)
            # 采样右上角 200x50 区域
            sample = img.crop((img.width - 200, 0, img.width, 50))
            pixels = list(sample.getdata())
            # 如果有鲜艳的像素（非纯黑），认为有水印
            has_content = any(sum(p[:3]) > 100 for p in pixels)
            return has_content

        except Exception:
            return False
        finally:
            if thumb_path is not None:
                thumb_path.unlink(missing_ok=True)
