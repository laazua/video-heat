import logging
from pathlib import Path
from app.db.json_db import JSONDatabase
from app.video.engine import VideoEngine
from app.config import settings

logger = logging.getLogger(__name__)


class VideoService:
    """视频生成业务逻辑"""

    def __init__(self, db: JSONDatabase):
        self._db = db
        self._engine = VideoEngine({
            "cache_dir": settings.cache_dir,
            "music_dir": settings.music_dir,
            "tts_provider": settings.tts_provider,
            "unsplash_key": settings.unsplash_key,
        })

    async def create(self, script: str, title: str = "") -> dict:
        """异步生成视频并记录"""
        record = self._db.insert("videos", {
            "title": title or script[:30],
            "script": script,
            "status": "generating",
            "video_path": None,
            "duration": None,
            "error_message": None,
        })
        try:
            output_dir = Path(settings.video_output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"{record['id']}.mp4"
            result = await self._engine.generate(script, output_path)
            self._db.update("videos", record["id"], {
                "status": "completed",
                "video_path": str(result),
            })
            logger.info("Video %s generated successfully", record["id"])
        except Exception as e:
            logger.error("Video %s generation failed: %s", record["id"], e)
            self._db.update("videos", record["id"], {
                "status": "failed",
                "error_message": str(e),
            })
        result = self._db.get("videos", record["id"])
        return result

    def list(self, skip: int = 0, limit: int = 20) -> list[dict]:
        return self._db.list("videos", skip=skip, limit=limit)

    def get(self, video_id: str) -> dict | None:
        return self._db.get("videos", video_id)

    def delete(self, video_id: str) -> bool:
        video = self._db.get("videos", video_id)
        if video and video.get("video_path"):
            Path(video["video_path"]).unlink(missing_ok=True)
        return self._db.delete("videos", video_id)
