from pathlib import Path

from app.db.json_db import JSONDatabase
from app.video.compliance import ComplianceChecker


class ComplianceService:
    """合规检查业务逻辑"""

    def __init__(self, db: JSONDatabase):
        self._db = db
        self._checker = ComplianceChecker()

    def check_video(self, video_id: str) -> dict:
        """对指定视频执行合规检查"""
        video = self._db.get("videos", video_id)
        if not video:
            raise ValueError("Video not found")
        video_path = video.get("video_path")
        result = self._checker.check(Path(video_path) if video_path else Path(""))
        return {
            "video_id": video_id,
            "passed": result.passed,
            "issues": result.issues,
            "checks": result.checks,
        }
