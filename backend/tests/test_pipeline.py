"""Tests for HotspotPipeline — orchestrator for the full hotspot-to-video pipeline.

All external dependencies (provider, video service) are mocked; only the
pipeline orchestration logic and the real HotspotFilter / QueueManager are
exercised.
"""

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.db.json_db import JSONDatabase
from app.hotspot.filter import HotspotFilter
from app.hotspot.generator import AutoGenerator
from app.hotspot.models import Hotspot
from app.hotspot.pipeline import HotspotPipeline, PipelineResult
from app.hotspot.providers import HotspotProvider
from app.hotspot.queue import QueueManager
from app.services.video_service import VideoService


# ── fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def db(tmp_path: Path) -> JSONDatabase:
    """Isolated JSON database per test."""
    return JSONDatabase(str(tmp_path / "test_pipeline.json"))


@pytest.fixture
def provider() -> AsyncMock:
    """Mock HotspotProvider that returns an empty list by default."""
    p = AsyncMock(spec=HotspotProvider)
    p.fetch.return_value = []
    return p


@pytest.fixture
def hotspot_filter() -> HotspotFilter:
    return HotspotFilter()


@pytest.fixture
def queue(db: JSONDatabase) -> QueueManager:
    return QueueManager(db)


@pytest.fixture
def generator(db: JSONDatabase) -> AutoGenerator:
    """AutoGenerator backed by a mocked VideoService."""
    video_svc = AsyncMock(spec=VideoService)
    return AutoGenerator(db, video_svc)


@pytest.fixture
def pipeline(
    db: JSONDatabase,
    provider: AsyncMock,
    hotspot_filter: HotspotFilter,
    queue: QueueManager,
    generator: AutoGenerator,
) -> HotspotPipeline:
    return HotspotPipeline(db, provider, hotspot_filter, queue, generator)


# ── helper factories ─────────────────────────────────────────────────


def make_hotspot(**overrides: object) -> Hotspot:
    """Factory with sensible defaults; pass overrides for customisation."""
    defaults: dict[str, object] = {
        "title": "默认热点",
        "hot_value": 500_000,
        "growth_rate": 200.0,
        "duration": 4.0,
        "tags": ["科技"],
        "source": "抖音",
    }
    defaults.update(overrides)
    return Hotspot(**defaults)  # type: ignore[arg-type]


# ── tests ────────────────────────────────────────────────────────────


class TestHotspotPipeline:
    """HotspotPipeline orchestration tests."""

    @pytest.mark.asyncio
    async def test_run_full_pipeline(
        self,
        pipeline: HotspotPipeline,
        provider: AsyncMock,
        queue: QueueManager,
        generator: AutoGenerator,
    ):
        """Full flow with one high-scoring hotspot.

        Expect:
            * 1 hotspot fetched
            * 1 passes blacklist + criteria
            * high_priority = 1, normal_priority = 0
            * 1 video generated
            * 0 rejections
        """
        provider.fetch.return_value = [
            make_hotspot(
                title="AI突破",
                hot_value=1_800_000,
                growth_rate=450,
                duration=8.0,
                tags=["科技", "AI"],
            ),
        ]
        # Mock process_queue to return a successful result without actually
        # dequeuing the items (the real generator would process them).
        generator.process_queue = AsyncMock(
            return_value=[{"id": "v1", "title": "AI突破", "status": "completed"}],
        )

        result = await pipeline.run()

        assert isinstance(result, PipelineResult)
        assert result.total == 1
        assert result.passed_filter == 1
        assert result.high_priority == 1
        assert result.normal_priority == 0
        assert result.generated == 1
        assert result.rejected == []

        provider.fetch.assert_awaited_once()
        generator.process_queue.assert_awaited_once()

        # Verify the item was enqueued in the queue with the right priority.
        pending = queue.list(status="pending")
        assert len(pending) == 1
        assert pending[0]["priority"] == "high"
        assert pending[0]["hotspot_id"] == "AI突破"

    @pytest.mark.asyncio
    async def test_run_empty_fetch(
        self,
        pipeline: HotspotPipeline,
        provider: AsyncMock,
    ):
        """When the provider returns no hotspots, nothing crashes."""
        provider.fetch.return_value = []

        result = await pipeline.run()

        assert result.total == 0
        assert result.passed_filter == 0
        assert result.high_priority == 0
        assert result.normal_priority == 0
        assert result.generated == 0
        assert result.rejected == []

    @pytest.mark.asyncio
    async def test_run_all_blacklisted(
        self,
        pipeline: HotspotPipeline,
        provider: AsyncMock,
    ):
        """All hotspots contain blacklist keywords -> none pass the filter."""
        provider.fetch.return_value = [
            make_hotspot(title="政治新闻最新消息"),
            make_hotspot(title="医疗新突破"),
            make_hotspot(title="明星出轨风波"),
            make_hotspot(title="金融投资新趋势"),
        ]

        result = await pipeline.run()

        assert result.total == 4
        assert result.passed_filter == 0
        assert result.high_priority == 0
        assert result.normal_priority == 0
        assert result.generated == 0
        assert len(result.rejected) == 4
        for reason in result.rejected:
            assert "blacklist" in reason

    @pytest.mark.asyncio
    async def test_run_no_criteria_match(
        self,
        pipeline: HotspotPipeline,
        provider: AsyncMock,
    ):
        """Hotspots that pass blacklist but fail all criteria are rejected."""
        provider.fetch.return_value = [
            make_hotspot(
                title="小众爱好",
                hot_value=100_000,
                growth_rate=10,
                duration=1.0,
                tags=["其他"],
            ),
            make_hotspot(
                title="地方小事",
                hot_value=50_000,
                growth_rate=5,
                duration=0.5,
                tags=["其他"],
            ),
        ]

        result = await pipeline.run()

        assert result.total == 2
        assert result.passed_filter == 0
        assert result.high_priority == 0
        assert result.normal_priority == 0
        assert result.generated == 0
        assert len(result.rejected) == 2
        for reason in result.rejected:
            assert "criteria" in reason
