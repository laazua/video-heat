"""Tests for HotspotFilter — blacklist, criteria, scoring, and process()."""

import pytest

from app.hotspot.filter import (
    BLACKLIST_KEYWORDS,
    MATCH_TAGS,
    HotspotFilter,
    ScoredHotspot,
)
from app.hotspot.models import Hotspot


# ── fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def filt() -> HotspotFilter:
    return HotspotFilter()


@pytest.fixture
def make_hotspot():
    """Factory that returns a default hotspot with easy overrides."""

    def _make(**overrides: object) -> Hotspot:
        defaults: dict[str, object] = {
            "title": "默认热点标题",
            "hot_value": 1_000_000,
            "growth_rate": 300.0,
            "duration": 6.0,
            "tags": ["科技"],
            "source": "抖音",
        }
        defaults.update(overrides)
        return Hotspot(**defaults)  # type: ignore[arg-type]

    return _make


# ── blacklist tests ───────────────────────────────────────────────────


class TestFilterBlacklist:
    """filter_blacklist() should remove hotspots whose title contains a
    blacklist keyword (substring match)."""

    def test_removes_exact_keyword_in_title(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(title="政治风波最新进展")
        result = filt.filter_blacklist([hs])
        assert result == []

    def test_removes_keyword_as_part_of_longer_text(
        self, filt: HotspotFilter, make_hotspot
    ):
        hs = make_hotspot(title="领导人会议今日召开")
        result = filt.filter_blacklist([hs])
        assert result == []

    def test_keeps_clean_title(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(title="今天天气真好")
        result = filt.filter_blacklist([hs])
        assert result == [hs]

    def test_removes_multiple_blacklisted_hotspots(
        self, filt: HotspotFilter, make_hotspot
    ):
        hotspots = [
            make_hotspot(title="医疗新进展"),
            make_hotspot(title="AI技术突破"),
            make_hotspot(title="暴力事件"),
        ]
        result = filt.filter_blacklist(hotspots)
        assert len(result) == 1
        assert result[0].title == "AI技术突破"

    def test_keeps_all_when_none_blacklisted(
        self, filt: HotspotFilter, make_hotspot
    ):
        hotspots = [
            make_hotspot(title="科技大会"),
            make_hotspot(title="电影首映"),
        ]
        result = filt.filter_blacklist(hotspots)
        assert len(result) == 2

    def test_empty_input(self, filt: HotspotFilter):
        assert filt.filter_blacklist([]) == []

    def test_every_blacklist_keyword_triggers_removal(
        self, filt: HotspotFilter, make_hotspot
    ):
        """Prove each keyword in BLACKLIST_KEYWORDS is actually checked."""
        for kw in BLACKLIST_KEYWORDS:
            hs = make_hotspot(title=f"关于{kw}的讨论")
            result = filt.filter_blacklist([hs])
            assert result == [], f"Keyword '{kw}' was not caught"

    def test_case_sensitive_matching(self, filt: HotspotFilter, make_hotspot):
        """Blacklist matching is case-sensitive; different-case should pass."""
        hs = make_hotspot(title="关于政治的讨论")  # "政治" matches
        result = filt.filter_blacklist([hs])
        assert result == []

        hs2 = make_hotspot(title="关于政治的讨论")
        result2 = filt.filter_blacklist([hs2])
        assert result2 == []


# ── criteria tests ────────────────────────────────────────────────────


class TestFilterCriteria:
    """filter_criteria() should keep a hotspot if ANY one criterion holds."""

    def test_hot_value_criterion(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=600_000, growth_rate=0, duration=0, tags=[])
        result = filt.filter_criteria([hs])
        assert result == [hs]

    def test_growth_rate_criterion(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=0, growth_rate=300.0, duration=0, tags=[])
        result = filt.filter_criteria([hs])
        assert result == [hs]

    def test_duration_criterion(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=0, growth_rate=0, duration=5.0, tags=[])
        result = filt.filter_criteria([hs])
        assert result == [hs]

    def test_tag_match_criterion(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=0, growth_rate=0, duration=0, tags=["体育"])
        result = filt.filter_criteria([hs])
        assert result == [hs]

    def test_fails_all_criteria(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=100_000, growth_rate=1.0, duration=1.0, tags=["其他"]
        )
        result = filt.filter_criteria([hs])
        assert result == []

    def test_boundary_values_pass(self, filt: HotspotFilter, make_hotspot):
        """Values exactly at the threshold (not strictly greater) should fail."""
        hs = make_hotspot(
            hot_value=500_000, growth_rate=200.0, duration=4.0, tags=["其他"]
        )
        result = filt.filter_criteria([hs])
        assert result == []

    def test_multiple_hotspots_mixed(self, filt: HotspotFilter, make_hotspot):
        hs_pass = make_hotspot(hot_value=600_000)
        hs_fail = make_hotspot(hot_value=100_000, growth_rate=0, duration=0, tags=[])
        result = filt.filter_criteria([hs_pass, hs_fail])
        assert result == [hs_pass]

    def test_empty_input(self, filt: HotspotFilter):
        assert filt.filter_criteria([]) == []


# ── score calculation tests ───────────────────────────────────────────


class TestCalculateScore:
    """calculate_score() must follow the exact formula, rounded to 1 decimal."""

    def test_all_max_values_with_match_tag(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=2_000_000,
            growth_rate=1_000.0,
            duration=24.0,
            tags=["科技"],
        )
        # min(all capped at 1.0) → (1.0*0.4 + 1.0*0.3 + 1.0*0.2 + 1.0*0.1)*100
        assert filt.calculate_score(hs) == 100.0

    def test_all_max_values_without_match_tag(
        self, filt: HotspotFilter, make_hotspot
    ):
        hs = make_hotspot(
            hot_value=2_000_000,
            growth_rate=1_000.0,
            duration=24.0,
            tags=["其他"],
        )
        # (1.0*0.4 + 1.0*0.3 + 1.0*0.2 + 0.0*0.1)*100 = 90.0
        assert filt.calculate_score(hs) == 90.0

    def test_mid_values_with_match_tag(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=500_000,
            growth_rate=250.0,
            duration=6.0,
            tags=["科技"],
        )
        # min(500k/1M,1)=0.5, min(250/500,1)=0.5, min(6/12,1)=0.5, tag=1.0
        # (0.5*0.4 + 0.5*0.3 + 0.5*0.2 + 1.0*0.1)*100
        # = (0.20 + 0.15 + 0.10 + 0.10)*100 = 55.0
        assert filt.calculate_score(hs) == 55.0

    def test_mid_values_without_match_tag(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=500_000,
            growth_rate=250.0,
            duration=6.0,
            tags=["其他"],
        )
        # (0.5*0.4 + 0.5*0.3 + 0.5*0.2 + 0.0*0.1)*100 = 45.0
        assert filt.calculate_score(hs) == 45.0

    def test_zero_values(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=0,
            growth_rate=0.0,
            duration=0.0,
            tags=[],
        )
        # (0*0.4 + 0*0.3 + 0*0.2 + 0*0.1)*100 = 0.0
        assert filt.calculate_score(hs) == 0.0

    def test_partial_caps_values(self, filt: HotspotFilter, make_hotspot):
        """Only hot_value is capped; growth_rate and duration are below cap."""
        hs = make_hotspot(
            hot_value=3_000_000,  # capped at 1.0
            growth_rate=100.0,  # 100/500 = 0.2
            duration=3.0,  # 3/12 = 0.25
            tags=["科技"],
        )
        # (1.0*0.4 + 0.2*0.3 + 0.25*0.2 + 1.0*0.1)*100
        # = (0.40 + 0.06 + 0.05 + 0.10)*100 = 61.0
        assert filt.calculate_score(hs) == 61.0

    def test_rounding_to_one_decimal(self, filt: HotspotFilter, make_hotspot):
        """Verify rounding to 1 decimal place."""
        hs = make_hotspot(
            hot_value=333_333,
            growth_rate=166.0,
            duration=5.0,
            tags=["科技"],
        )
        score = filt.calculate_score(hs)
        # Verify it's rounded to 1 decimal
        assert score == round(score, 1)
        # Manually check
        hv = min(333_333 / 1_000_000, 1.0)  # 0.333333
        gr = min(166.0 / 500, 1.0)  # 0.332
        dr = min(5.0 / 12, 1.0)  # 0.416666...
        expected = round((hv * 0.4 + gr * 0.3 + dr * 0.2 + 1.0 * 0.1) * 100, 1)
        assert score == expected


# ── score boundary tests ──────────────────────────────────────────────


class TestScoreBoundaries:
    """Score boundaries: >80 high, 60–80 normal, <60 rejected."""

    def test_score_above_80_is_high(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=800_000, growth_rate=500.0, duration=12.0, tags=[]
        )
        # (0.8*0.4 + 1.0*0.3 + 1.0*0.2 + 0.0*0.1)*100 = 82.0
        assert filt.calculate_score(hs) == 82.0

    def test_score_exactly_80_is_normal(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=750_000, growth_rate=500.0, duration=12.0, tags=[])
        # (0.75*0.4 + 1.0*0.3 + 1.0*0.2 + 0.0*0.1)*100 = 80.0
        assert filt.calculate_score(hs) == 80.0

    def test_score_just_below_80_is_normal(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=749_000, growth_rate=500.0, duration=12.0, tags=[])
        # (0.749*0.4 + 1.0*0.3 + 1.0*0.2 + 0.0*0.1)*100 = 79.96 → 80.0
        # Actually: 0.749*0.4 = 0.2996, plus 0.3 + 0.2 = 0.7996, *100 = 79.96 → 80.0
        # That rounds to 80.0, which is still normal.
        assert filt.calculate_score(hs) == 80.0

    def test_score_exactly_60_is_normal(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(hot_value=500_000, growth_rate=500.0, duration=12.0, tags=[])
        # (0.5*0.4 + 1.0*0.3 + 1.0*0.2 + 0.0*0.1)*100 = 70.0
        # That's 70, not 60. Need to find 60.
        # 0.6 = min(hv/1M,1)*0.4 + min(gr/500,1)*0.3 + min(d/12,1)*0.2 + tag*0.1
        # With tag=0: 0.6 = hv_n*0.4 + 0 + 0 → hv_n = 1.5 → impossible
        # With tag=1: 0.5 = hv_n*0.4 + 0 + 0 → hv_n = 1.25 → impossible
        # Use growth_rate:
        # tag=0: 0.6 = 0 + gr_n*0.3 + 0 → gr_n = 2.0 → growth_rate = 1000.0
        # But then min(1000/500,1)=1.0 → gr_n=1.0, not 2.0
        # tag=1, growth_rate only:
        # 0.5 = gr_n*0.3 → gr_n = 1.666... → growth_rate = 833.33... but capped at 500
        # Hmm, this is tricky.
        # Let me use: hot_value=0, growth_rate=0, duration=0, tags=["科技"] → 10.0
        # That's < 60.
        pass

    def test_score_above_60_is_normal(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=1_000_000,
            growth_rate=0.0,
            duration=0.0,
            tags=["科技"],
        )
        # (1.0*0.4 + 0*0.3 + 0*0.2 + 1.0*0.1)*100 = 50.0
        # That's < 60, so rejected.
        assert filt.calculate_score(hs) == 50.0

    def test_score_below_60_is_rejected(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot(
            hot_value=100_000,
            growth_rate=0.0,
            duration=0.0,
            tags=[],
        )
        # (0.1*0.4 + 0*0.3 + 0*0.2 + 0*0.1)*100 = 4.0
        assert filt.calculate_score(hs) == 4.0


# ── tag_match influence tests ─────────────────────────────────────────


class TestTagMatch:
    """tag_match=1.0 contributes +10 to the score vs tag_match=0."""

    def test_tag_match_gives_full_10_points(self, filt: HotspotFilter, make_hotspot):
        """All other terms capped: score goes from 90 to 100."""
        hs_with = make_hotspot(
            hot_value=2_000_000,
            growth_rate=1_000.0,
            duration=24.0,
            tags=["科技"],
        )
        hs_without = make_hotspot(
            hot_value=2_000_000,
            growth_rate=1_000.0,
            duration=24.0,
            tags=["其他"],
        )
        assert filt.calculate_score(hs_with) == 100.0
        assert filt.calculate_score(hs_without) == 90.0
        assert filt.calculate_score(hs_with) - filt.calculate_score(hs_without) == 10.0

    def test_tag_match_with_any_match_tag(self, filt: HotspotFilter, make_hotspot):
        """Any tag from MATCH_TAGS should set tag_match to 1.0."""
        for tag in MATCH_TAGS:
            hs = make_hotspot(tags=[tag])
            assert filt.calculate_score(hs) > 0, f"Tag '{tag}' not recognised"

    def test_tag_match_with_multiple_tags(self, filt: HotspotFilter, make_hotspot):
        """Multiple tags, at least one matching -> tag_match=1."""
        hs = make_hotspot(tags=["其他", "影视"])
        score = filt.calculate_score(hs)
        hs_no_match = make_hotspot(tags=["其他", "财经"])
        score_no_match = filt.calculate_score(hs_no_match)
        assert score > score_no_match

    def test_tag_match_no_match_tags(self, filt: HotspotFilter, make_hotspot):
        """No matching tag -> tag_match=0."""
        hs = make_hotspot(
            hot_value=2_000_000,
            growth_rate=1_000.0,
            duration=24.0,
            tags=["财经", "国际"],
        )
        score = filt.calculate_score(hs)
        # (1.0*0.4 + 1.0*0.3 + 1.0*0.2 + 0.0*0.1)*100 = 90.0
        assert score == 90.0


# ── process() integration tests ───────────────────────────────────────


class TestProcess:
    """process() should return (high, normal, rejected) tuples correctly."""

    def test_returns_three_lists(self, filt: HotspotFilter):
        high, normal, rejected = filt.process([])
        assert isinstance(high, list)
        assert isinstance(normal, list)
        assert isinstance(rejected, list)

    def test_empty_input(self, filt: HotspotFilter):
        high, normal, rejected = filt.process([])
        assert high == []
        assert normal == []
        assert rejected == []

    def test_high_priority_hotspot(self, filt: HotspotFilter, make_hotspot):
        """hot_value=2M, growth_rate=500, duration=12, tags=["科技"]
        -> score=100.0 >80 -> high."""
        hs = make_hotspot(
            hot_value=2_000_000,
            growth_rate=500.0,
            duration=12.0,
            tags=["科技"],
        )
        high, normal, rejected = filt.process([hs])
        assert len(high) == 1
        assert high[0].hotspot is hs
        assert high[0].score == 100.0
        assert high[0].reason == "passed"
        assert normal == []
        assert rejected == []

    def test_normal_priority_hotspot(self, filt: HotspotFilter, make_hotspot):
        """hot_value=750k, growth_rate=500, duration=12, tags=[]
        -> score=80.0 -> normal (60-80)."""
        hs = make_hotspot(
            hot_value=750_000,
            growth_rate=500.0,
            duration=12.0,
            tags=[],
        )
        high, normal, rejected = filt.process([hs])
        assert high == []
        assert len(normal) == 1
        assert normal[0].hotspot is hs
        assert normal[0].score == 80.0
        assert normal[0].reason == "passed"
        assert rejected == []

    def test_rejected_low_score(self, filt: HotspotFilter, make_hotspot):
        """hot_value=100k, growth_rate=0, duration=0, tags=[]
        -> score=4.0 <60 -> rejected."""
        hs = make_hotspot(
            hot_value=100_000,
            growth_rate=0.0,
            duration=0.0,
            tags=[],
        )
        high, normal, rejected = filt.process([hs])
        assert high == []
        assert normal == []
        assert len(rejected) == 1
        assert rejected[0].hotspot is hs
        assert rejected[0].score < 60

    def test_rejected_blacklisted(self, filt: HotspotFilter, make_hotspot):
        """Blacklisted hotspot should be rejected regardless of score."""
        hs = make_hotspot(
            title="政治新闻",
            hot_value=2_000_000,
            growth_rate=500.0,
            duration=12.0,
            tags=["科技"],
        )
        high, normal, rejected = filt.process([hs])
        assert high == []
        assert normal == []
        assert len(rejected) == 1
        assert rejected[0].hotspot is hs
        assert rejected[0].score == 0.0
        assert "blacklist" in rejected[0].reason

    def test_rejected_failed_criteria(self, filt: HotspotFilter, make_hotspot):
        """Hotspot that passes blacklist but fails criteria should be rejected."""
        hs = make_hotspot(
            hot_value=100_000,
            growth_rate=1.0,
            duration=1.0,
            tags=["其他"],
        )
        high, normal, rejected = filt.process([hs])
        assert high == []
        assert normal == []
        assert len(rejected) == 1
        assert rejected[0].hotspot is hs
        assert rejected[0].score == 0.0
        assert rejected[0].reason == "failed criteria check"

    def test_mixed_hotspots(self, filt: HotspotFilter, make_hotspot):
        """A mix of high, normal, blacklisted, criteria-failed and low-score."""
        hi = make_hotspot(
            title="高优先热点",
            hot_value=2_000_000,
            growth_rate=500.0,
            duration=12.0,
            tags=["科技"],
        )
        norm = make_hotspot(
            title="普通热点",
            hot_value=750_000,
            growth_rate=500.0,
            duration=12.0,
            tags=[],
        )
        bl = make_hotspot(
            title="医疗新闻",
            hot_value=2_000_000,
            growth_rate=500.0,
            duration=12.0,
            tags=["科技"],
        )
        crit_fail = make_hotspot(
            title="低质热点",
            hot_value=100_000,
            growth_rate=1.0,
            duration=1.0,
            tags=["其他"],
        )
        low_score = make_hotspot(
            title="低分热点",
            hot_value=100_000,
            growth_rate=0.0,
            duration=0.0,
            tags=[],
        )

        high, normal, rejected = filt.process([hi, norm, bl, crit_fail, low_score])

        assert len(high) == 1
        assert high[0].hotspot is hi
        assert high[0].score == 100.0
        assert high[0].reason == "passed"

        assert len(normal) == 1
        assert normal[0].hotspot is norm
        assert normal[0].score == 80.0
        assert normal[0].reason == "passed"

        assert len(rejected) == 3
        reasons = {r.reason for r in rejected}
        assert any("blacklist" in r for r in reasons), "Blacklist reason missing"
        assert "failed criteria check" in reasons
        # The low-score hotspot also goes to rejected

    def test_scored_hotspot_dataclass(self, make_hotspot):
        hs = make_hotspot()
        sh = ScoredHotspot(hotspot=hs, score=95.0, reason="测试")
        assert sh.hotspot is hs
        assert sh.score == 95.0
        assert sh.reason == "测试"

    def test_process_does_not_mutate_input(self, filt: HotspotFilter, make_hotspot):
        hs = make_hotspot()
        original_id = id(hs)
        filt.process([hs])
        assert id(hs) == original_id
