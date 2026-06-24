import pytest
from datetime import datetime
from pydantic import ValidationError
from app.schemas.video import VideoCreateRequest, VideoResponse
from app.schemas.common import PaginatedResponse
from app.schemas.hotspot import HotspotResponse


class TestVideoSchemas:
    def test_video_create_request(self):
        req = VideoCreateRequest(script="测试脚本。")
        assert req.script == "测试脚本。"
        assert req.title is None

    def test_video_create_request_with_title(self):
        req = VideoCreateRequest(script="测试。", title="标题")
        assert req.title == "标题"

    def test_video_create_request_empty_script_fails(self):
        with pytest.raises(ValidationError):
            VideoCreateRequest(script="")

    def test_video_response(self):
        now = datetime.now()
        resp = VideoResponse(
            id="abc123",
            title="测试视频",
            script="内容",
            status="completed",
            video_path="./output/abc.mp4",
            duration=30.0,
            created_at=now,
            updated_at=now,
        )
        assert resp.id == "abc123"
        assert resp.status == "completed"
        assert resp.duration == 30.0


class TestCommonSchemas:
    def test_paginated_response(self):
        resp = PaginatedResponse(total=2, items=[{"id": "1"}, {"id": "2"}])
        assert resp.total == 2
        assert len(resp.items) == 2


class TestHotspotSchemas:
    def test_hotspot_response(self):
        now = datetime.now()
        hs = HotspotResponse(
            id="h1", title="热点标题", priority_score=85.0, created_at=now
        )
        assert hs.title == "热点标题"
        assert hs.priority_score == 85.0
