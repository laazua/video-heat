"""Tests for QueueManager — enqueue, dequeue, priority, FIFO, daily_count."""

import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.db.json_db import JSONDatabase
from app.hotspot.queue import QueueManager


# ── fixtures ──────────────────────────────────────────────────────────


@pytest.fixture
def db(tmp_path: Path) -> JSONDatabase:
    return JSONDatabase(str(tmp_path / "test_queue.json"))


@pytest.fixture
def queue(db: JSONDatabase) -> QueueManager:
    return QueueManager(db)


# ── enqueue tests ─────────────────────────────────────────────────────


class TestEnqueue:
    """enqueue() 应创建包含正确字段的队列记录。"""

    def test_creates_record_with_all_fields(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "AI新突破", 95.0, "high")
        assert item["hotspot_id"] == "hot-001"
        assert item["title"] == "AI新突破"
        assert item["score"] == 95.0
        assert item["priority"] == "high"
        assert item["status"] == "pending"
        assert "id" in item
        assert "created_at" in item
        assert "updated_at" in item

    def test_normal_priority(self, queue: QueueManager):
        item = queue.enqueue("hot-002", "科技新闻", 75.0, "normal")
        assert item["priority"] == "normal"
        assert item["status"] == "pending"

    def test_assigns_unique_ids(self, queue: QueueManager):
        item1 = queue.enqueue("hot-001", "热点A", 90.0, "high")
        item2 = queue.enqueue("hot-002", "热点B", 70.0, "normal")
        assert item1["id"] != item2["id"]


# ── dequeue tests ─────────────────────────────────────────────────────


class TestDequeue:
    """dequeue() 应遵循高优先优先、同优先级 FIFO 的规则。"""

    def test_returns_high_priority_before_normal(self, queue: QueueManager):
        queue.enqueue("hot-001", "普通热点", 70.0, "normal")
        queue.enqueue("hot-002", "高优热点", 90.0, "high")
        item = queue.dequeue()
        assert item is not None
        assert item["priority"] == "high"
        assert item["title"] == "高优热点"
        assert item["status"] == "generating"

    def test_returns_none_when_empty(self, queue: QueueManager):
        assert queue.dequeue() is None

    def test_returns_none_when_all_processing(self, queue: QueueManager):
        queue.enqueue("hot-001", "热点A", 70.0, "normal")
        queue.dequeue()  # takes it, sets to generating
        assert queue.dequeue() is None

    def test_fifo_within_same_priority(self, queue: QueueManager):
        item1 = queue.enqueue("hot-001", "热点A", 70.0, "normal")
        item2 = queue.enqueue("hot-002", "热点B", 75.0, "normal")
        item = queue.dequeue()
        assert item is not None
        assert item["id"] == item1["id"]
        assert item["title"] == "热点A"

    def test_fifo_across_multiple_normal_items(self, queue: QueueManager):
        items = []
        for i in range(3):
            items.append(queue.enqueue(f"hot-{i:03d}", f"热点{i}", 70.0, "normal"))
        for expected in items:
            got = queue.dequeue()
            assert got is not None
            assert got["id"] == expected["id"], f"Expected {expected['title']} first"
        assert queue.dequeue() is None

    def test_high_first_then_fifo_normal(self, queue: QueueManager):
        n1 = queue.enqueue("hot-001", "普通A", 70.0, "normal")
        n2 = queue.enqueue("hot-002", "普通B", 75.0, "normal")
        h1 = queue.enqueue("hot-003", "高优A", 90.0, "high")
        h2 = queue.enqueue("hot-004", "高优B", 95.0, "high")

        assert queue.dequeue()["id"] == h1["id"]
        assert queue.dequeue()["id"] == h2["id"]
        assert queue.dequeue()["id"] == n1["id"]
        assert queue.dequeue()["id"] == n2["id"]
        assert queue.dequeue() is None


# ── peek tests ────────────────────────────────────────────────────────


class TestPeek:
    """peek() 应返回下一个项但不改变状态。"""

    def test_peek_returns_next_item(self, queue: QueueManager):
        queue.enqueue("hot-001", "热点A", 70.0, "normal")
        queue.enqueue("hot-002", "高优热点", 90.0, "high")
        item = queue.peek()
        assert item is not None
        assert item["priority"] == "high"
        assert item["status"] == "pending"

    def test_peek_does_not_change_status(self, queue: QueueManager):
        queue.enqueue("hot-001", "热点A", 70.0, "normal")
        before = queue.peek()
        after = queue.peek()
        assert before["status"] == "pending"
        assert before["id"] == after["id"]

    def test_peek_returns_none_when_empty(self, queue: QueueManager):
        assert queue.peek() is None


