"""Hotspot data models."""

from dataclasses import dataclass


@dataclass
class Hotspot:
    """Represents a trending topic / hotspot.

    Attributes:
        title: 热点标题
        hot_value: 话题热度值（抖音官方热度单位）
        growth_rate: 1小时内热度增长率（倍数，如 2.5 = 250%）
        duration: 在榜时长（小时）
        tags: 话题标签列表
        source: 数据来源（如 "抖音"）
    """

    title: str
    hot_value: int
    growth_rate: float
    duration: float
    tags: list[str]
    source: str
