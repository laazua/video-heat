import re
from dataclasses import dataclass


@dataclass
class SubtitleSegment:
    index: int
    text: str
    duration: float  # 估算朗读时长（秒）


class SubtitleParser:
    """脚本文本 → 字幕片段列表"""

    # 每字朗读时长（秒）
    CHAR_DURATION = 0.25
    # 句尾停顿（秒）
    PAUSE_DURATION = 0.3
    # 分割标点
    SPLIT_PATTERN = r'(?<=[。！？；.!?;])'

    def parse(self, script: str) -> list[SubtitleSegment]:
        """解析脚本文本为字幕片段列表"""
        if not script or not script.strip():
            return []

        # 去除标点前后的多余空格，确保分割结果干净
        cleaned = re.sub(r'\s+([。！？；.!?;])', r'\1', script.strip())
        raw_segments = re.split(self.SPLIT_PATTERN, cleaned)
        segments: list[SubtitleSegment] = []
        index = 0

        for raw in raw_segments:
            text = raw.strip()
            if not text:
                continue
            duration = len(text) * self.CHAR_DURATION + self.PAUSE_DURATION
            segments.append(SubtitleSegment(
                index=index,
                text=text,
                duration=round(duration, 2),
            ))
            index += 1

        return segments
