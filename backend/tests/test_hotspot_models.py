"""Tests for hotspot data models and provider abstraction."""

import dataclasses
import inspect
from abc import ABC, abstractmethod
import pytest

from app.hotspot.models import Hotspot
from app.hotspot.providers import HotspotProvider


class TestHotspotModel:
    """Hotspot dataclass creation and field validation."""

    def test_create_hotspot_with_all_fields(self):
        """Should create a Hotspot with all required fields."""
        hs = Hotspot(
            title="测试热点标题",
            hot_value=1_000_000,
            growth_rate=2.5,
            duration=6.0,
            tags=["科技", "AI"],
            source="抖音",
        )
        assert hs.title == "测试热点标题"
        assert hs.hot_value == 1_000_000
        assert hs.growth_rate == 2.5
        assert hs.duration == 6.0
        assert hs.tags == ["科技", "AI"]
        assert hs.source == "抖音"

    def test_hotspot_field_types(self):
        """Should enforce correct field types as a dataclass."""
        hs = Hotspot(
            title="类型检查",
            hot_value=500_000,
            growth_rate=0.8,
            duration=2.0,
            tags=["娱乐"],
            source="抖音",
        )
        assert isinstance(hs.title, str)
        assert isinstance(hs.hot_value, int)
        assert isinstance(hs.growth_rate, float)
        assert isinstance(hs.duration, float)
        assert isinstance(hs.tags, list)
        assert all(isinstance(t, str) for t in hs.tags)
        assert isinstance(hs.source, str)

    def test_hotspot_is_dataclass(self):
        """Hotspot should be a dataclass."""
        assert dataclasses.is_dataclass(Hotspot), "Hotspot must be a dataclass"

    def test_hotspot_equality(self):
        """Two Hotspots with same fields should be equal."""
        hs1 = Hotspot("标题", 100, 1.0, 5.0, ["a"], "src")
        hs2 = Hotspot("标题", 100, 1.0, 5.0, ["a"], "src")
        assert hs1 == hs2

    def test_hotspot_inequality(self):
        """Two Hotspots with different fields should not be equal."""
        hs1 = Hotspot("标题A", 100, 1.0, 5.0, ["a"], "src")
        hs2 = Hotspot("标题B", 200, 2.0, 6.0, ["b"], "other")
        assert hs1 != hs2

    def test_hotspot_repr(self):
        """Hotspot repr should include the title."""
        hs = Hotspot(
            title="热点标题",
            hot_value=100,
            growth_rate=1.0,
            duration=5.0,
            tags=["标签"],
            source="来源",
        )
        r = repr(hs)
        assert "热点标题" in r
        assert "Hotspot" in r

    def test_hotspot_minimal_values(self):
        """Should handle edge cases with zero or minimal values."""
        hs = Hotspot(
            title="边界测试",
            hot_value=0,
            growth_rate=0.0,
            duration=0.0,
            tags=[],
            source="",
        )
        assert hs.hot_value == 0
        assert hs.growth_rate == 0.0
        assert hs.duration == 0.0
        assert hs.tags == []
        assert hs.source == ""

    def test_hotspot_empty_title(self):
        """Title can be empty string."""
        hs = Hotspot("", 100, 1.0, 5.0, ["a"], "src")
        assert hs.title == ""


class TestHotspotProvider:
    """HotspotProvider ABC contract enforcement."""

    def test_provider_is_abstract(self):
        """HotspotProvider should be an ABC and cannot be instantiated directly."""
        assert issubclass(HotspotProvider, ABC)
        with pytest.raises(TypeError):
            HotspotProvider()  # type: ignore[abstract]

    def test_provider_has_abstract_fetch_method(self):
        """fetch should be an abstractmethod on HotspotProvider."""
        assert hasattr(HotspotProvider, "fetch")
        # Confirm it's abstract via the __isabstractmethod__ flag
        assert getattr(HotspotProvider.fetch, "__isabstractmethod__", False)

    def test_concrete_provider_must_implement_fetch(self):
        """A subclass that doesn't implement fetch should not be instantiable."""

        class IncompleteProvider(HotspotProvider):
            pass

        with pytest.raises(TypeError):
            IncompleteProvider()

    def test_concrete_provider_returns_list_of_hotspots(self):
        """A valid provider implementation should return list[Hotspot]."""

        class DouyinProvider(HotspotProvider):
            async def fetch(self) -> list[Hotspot]:
                return [
                    Hotspot(
                        title="AI突破",
                        hot_value=2_000_000,
                        growth_rate=3.5,
                        duration=8.0,
                        tags=["科技", "AI"],
                        source="抖音",
                    ),
                ]

        provider = DouyinProvider()
        assert isinstance(provider, HotspotProvider)

    @pytest.mark.asyncio
    async def test_provider_fetch_returns_correct_data(self):
        """fetch() should return list of Hotspot objects with correct data."""

        class TestProvider(HotspotProvider):
            async def fetch(self) -> list[Hotspot]:
                return [
                    Hotspot("热点1", 100, 1.0, 5.0, ["a"], "src1"),
                    Hotspot("热点2", 200, 2.0, 6.0, ["b"], "src2"),
                ]

        provider = TestProvider()
        results = await provider.fetch()
        assert isinstance(results, list)
        assert len(results) == 2
        assert all(isinstance(h, Hotspot) for h in results)
        assert results[0].title == "热点1"
        assert results[1].source == "src2"

    @pytest.mark.asyncio
    async def test_provider_fetch_empty_list(self):
        """fetch() should be able to return an empty list."""

        class EmptyProvider(HotspotProvider):
            async def fetch(self) -> list[Hotspot]:
                return []

        provider = EmptyProvider()
        results = await provider.fetch()
        assert results == []

    def test_provider_fetch_signature_matches(self):
        """fetch should accept no arguments (only self)."""
        sig = inspect.signature(HotspotProvider.fetch)
        params = list(sig.parameters.keys())
        assert params == ["self"], f"Expected only 'self', got {params}"
        assert sig.return_annotation == list[Hotspot], (
            f"Expected return annotation list[Hotspot], got {sig.return_annotation}"
        )
