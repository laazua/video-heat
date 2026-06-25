"""Mock hotspot provider returning 20 hardcoded items."""

from app.hotspot.models import Hotspot
from app.hotspot.providers import HotspotProvider


class MockProvider(HotspotProvider):
    """Provider that returns a fixed set of 20 hotspot items for testing.

    Contains a mix of high-score (AI/tech), medium-score, low-score,
    and blacklist-tagged items with realistic data ranges.
    """

    _DATA: list[Hotspot] = [
        # ── High-score items (5) — AI/tech, score > 80 ──
        Hotspot(
            title="AI大模型突破创新",
            hot_value=1_800_000,
            growth_rate=450,
            duration=8.0,
            tags=["科技", "AI", "大模型"],
            source="抖音",
        ),
        Hotspot(
            title="量子计算取得新进展",
            hot_value=1_500_000,
            growth_rate=380,
            duration=10.0,
            tags=["科技", "量子"],
            source="抖音",
        ),
        Hotspot(
            title="无人驾驶出租车落地",
            hot_value=1_200_000,
            growth_rate=320,
            duration=6.0,
            tags=["科技", "AI", "汽车"],
            source="抖音",
        ),
        Hotspot(
            title="国产芯片量产突破",
            hot_value=1_000_000,
            growth_rate=280,
            duration=12.0,
            tags=["科技", "芯片", "5G"],
            source="抖音",
        ),
        Hotspot(
            title="AI绘画大赛火爆全网",
            hot_value=900_000,
            growth_rate=350,
            duration=7.0,
            tags=["科技", "AI", "艺术"],
            source="抖音",
        ),
        # ── Medium-score items (8) — score 60-80 ──
        Hotspot(
            title="国庆档电影票房预测",
            hot_value=600_000,
            growth_rate=150,
            duration=5.0,
            tags=["影视", "娱乐"],
            source="抖音",
        ),
        Hotspot(
            title="世界杯预选赛战况",
            hot_value=550_000,
            growth_rate=180,
            duration=4.0,
            tags=["体育", "足球"],
            source="抖音",
        ),
        Hotspot(
            title="中秋假期出行高峰",
            hot_value=500_000,
            growth_rate=120,
            duration=8.0,
            tags=["生活", "旅游"],
            source="抖音",
        ),
        Hotspot(
            title="新能源车企降价潮",
            hot_value=480_000,
            growth_rate=200,
            duration=6.0,
            tags=["汽车", "消费"],
            source="抖音",
        ),
        Hotspot(
            title="健康饮食新风尚",
            hot_value=450_000,
            growth_rate=160,
            duration=5.0,
            tags=["生活", "健康"],
            source="抖音",
        ),
        Hotspot(
            title="电子音乐节阵容公布",
            hot_value=400_000,
            growth_rate=140,
            duration=3.0,
            tags=["娱乐", "音乐"],
            source="抖音",
        ),
        Hotspot(
            title="高考志愿填报指南",
            hot_value=420_000,
            growth_rate=190,
            duration=4.0,
            tags=["教育", "社会"],
            source="抖音",
        ),
        Hotspot(
            title="秋季时装周亮点",
            hot_value=380_000,
            growth_rate=130,
            duration=6.0,
            tags=["时尚", "娱乐"],
            source="抖音",
        ),
        # ── Low-score items (4) — score < 60 ──
        Hotspot(
            title="小区宠物才艺大赛",
            hot_value=80_000,
            growth_rate=60,
            duration=2.0,
            tags=["生活", "宠物"],
            source="抖音",
        ),
        Hotspot(
            title="老字号美食街探店",
            hot_value=70_000,
            growth_rate=55,
            duration=1.5,
            tags=["美食", "生活"],
            source="抖音",
        ),
        Hotspot(
            title="二手书交换嘉年华",
            hot_value=60_000,
            growth_rate=50,
            duration=1.0,
            tags=["文化", "公益"],
            source="抖音",
        ),
        Hotspot(
            title="晨跑打卡30天挑战",
            hot_value=55_000,
            growth_rate=65,
            duration=1.5,
            tags=["运动", "生活"],
            source="抖音",
        ),
        # ── Blacklist items (3) — contain filtered keywords ──
        Hotspot(
            title="政治理论学习活动",
            hot_value=100_000,
            growth_rate=80,
            duration=3.0,
            tags=["教育", "社会"],
            source="抖音",
        ),
        Hotspot(
            title="明星出轨风波持续发酵",
            hot_value=750_000,
            growth_rate=420,
            duration=5.0,
            tags=["娱乐", "八卦"],
            source="抖音",
        ),
        Hotspot(
            title="警惕网络赌博新骗局",
            hot_value=200_000,
            growth_rate=100,
            duration=2.0,
            tags=["社会", "警示"],
            source="抖音",
        ),
    ]

    async def fetch(self) -> list[Hotspot]:
        """Return the hardcoded list of 20 hotspot items."""
        # Return a shallow copy so callers can't mutate internal data.
        return list(self._DATA)
