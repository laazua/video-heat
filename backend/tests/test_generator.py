"""Tests for AutoGenerator — queue processing, daily limit, status updates."""

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.db.json_db import JSONDatabase
from app.hotspot.generator import AutoGenerator
from app.hotspot.queue import QueueManager
from app.services.video_service import VideoService


# ── fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def db(tmp_path: Path) -> JSONDatabase:
    return JSONDatabase(str(tmp_path / "test_generator.json"))


@pytest.fixture
def queue(db: JSONDatabase) -> QueueManager:
    return QueueManager(db)


@pytest.fixture
def video_service(db: JSONDatabase) -> VideoService:
    svc = VideoService(db)
    # 默认 mock engine.generate 成功
    svc._engine.generate = AsyncMock(return_value=Path("/tmp/test.mp4"))
    return svc


@pytest.fixture
def generator(db: JSONDatabase, video_service: VideoService) -> AutoGenerator:
    return AutoGenerator(db, video_service)


# ── process_queue tests ──────────────────────────────────────────────


class TestProcessQueue:
    """process_queue() 应正确处理队列中的待处理项。"""

    @pytest.mark.asyncio
    async def test_processes_high_priority_first(
        self, queue: QueueManager, generator: AutoGenerator
    ):
        """高优先级项应先于普通优先级项处理。"""
        queue.enqueue("hot-001", "普通热点", 70.0, "normal")
        queue.enqueue("hot-002", "高优热点", 90.0, "high")

        results = await generator.process_queue()

        assert len(results) == 2
        assert results[0]["status"] == "completed"
        # 高优热点应先处理
        item0 = queue.list(status="completed")[0]
        # 由于 process_queue 从高优先开始，第一个被处理后 status 变为 completed
        completed = queue.list(status="completed")
        assert len(completed) == 2
        # 验证高优热点先完成（created_at 更晚但 priority 更高）
        high_items = [it for it in completed if it["priority"] == "high"]
        normal_items = [it for it in completed if it["priority"] == "normal"]
        assert len(high_items) == 1
        assert len(normal_items) == 1
        # 高优项的 created_at 应早于普通项（因为后入队），但在完成列表里它应该排在前面
        # 实际上由于 completed 列表按 created_at 降序排列，普通热点先入队所以先出现
        # 因此更可靠的验证是检查 process_queue 先处理了高优
        assert results[0]["id"] == high_items[0]["id"]

    @pytest.mark.asyncio
    async def test_stops_when_empty(self, generator: AutoGenerator):
        """空队列应返回空列表。"""
        results = await generator.process_queue()
        assert results == []

    @pytest.mark.asyncio
    async def test_respects_daily_count_limit(
        self, db: JSONDatabase, queue: QueueManager, generator: AutoGenerator
    ):
        """每日不超过 3 条限制。"""
        # 入队 5 个项
        items = []
        for i in range(5):
            items.append(queue.enqueue(f"hot-{i:03d}", f"热点{i}", 85.0, "high"))

        results = await generator.process_queue()

        assert len(results) == 3  # 最多处理 3 个
        # 验证只有 3 个被标记为 completed
        completed = queue.list(status="completed")
        assert len(completed) == 3
        # 剩余 2 个仍为 pending
        pending = queue.list(status="pending")
        assert len(pending) == 2
        # 没被处理的项状态不变
        for item in pending:
            assert item["status"] == "pending"

    @pytest.mark.asyncio
    async def test_honors_remaining_daily_quota(
        self, db: JSONDatabase, queue: QueueManager, generator: AutoGenerator
    ):
        """如果当天已完成 1 条，应只再处理 2 条。"""
        # 先完成 1 条
        i1 = queue.enqueue("hot-001", "已完成", 85.0, "high")
        queue.update_status(i1["id"], "completed")
        # 再入队 3 条待处理
        for i in range(3):
            queue.enqueue(f"hot-{i+2:03d}", f"热点{i+2}", 85.0, "high")

        results = await generator.process_queue()

        # 1 条已用，剩余额度 2
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_stops_when_daily_count_reached_midway(
        self, db: JSONDatabase, queue: QueueManager, generator: AutoGenerator
    ):
        """如果处理过程中达到每日上限，应停止处理剩余项。"""
        # 先完成 2 条
        for i in range(2):
            item = queue.enqueue(f"hot-{i:03d}", f"已完成{i}", 85.0, "high")
            queue.update_status(item["id"], "completed")
        # 再入队 3 条
        items = []
        for i in range(3):
            items.append(queue.enqueue(f"hot-{i+2:03d}", f"热点{i+2}", 85.0, "high"))

        results = await generator.process_queue()

        # 已用 2，还能处理 1 条
        assert len(results) == 1
        completed = queue.list(status="completed")
        assert len(completed) == 3  # 原来的 2 + 新处理的 1
        pending = queue.list(status="pending")
        assert len(pending) == 2


# ── process_item tests ───────────────────────────────────────────────


class TestProcessItem:
    """process_item() 应正确调用视频生成并更新状态。"""

    @pytest.mark.asyncio
    async def test_marks_completed_on_success(
        self, queue: QueueManager, generator: AutoGenerator
    ):
        """成功生成视频后状态应变为 completed。"""
        item = queue.enqueue("hot-001", "测试热点", 85.0, "high")

        result = await generator.process_item(item)

        assert result["status"] == "completed"
        assert "video" in result
        # 验证数据库中状态已更新
        updated = queue.list(status="completed")
        assert len(updated) == 1
        assert updated[0]["id"] == item["id"]

    @pytest.mark.asyncio
    async def test_marks_failed_on_exception(
        self, db: JSONDatabase, queue: QueueManager, generator: AutoGenerator
    ):
        """视频生成失败后状态应变为 failed。"""
        # 让 video_service.create 抛出异常
        generator._video_service.create = AsyncMock(
            side_effect=RuntimeError("生成失败")
        )
        item = queue.enqueue("hot-001", "失败热点", 85.0, "high")

        result = await generator.process_item(item)

        assert result["status"] == "failed"
        assert "生成失败" in result["error"]
        # 验证数据库中状态已更新
        failed = queue.list(status="failed")
        assert len(failed) == 1
        assert failed[0]["id"] == item["id"]

    @pytest.mark.asyncio
    async def test_generates_script_with_title(
        self, queue: QueueManager, generator: AutoGenerator
    ):
        """process_item 应使用指定格式生成脚本。"""
        generator._video_service.create = AsyncMock(
            return_value={"id": "v1", "status": "completed"}
        )
        item = queue.enqueue("hot-001", "AI新突破", 90.0, "high")

        await generator.process_item(item)

        generator._video_service.create.assert_called_once_with(
            "今天我们来聊聊热点话题——AI新突破。"
            "这件事在网上引发了广泛关注。"
            "很多网友都在讨论这个话题。"
            "业内专家也对此发表了自己的看法。"
            "接下来让我们深入了解事情的来龙去脉。",
            title="AI新突破"
        )

    @pytest.mark.asyncio
    async def test_handles_missing_video_service(
        self, queue: QueueManager, generator: AutoGenerator
    ):
        """当 video_service 不可用时应标记为 failed。"""
        generator._video_service.create = AsyncMock(
            side_effect=ConnectionError("服务不可用")
        )
        item = queue.enqueue("hot-001", "故障热点", 85.0, "high")

        result = await generator.process_item(item)

        assert result["status"] == "failed"
        assert "服务不可用" in result["error"]
