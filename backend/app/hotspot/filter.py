"""Hotspot filtering, scoring, and prioritization logic."""

from dataclasses import dataclass

from app.hotspot.models import Hotspot

# Tags that count as a "matching tag" for criteria and scoring.
MATCH_TAGS: list[str] = [
    "科技", "AI", "影视", "生活", "娱乐", "体育", "游戏",
]

# Keywords that trigger automatic removal from the pipeline.
BLACKLIST_KEYWORDS: list[str] = [
    "政治", "领导人", "抗议", "示威",
    "出轨", "离婚", "绯闻", "丑闻",
    "医疗", "癌症", "手术",
    "投资", "金融",
    "色情", "赌博", "暴力",
]


@dataclass
class ScoredHotspot:
    """A hotspot with its computed priority score and a human-readable reason."""

    hotspot: Hotspot
    score: float
    reason: str


class HotspotFilter:
    """Filters, scores, and prioritises hotspot items.

    Usage::

        filtered = HotspotFilter()
        high, normal, rejected = filtered.process(hotspots)
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def filter_blacklist(self, hotspots: list[Hotspot]) -> list[Hotspot]:
        """Remove hotspots whose title contains any blacklist keyword.

        The check is a case-sensitive substring match of every keyword
        against the title.
        """
        return [h for h in hotspots if not self._contains_blacklist_keyword(h.title)]

    def filter_criteria(self, hotspots: list[Hotspot]) -> list[Hotspot]:
        """Keep only hotspots that satisfy **at least one** entry criterion.

        Criteria (any one true keeps the item):
        - ``hot_value > 500_000``
        - ``growth_rate > 200``
        - ``duration > 4``
        - any tag appears in :data:`MATCH_TAGS`
        """
        return [h for h in hotspots if self._passes_criteria(h)]

    def calculate_score(self, hotspot: Hotspot) -> float:
        """Compute the ``Priority_Score`` for a single hotspot.

        Formula::

            score = (min(hot_value / 1_000_000, 1.0) × 0.4
                  + min(growth_rate / 500, 1.0) × 0.3
                  + min(duration / 12, 1.0) × 0.2
                  + tag_match × 0.1) × 100

        ``tag_match`` is ``1.0`` when **any** of the hotspot's tags is in
        :data:`MATCH_TAGS`, else ``0.0``.

        The result is **rounded to 1 decimal**.
        """
        tag_match = 1.0 if any(t in MATCH_TAGS for t in hotspot.tags) else 0.0

        raw = (
            min(hotspot.hot_value / 1_000_000, 1.0) * 0.4
            + min(hotspot.growth_rate / 500, 1.0) * 0.3
            + min(hotspot.duration / 12, 1.0) * 0.2
            + tag_match * 0.1
        ) * 100

        return round(raw, 1)

    def process(
        self,
        hotspots: list[Hotspot],
    ) -> tuple[list[ScoredHotspot], list[ScoredHotspot], list[ScoredHotspot]]:
        """Run the full filter → score → split pipeline.

        Returns ``(high_priority, normal, rejected)``.

        * **high** – score **>** 80
        * **normal** – 60 ≤ score ≤ 80
        * **rejected** – score < 60, or removed by blacklist / criteria filters
        """
        scored = self._score_all(hotspots)
        high: list[ScoredHotspot] = []
        normal: list[ScoredHotspot] = []
        rejected: list[ScoredHotspot] = []

        for s in scored:
            if s.score > 80:
                high.append(s)
            elif s.score >= 60:
                normal.append(s)
            else:
                rejected.append(s)

        return high, normal, rejected

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _score_all(self, hotspots: list[Hotspot]) -> list[ScoredHotspot]:
        """Score every hotspot, applying blacklist and criteria filters.

        Hotspots that fail the blacklist or criteria checks are given a
        score of ``0.0`` and a descriptive reason; they end up in the
        **rejected** bucket.

        Hotspots that pass both filters receive their computed score and
        a ``"passed"`` reason.
        """
        result: list[ScoredHotspot] = []

        for h in hotspots:
            kw = self._contains_blacklist_keyword(h.title)
            if kw is not None:
                result.append(
                    ScoredHotspot(
                        hotspot=h,
                        score=0.0,
                        reason=f"blacklist keyword '{kw}'",
                    )
                )
                continue

            if not self._passes_criteria(h):
                result.append(
                    ScoredHotspot(
                        hotspot=h,
                        score=0.0,
                        reason="failed criteria check",
                    )
                )
                continue

            score = self.calculate_score(h)
            result.append(
                ScoredHotspot(
                    hotspot=h,
                    score=score,
                    reason="passed",
                )
            )

        return result

    @staticmethod
    def _contains_blacklist_keyword(title: str) -> str | None:
        """Return the first blacklist keyword found in *title*, or ``None``."""
        for kw in BLACKLIST_KEYWORDS:
            if kw in title:
                return kw
        return None

    @staticmethod
    def _passes_criteria(hotspot: Hotspot) -> bool:
        """Return ``True`` if the hotspot satisfies at least one criterion."""
        if hotspot.hot_value > 500_000:
            return True
        if hotspot.growth_rate > 200:
            return True
        if hotspot.duration > 4:
            return True
        if any(t in MATCH_TAGS for t in hotspot.tags):
            return True
        return False
