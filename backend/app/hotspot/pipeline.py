"""HotspotPipeline — orchestrator for the full hotspot-to-video pipeline."""

from dataclasses import dataclass, field

from app.hotspot.filter import HotspotFilter
from app.hotspot.generator import AutoGenerator
from app.hotspot.providers import HotspotProvider
from app.hotspot.queue import QueueManager


@dataclass
class PipelineResult:
    """Aggregated result of a single pipeline run.

    Attributes:
        total: Total hotspots fetched from the provider.
        passed_filter: Hotspots that passed blacklist and criteria filters.
        high_priority: High-priority items (score > 80) enqueued for generation.
        normal_priority: Normal-priority items (60 <= score <= 80) enqueued.
        generated: Number of videos successfully generated.
        rejected: Human-readable rejection reasons for dropped hotspots.
    """

    total: int = 0
    passed_filter: int = 0
    high_priority: int = 0
    normal_priority: int = 0
    generated: int = 0
    rejected: list[str] = field(default_factory=list)


class HotspotPipeline:
    """Orchestrates the full hotspot pipeline: fetch, filter, enqueue, generate.

    Usage::

        result = await HotspotPipeline(db, provider, filt, queue, gen).run()
    """

    def __init__(
        self,
        db,
        provider: HotspotProvider,
        hotspot_filter: HotspotFilter,
        queue: QueueManager,
        generator: AutoGenerator,
    ):
        self._db = db
        self._provider = provider
        self._filter = hotspot_filter
        self._queue = queue
        self._generator = generator

    async def run(self) -> PipelineResult:
        """Execute the full pipeline once.

        Flow:
            1. ``provider.fetch()`` – fetch all hotspots from the data source.
            2-5. ``hotspot_filter.process()`` – filter (blacklist + criteria),
                 score, and group into high / normal / rejected.
            6. ``queue.enqueue()`` – enqueue high- and normal-priority items.
            7. ``generator.process_queue()`` – generate videos from the queue.

        Returns:
            A :class:`PipelineResult` with counts and rejection reasons.
        """
        # 1. Fetch
        all_hotspots = await self._provider.fetch()
        total = len(all_hotspots)

        # 2-5. Filter, score, group
        high, normal, rejected = self._filter.process(all_hotspots)

        passed_filter = len(high) + len(normal)
        rejected_reasons = [r.reason for r in rejected]

        # 6. Enqueue
        for s in high:
            self._queue.enqueue(
                hotspot_id=s.hotspot.title,
                title=s.hotspot.title,
                score=s.score,
                priority="high",
            )
        for s in normal:
            self._queue.enqueue(
                hotspot_id=s.hotspot.title,
                title=s.hotspot.title,
                score=s.score,
                priority="normal",
            )

        # 7. Generate
        generated_results = await self._generator.process_queue()

        return PipelineResult(
            total=total,
            passed_filter=passed_filter,
            high_priority=len(high),
            normal_priority=len(normal),
            generated=len(generated_results),
            rejected=rejected_reasons,
        )
