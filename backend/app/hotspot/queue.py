"""QueueManager — 热点处理队列，支持优先级排序和 FIFO。"""

from datetime import datetime

from app.db.json_db import JSONDatabase


class QueueManager:
    """管理热点处理队列，支持高优先优先、同优先级 FIFO 排序。"""

    def __init__(self, db: JSONDatabase):
        self._db = db

    def enqueue(self, hotspot_id: str, title: str, score: float, priority: str) -> dict:
        """将热点加入队列。

        Args:
            hotspot_id: 热点标识。
            title: 热点标题。
            score: 优先级分数。
            priority: "high" 或 "normal"。

        Returns:
            创建的队列记录（含 id / created_at / updated_at）。
        """
        item = {
            "hotspot_id": hotspot_id,
            "title": title,
            "score": score,
            "priority": priority,
            "status": "pending",
        }
        return self._db.insert("queue", item)

    def dequeue(self) -> dict | None:
        """取出下一个待处理的热点。

        高优先级优先；同优先级下按入队时间 FIFO。
        返回的项 status 会被更新为 "generating"。

        Returns:
            队列项 dict，或 None（队列为空或全部在处理中）。
        """
        items = self._db._data.get("queue", [])
        pending = [it for it in items if it.get("status") == "pending"]
        if not pending:
            return None
        pending.sort(key=lambda x: (
            0 if x.get("priority") == "high" else 1,
            x.get("created_at", ""),
        ))
        item = pending[0]
        return self._db.update("queue", item["id"], {"status": "generating"})

    def peek(self) -> dict | None:
        """查看下一个待处理的热点，不改变状态。"""
        items = self._db._data.get("queue", [])
        pending = [it for it in items if it.get("status") == "pending"]
        if not pending:
            return None
        pending.sort(key=lambda x: (
            0 if x.get("priority") == "high" else 1,
            x.get("created_at", ""),
        ))
        return dict(pending[0])

    def list(self, status: str | None = None) -> list[dict]:
        """列出队列中的项。

        Args:
            status: 可选状态筛选（"pending" / "completed" / "failed" / "generating"）。

        Returns:
            按创建时间降序排列的队列项列表。
        """
        items = self._db._data.get("queue", [])
        if status:
            items = [it for it in items if it.get("status") == status]
        return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)

    def update_status(self, item_id: str, status: str) -> dict | None:
        """更新队列项的状态。"""
        return self._db.update("queue", item_id, {"status": status})

    def daily_count(self) -> int:
        """统计当天已完成的任务数。

        Returns:
            当天（基于 created_at）且 status 为 "completed" 的项数。
        """
        today = datetime.now().strftime("%Y-%m-%d")
        items = self._db._data.get("queue", [])
        return sum(
            1 for it in items
            if it.get("status") == "completed"
            and it.get("created_at", "").startswith(today)
        )
