"""AutoGenerator — 自动处理热点生成队列。"""

import logging

from app.db.json_db import JSONDatabase
from app.hotspot.queue import QueueManager
from app.services.video_service import VideoService

logger = logging.getLogger(__name__)


class AutoGenerator:
    """自动处理热点生成队列，每日不超过 3 条。"""

    def __init__(self, db: JSONDatabase, video_service: VideoService):
        self._db = db
        self._video_service = video_service
        self._queue = QueueManager(db)

    async def process_queue(self) -> list[dict]:
        """依次处理队列中的所有待处理项。

        循环 dequeue → process_item，直到队列为空或 daily_count >= 3。

        Returns:
            处理结果的列表，每项为 process_item 的返回值。
        """
        results: list[dict] = []
        while True:
            if self._queue.daily_count() >= 3:
                break
            item = self._queue.dequeue()
            if item is None:
                break
            result = await self.process_item(item)
            results.append(result)
        return results

    async def process_item(self, item: dict) -> dict:
        """处理单个队列项：生成视频并更新状态。

        Args:
            item: 队列项 dict（必须包含 "id" 和 "title"）。

        Returns:
            包含处理结果的 dict，包含 status / video 或 error 字段。
        """
        script = (
            f"今天我们来聊聊热点话题——{item['title']}。"
            f"这件事在网上引发了广泛关注。"
            f"很多网友都在讨论这个话题。"
            f"业内专家也对此发表了自己的看法。"
            f"接下来让我们深入了解事情的来龙去脉。"
        )
        try:
            video = await self._video_service.create(script, title=item["title"])
            updated = self._queue.update_status(item["id"], "completed")
            logger.info("Item %s completed successfully", item["id"])
            return {"id": item["id"], "status": "completed", "video": video, "item": updated}
        except Exception as e:
            logger.error("Item %s failed: %s", item["id"], e)
            self._queue.update_status(item["id"], "failed")
            return {"id": item["id"], "status": "failed", "error": str(e), "item": item}
