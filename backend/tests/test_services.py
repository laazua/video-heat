import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from app.db.json_db import JSONDatabase
from app.services.video_service import VideoService
from app.services.hotspot_service import HotspotService
from app.services.compliance_service import ComplianceService


class TestVideoService:
    @pytest.fixture
    def db(self, tmp_path: Path) -> JSONDatabase:
        return JSONDatabase(str(tmp_path / "test.json"))

    @pytest.mark.asyncio
    async def test_create_video(self, db: JSONDatabase):
        svc = VideoService(db)
        with patch.object(svc._engine, "generate", AsyncMock(return_value=Path("/tmp/test.mp4"))):
            result = await svc.create("测试脚本。", "标题")
        assert result["status"] == "completed"
        assert result["title"] == "标题"
        assert result["video_path"] is not None

    @pytest.mark.asyncio
    async def test_create_video_failure(self, db: JSONDatabase):
        svc = VideoService(db)
        with patch.object(svc._engine, "generate", AsyncMock(side_effect=RuntimeError("渲染失败"))):
            result = await svc.create("测试脚本。", "标题")
        assert result["status"] == "failed"
        assert "渲染失败" in result["error_message"]

    def test_list_videos(self, db: JSONDatabase):
        svc = VideoService(db)
        db.insert("videos", {"title": "v1", "script": "s1", "status": "completed"})
        items = svc.list()
        assert len(items) == 1

    def test_get_video(self, db: JSONDatabase):
        svc = VideoService(db)
        inserted = db.insert("videos", {"title": "v1", "script": "s1", "status": "completed"})
        result = svc.get(inserted["id"])
        assert result is not None
        assert result["id"] == inserted["id"]

    def test_delete_video(self, tmp_path: Path, db: JSONDatabase):
        """验证删除同时清理视频文件"""
        video_path = tmp_path / "test.mp4"
        video_path.write_text("fake")
        inserted = db.insert("videos", {
            "title": "v1", "script": "s1", "status": "completed",
            "video_path": str(video_path),
        })
        svc = VideoService(db)
        assert svc.delete(inserted["id"]) is True
        assert video_path.exists() is False  # 文件被删除
        assert db.get("videos", inserted["id"]) is None


class TestHotspotService:
    @pytest.fixture
    def db(self, tmp_path: Path) -> JSONDatabase:
        return JSONDatabase(str(tmp_path / "hotspots.json"))

    def test_list_empty(self, db: JSONDatabase):
        svc = HotspotService(db)
        assert svc.list() == []

    def test_create_video_from_hotspot(self, db: JSONDatabase):
        hotspot = db.insert("hotspots", {
            "title": "热点测试",
            "热度": 1000000,
            "priority_score": 85.0,
        })
        svc = HotspotService(db)
        with patch.object(svc._video_service, "create", AsyncMock(return_value={"id": "v1", "status": "generating"})):
            result = svc.create_video(hotspot["id"])
        assert result is not None

    def test_create_video_nonexistent_hotspot(self, db: JSONDatabase):
        svc = HotspotService(db)
        with pytest.raises(ValueError, match="Hotspot not found"):
            svc.create_video("nonexistent")


class TestComplianceService:
    @pytest.fixture
    def db(self, tmp_path: Path) -> JSONDatabase:
        return JSONDatabase(str(tmp_path / "compliance.json"))

    @pytest.mark.asyncio
    async def test_check_video(self, db: JSONDatabase):
        inserted = db.insert("videos", {
            "title": "v1", "script": "s1", "status": "completed",
            "video_path": "/tmp/test.mp4",
        })
        svc = ComplianceService(db)
        result = svc.check_video(inserted["id"])
        assert "passed" in result
        assert "checks" in result

    def test_check_nonexistent_video(self, db: JSONDatabase):
        svc = ComplianceService(db)
        with pytest.raises(ValueError, match="Video not found"):
            svc.check_video("nonexistent")
