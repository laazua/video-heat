"""Tests for the MockProvider."""

import pytest

from app.hotspot.models import Hotspot
from app.hotspot.providers import HotspotProvider
from app.hotspot.providers.mock_provider import MockProvider


@pytest.mark.asyncio
class TestMockProvider:
    """MockProvider returns 20 hardcoded hotspot items."""

    async def test_fetch_returns_20_hotspots(self):
        """Should return exactly 20 Hotspot instances."""
        provider = MockProvider()
        results = await provider.fetch()
        assert isinstance(results, list)
        assert len(results) == 20
        assert all(isinstance(h, Hotspot) for h in results)

    async def test_fetch_includes_blacklist_items(self):
        """Should include items with blacklist keywords for filter testing."""
        provider = MockProvider()
        results = await provider.fetch()

        blacklist_keywords = ["政治", "出轨", "赌博"]
        blacklist_items = [
            h for h in results
            if any(kw in h.title for kw in blacklist_keywords)
        ]
        assert len(blacklist_items) >= 3, (
            f"Expected at least 3 blacklist items, got {len(blacklist_items)}"
        )

    async def test_hotspot_values_in_valid_ranges(self):
        """All hotspots should have values within realistic ranges."""
        provider = MockProvider()
        results = await provider.fetch()

        for h in results:
            assert 50_000 <= h.hot_value <= 2_000_000, (
                f"hot_value {h.hot_value} out of range [50k, 2M] for '{h.title}'"
            )
            assert 50 <= h.growth_rate <= 500, (
                f"growth_rate {h.growth_rate} out of range [50, 500] for '{h.title}'"
            )
            assert 1.0 <= h.duration <= 12.0, (
                f"duration {h.duration} out of range [1, 12] for '{h.title}'"
            )
            assert isinstance(h.source, str) and h.source != "", (
                "source should be a non-empty string"
            )
            assert isinstance(h.tags, list) and len(h.tags) > 0, (
                "tags should be a non-empty list"
            )

    async def test_high_score_hotspots_present(self):
        """Should include 5 high-score (AI/tech) hotspots with the highest values."""
        provider = MockProvider()
        results = await provider.fetch()

        # 5 items tagged with AI/科技 should have hot_value >= 900k
        ai_tech = [h for h in results if "AI" in h.tags or "科技" in h.tags]
        assert len(ai_tech) >= 5, (
            f"Expected at least 5 AI/tech hotspots, got {len(ai_tech)}"
        )
        # All AI/tech items should be among the top values
        sorted_by_value = sorted(results, key=lambda h: h.hot_value, reverse=True)
        top_5_titles = {h.title for h in sorted_by_value[:5]}
        ai_tech_titles = {h.title for h in ai_tech}
        # At least 4 of the top 5 should be AI/tech items
        common = top_5_titles & ai_tech_titles
        assert len(common) >= 4, (
            f"Expected at least 4 AI/tech items in top 5, got {len(common)}"
        )

    async def test_medium_score_hotspots_present(self):
        """Should include 8 medium-tier hotspots with moderate values."""
        provider = MockProvider()
        results = await provider.fetch()

        # Medium items should have hot_value between 380k and 900k
        medium = [h for h in results if 380_000 <= h.hot_value < 900_000]
        assert len(medium) >= 8, (
            f"Expected at least 8 medium-value hotspots, got {len(medium)}"
        )

    async def test_low_score_hotspots_present(self):
        """Should include 4 low-tier hotspots with low values."""
        provider = MockProvider()
        results = await provider.fetch()

        # Low items should have hot_value < 100k (well below the 500k entry threshold)
        low = [h for h in results if h.hot_value < 100_000]
        assert len(low) >= 4, (
            f"Expected at least 4 low-value hotspots, got {len(low)}"
        )

    async def test_all_hotspots_have_relevant_tags(self):
        """All hotspots should have non-empty tags list."""
        provider = MockProvider()
        results = await provider.fetch()

        for h in results:
            assert len(h.tags) >= 1, f"Hotspot '{h.title}' has no tags"
            assert all(isinstance(t, str) for t in h.tags), (
                f"Hotspot '{h.title}' has non-string tags"
            )

    async def test_provider_is_hotspot_provider_subclass(self):
        """MockProvider should properly subclass HotspotProvider."""
        assert issubclass(MockProvider, HotspotProvider)
        provider = MockProvider()
        assert isinstance(provider, HotspotProvider)

    async def test_fetch_returns_copy_not_internal_list(self):
        """fetch() should return a copy so callers can't mutate internal data."""
        provider = MockProvider()
        results = await provider.fetch()
        results.clear()
        # A second call should still return the full 20 items
        results2 = await provider.fetch()
        assert len(results2) == 20