# ── list tests ────────────────────────────────────────────────────────


class TestList:
    """list() 应返回队列项，支持按状态筛选。"""

    def test_list_all_items(self, queue: QueueManager):
        queue.enqueue("hot-001", "热点A", 90.0, "high")
        queue.enqueue("hot-002", "热点B", 70.0, "normal")
        items = queue.list()
        assert len(items) == 2

    def test_list_empty(self, queue: QueueManager):
        assert queue.list() == []

    def test_list_filter_by_status(self, queue: QueueManager):
        queue.enqueue("hot-001", "热点A", 90.0, "high")
        item2 = queue.enqueue("hot-002", "热点B", 70.0, "normal")
        queue.update_status(item2["id"], "completed")
        pending = queue.list(status="pending")
        assert len(pending) == 1
        completed = queue.list(status="completed")
        assert len(completed) == 1

    def test_list_returns_all_statuses_without_filter(self, queue: QueueManager):
        a = queue.enqueue("hot-001", "热点A", 90.0, "high")
        b = queue.enqueue("hot-002", "热点B", 70.0, "normal")
        queue.update_status(a["id"], "completed")
        items = queue.list()
        assert len(items) == 2


# ── update_status tests ───────────────────────────────────────────────


class TestUpdateStatus:
    """update_status() 应正确修改队列项的状态。"""

    def test_update_status_success(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        updated = queue.update_status(item["id"], "completed")
        assert updated is not None
        assert updated["status"] == "completed"

    def test_update_status_persists_in_db(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        queue.update_status(item["id"], "completed")
        items = queue.list(status="completed")
        assert len(items) == 1
        assert items[0]["id"] == item["id"]

    def test_update_status_returns_none_for_invalid_id(self, queue: QueueManager):
        assert queue.update_status("invalid", "completed") is None

    def test_update_status_sets_updated_at(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        original_updated_at = str(item["updated_at"])  # 复制值，避免引用同一对象
        time.sleep(0.01)  # 保证时间戳不同
        updated = queue.update_status(item["id"], "failed")
        assert updated is not None
        assert updated["updated_at"] != original_updated_at

    def test_update_status_multiple_times(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        queue.update_status(item["id"], "generating")
        queue.update_status(item["id"], "completed")
        assert queue.list(status="completed")[0]["id"] == item["id"]


# ── daily_count tests ─────────────────────────────────────────────────


class TestDailyCount:
    """daily_count() 应统计当天已完成的任务数。"""

    def test_counts_completed_today(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        queue.update_status(item["id"], "completed")
        assert queue.daily_count() == 1

    def test_excludes_non_completed(self, queue: QueueManager):
        queue.enqueue("hot-001", "热点A", 90.0, "high")
        queue.enqueue("hot-002", "热点B", 70.0, "normal")
        assert queue.daily_count() == 0

    def test_counts_multiple_completed_today(self, queue: QueueManager):
        i1 = queue.enqueue("hot-001", "热点A", 90.0, "high")
        i2 = queue.enqueue("hot-002", "热点B", 85.0, "high")
        i3 = queue.enqueue("hot-003", "热点C", 70.0, "normal")
        queue.update_status(i1["id"], "completed")
        queue.update_status(i2["id"], "completed")
        queue.update_status(i3["id"], "failed")
        assert queue.daily_count() == 2

    def test_returns_zero_when_no_items(self, queue: QueueManager):
        assert queue.daily_count() == 0

    def test_excludes_old_completed_items(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        yesterday = (datetime.now() - timedelta(days=1)).isoformat()
        queue._db.update("queue", item["id"], {
            "status": "completed",
            "created_at": yesterday,
        })
        assert queue.daily_count() == 0

    def test_ignores_non_completed_old_items(self, queue: QueueManager):
        item = queue.enqueue("hot-001", "热点A", 90.0, "high")
        yesterday = (datetime.now() - timedelta(days=1)).isoformat()
        queue._db.update("queue", item["id"], {
            "status": "failed",
            "created_at": yesterday,
        })
        assert queue.daily_count() == 0
