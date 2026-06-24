import logging
from app.db.json_db import JSONDatabase
from app.services.video_service import VideoService

logger = logging.getLogger(__name__)


class HotspotService:
    """热点业务逻辑（Phase 1 存根）"""

    def __init__(self, db: JSONDatabase):
        self._db = db
        self._video_service = VideoService(db)

    def list(self, skip: int = 0, limit: int = 20) -> list[dict]:
        return self._db.list("hotspots", skip=skip, limit=limit)

    def create_video(self, hotspot_id: str) -> dict:
        """从热点创建视频"""
        hotspot = self._db.get("hotspots", hotspot_id)
        if not hotspot:
            raise ValueError("Hotspot not found")
        # 异步创建视频（实际项目需 await）
        import asyncio
        result = asyncio.run(self._video_service.create(hotspot.get("title", "")))
        return result
