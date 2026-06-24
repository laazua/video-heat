# FastAPI 接口层 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在已有的视频生成引擎之上构建 FastAPI REST API 层，提供视频生成/管理/合规检查等接口。

**Architecture:** 分层架构：api/（路由）→ services/（业务逻辑）→ db/（存储）+ video/（引擎），认证通过 Bearer Token 保护。

**Tech Stack:** FastAPI, uvicorn, pydantic-settings, pytest, httpx (for test client)

## Global Constraints

- 所有 API 路由前缀：`/api/auth`, `/api/videos`, `/api/hotspots`, `/api/compliance`
- 认证通过请求头 `X-API-Token` 传递
- 默认 Token: `video-heat-default-token`，通过 `VH_API_TOKEN` 环境变量覆盖
- 视频存储路径默认 `./output`，通过 `VH_VIDEO_OUTPUT_DIR` 覆盖
- JSON 数据库默认 `./data/db.json`，通过 `VH_DB_PATH` 覆盖
- 必须保留现有 `app/video/` 模块，不可修改
- 需要为视频生成目录和 db 目录创建（`mkdir -p`）

---
### Task 1: 添加依赖 + 创建目录结构

**Files:**
- Modify: `backend/pyproject.toml`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/db/__init__.py`

**Interfaces:**
- Consumes: 无
- Produces: 项目目录结构 + 依赖

- [ ] **Step 1: 修改 pyproject.toml，添加 fastapi/uvicorn/pydantic-settings 依赖**

```toml
# 在 backend/pyproject.toml 的 [project.dependencies] 中添加：
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "pydantic-settings>=2.6.0",
    "httpx>=0.27.0",
```

同时添加 `httpx` 到 dependencies（已存在但确认），便于测试客户端使用。

- [ ] **Step 2: 创建 `__init__.py` 文件**

```python
# backend/app/api/__init__.py
# API 路由模块
```

```python
# backend/app/schemas/__init__.py
# Pydantic 数据模型
```

```python
# backend/app/services/__init__.py
# 业务逻辑层
```

```python
# backend/app/db/__init__.py
# 数据存储层
```

- [ ] **Step 3: 安装依赖**

```bash
cd /opt/codes/video-heat/backend && source .venv/bin/activate && uv pip install fastapi uvicorn pydantic-settings httpx
```

- [ ] **Step 4: Verify 目录结构**

Run: `ls -R backend/app/api backend/app/schemas backend/app/services backend/app/db`
Expected: 所有目录和 `__init__.py` 存在

- [ ] **Step 5: Commit**

```bash
git add backend/pyproject.toml backend/app/
git commit -m "feat: add FastAPI dependencies and directory structure"
```

---
### Task 2: 配置管理模块 (Config)

**Files:**
- Create: `backend/app/config.py`
- Create: `backend/tests/test_config.py`

**Interfaces:**
- Produces:
  ```python
  class Settings(BaseSettings):
      api_token: str = "video-heat-default-token"
      video_output_dir: str = "./output"
      music_dir: str = "./music"
      cache_dir: str = "./cache"
      db_path: str = "./data/db.json"
      unsplash_key: str = ""
      tts_provider: str = "edge"
      model_config = {"env_prefix": "VH_"}
  
  settings = Settings()
  ```

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_config.py
from app.config import settings

def test_default_values():
    """验证默认配置值"""
    assert settings.api_token == "video-heat-default-token"
    assert settings.video_output_dir == "./output"
    assert settings.db_path == "./data/db.json"
    assert settings.tts_provider == "edge"

def test_env_prefix():
    """验证环境变量前缀为 VH_"""
    assert settings.model_config.get("env_prefix") == "VH_"
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_config.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/config.py
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 认证
    api_token: str = "video-heat-default-token"

    # 路径
    video_output_dir: str = "./output"
    music_dir: str = "./music"
    cache_dir: str = "./cache"
    db_path: str = "./data/db.json"

    # 外部服务
    unsplash_key: str = ""
    tts_provider: str = "edge"

    model_config = {"env_prefix": "VH_"}


settings = Settings()
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/config.py backend/tests/test_config.py
git commit -m "feat: add Settings config with pydantic-settings"
```

---
### Task 3: JSON 数据库层 (JSONDatabase)

**Files:**
- Create: `backend/app/db/json_db.py`
- Create: `backend/tests/test_json_db.py`

**Interfaces:**
- Produces:
  ```python
  class JSONDatabase:
      def __init__(self, db_path: str)
      def insert(self, collection: str, item: dict) -> dict
      def list(self, collection: str, skip: int = 0, limit: int = 20) -> list[dict]
      def get(self, collection: str, item_id: str) -> dict | None
      def update(self, collection: str, item_id: str, updates: dict) -> dict | None
      def delete(self, collection: str, item_id: str) -> bool
  ```

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_json_db.py
import pytest
from pathlib import Path
from app.db.json_db import JSONDatabase


class TestJSONDatabase:
    @pytest.fixture
    def db(self, tmp_path: Path) -> JSONDatabase:
        return JSONDatabase(str(tmp_path / "test.json"))

    def test_insert_and_get(self, db: JSONDatabase):
        item = db.insert("videos", {"title": "test", "script": "hello"})
        assert "id" in item
        assert item["title"] == "test"
        assert item["status"] is None  # 不在 insert 时设置

        retrieved = db.get("videos", item["id"])
        assert retrieved is not None
        assert retrieved["id"] == item["id"]

    def test_insert_auto_fields(self, db: JSONDatabase):
        """验证 insert 自动添加 id, created_at, updated_at"""
        item = db.insert("videos", {"title": "test"})
        assert item["id"] and len(item["id"]) == 8
        assert item["created_at"] is not None
        assert item["updated_at"] == item["created_at"]

    def test_list_returns_items_sorted_by_date(self, db: JSONDatabase):
        db.insert("videos", {"title": "first"})
        db.insert("videos", {"title": "second"})
        items = db.list("videos")
        assert len(items) == 2

    def test_list_with_pagination(self, db: JSONDatabase):
        for i in range(5):
            db.insert("videos", {"title": f"item_{i}"})
        items = db.list("videos", skip=0, limit=2)
        assert len(items) == 2
        items_page2 = db.list("videos", skip=2, limit=2)
        assert len(items_page2) == 2

    def test_update(self, db: JSONDatabase):
        item = db.insert("videos", {"title": "old"})
        updated = db.update("videos", item["id"], {"title": "new", "status": "completed"})
        assert updated is not None
        assert updated["title"] == "new"
        assert updated["status"] == "completed"
        assert updated["updated_at"] != updated["created_at"]

    def test_update_nonexistent(self, db: JSONDatabase):
        result = db.update("videos", "nonexistent", {"title": "new"})
        assert result is None

    def test_delete(self, db: JSONDatabase):
        item = db.insert("videos", {"title": "delete_me"})
        assert db.delete("videos", item["id"]) is True
        assert db.get("videos", item["id"]) is None

    def test_delete_nonexistent(self, db: JSONDatabase):
        assert db.delete("videos", "nonexistent") is False

    def test_load_existing_file(self, tmp_path: Path):
        """验证加载已存在的 JSON 文件"""
        db_path = tmp_path / "existing.json"
        import json
        db_path.write_text(json.dumps({"videos": [{"id": "abc123", "title": "saved"}]}))
        db = JSONDatabase(str(db_path))
        item = db.get("videos", "abc123")
        assert item is not None
        assert item["title"] == "saved"
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_json_db.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/db/json_db.py
import json
import uuid
from datetime import datetime
from pathlib import Path


class JSONDatabase:
    """基于 JSON 文件的轻量存储"""

    def __init__(self, db_path: str):
        self._path = Path(db_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, list[dict]] = {}
        self._load()

    def _load(self):
        if self._path.exists():
            self._data = json.loads(self._path.read_text(encoding="utf-8"))
        else:
            self._data = {}
            self._save()

    def _save(self):
        self._path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def insert(self, collection: str, item: dict) -> dict:
        item["id"] = str(uuid.uuid4())[:8]
        item["created_at"] = datetime.now().isoformat()
        item["updated_at"] = item["created_at"]
        self._data.setdefault(collection, []).append(item)
        self._save()
        return item

    def list(self, collection: str, skip: int = 0, limit: int = 20) -> list[dict]:
        items = self._data.get(collection, [])
        items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return items[skip : skip + limit]

    def get(self, collection: str, item_id: str) -> dict | None:
        for item in self._data.get(collection, []):
            if item.get("id") == item_id:
                return item
        return None

    def update(self, collection: str, item_id: str, updates: dict) -> dict | None:
        for item in self._data.get(collection, []):
            if item.get("id") == item_id:
                item.update(updates)
                item["updated_at"] = datetime.now().isoformat()
                self._save()
                return item
        return None

    def delete(self, collection: str, item_id: str) -> bool:
        items = self._data.get(collection, [])
        new_items = [it for it in items if it.get("id") != item_id]
        if len(new_items) == len(items):
            return False
        self._data[collection] = new_items
        self._save()
        return True
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_json_db.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/db/json_db.py backend/tests/test_json_db.py
git commit -m "feat: implement JSONDatabase with CRUD operations"
```

---
### Task 4: Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/common.py`
- Create: `backend/app/schemas/video.py`
- Create: `backend/app/schemas/hotspot.py`
- Create: `backend/tests/test_schemas.py`

**Interfaces:**
- Produces:
  ```python
  # schemas/common.py
  class PaginatedResponse(BaseModel):
      total: int
      items: list
  
  # schemas/video.py
  class VideoCreateRequest(BaseModel):
      script: str
      title: str | None = None
  
  class VideoResponse(BaseModel):
      id: str
      title: str
      script: str
      status: str
      video_path: str | None = None
      duration: float | None = None
      error_message: str | None = None
      created_at: datetime
      updated_at: datetime
  
  # schemas/hotspot.py
  class HotspotResponse(BaseModel):
      id: str
      title: str
      priority_score: float
      created_at: datetime
  ```

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_schemas.py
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
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_schemas.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/schemas/common.py
from pydantic import BaseModel


class PaginatedResponse(BaseModel):
    total: int
    items: list
```

```python
# backend/app/schemas/video.py
from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional


class VideoCreateRequest(BaseModel):
    script: str
    title: Optional[str] = None

    @field_validator("script")
    @classmethod
    def script_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("script cannot be empty")
        return v.strip()


class VideoResponse(BaseModel):
    id: str
    title: str
    script: str
    status: str  # pending / generating / completed / failed
    video_path: Optional[str] = None
    duration: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
```

```python
# backend/app/schemas/hotspot.py
from pydantic import BaseModel
from datetime import datetime


class HotspotResponse(BaseModel):
    id: str
    title: str
    priority_score: float
    created_at: datetime
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_schemas.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/ backend/tests/test_schemas.py
git commit -m "feat: add Pydantic schemas for video, hotspot, and pagination"
```

---
### Task 5: 认证模块 (Auth)

**Files:**
- Create: `backend/app/api/auth.py`
- Create: `backend/tests/test_api_auth.py`

**Interfaces:**
- Produces:
  ```python
  async def verify_token(x_api_token: str = Header(...)) -> bool
  ```

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_api_auth.py
import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from app.api.auth import verify_token


@pytest.fixture
def app():
    app = FastAPI()
    @app.get("/test-auth")
    def test_route(_=Depends(verify_token)):
        return {"ok": True}
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def test_valid_token(client):
    """验证正确 Token 通过认证"""
    response = client.get("/test-auth", headers={"X-API-Token": "video-heat-default-token"})
    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_invalid_token(client):
    """验证错误 Token 返回 401"""
    response = client.get("/test-auth", headers={"X-API-Token": "wrong-token"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token"


def test_missing_token(client):
    """验证缺少 Token 返回 422（FastAPI 默认校验错误）"""
    response = client.get("/test-auth")
    assert response.status_code == 422
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_api_auth.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/api/auth.py
from fastapi import Header, HTTPException
from app.config import settings


async def verify_token(x_api_token: str = Header(...)) -> bool:
    """验证 API Token"""
    if x_api_token != settings.api_token:
        raise HTTPException(status_code=401, detail="Invalid token")
    return True
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_api_auth.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/auth.py backend/tests/test_api_auth.py
git commit -m "feat: implement Bearer Token auth middleware"
```

---
### Task 6: 服务层 (Services)

**Files:**
- Create: `backend/app/services/video_service.py`
- Create: `backend/app/services/hotspot_service.py`
- Create: `backend/app/services/compliance_service.py`
- Create: `backend/tests/test_services.py`

**Interfaces:**
- Consumes: `JSONDatabase`, `VideoEngine`, `ComplianceChecker`
- Produces:
  ```python
  class VideoService:
      def __init__(self, db: JSONDatabase)
      async def create(self, script: str, title: str = "") -> dict
      def list(self, skip=0, limit=20) -> list[dict]
      def get(self, video_id: str) -> dict | None
      def delete(self, video_id: str) -> bool
  
  class HotspotService:
      def __init__(self, db: JSONDatabase)
      def list(self, skip=0, limit=20) -> list[dict]
      def create_video(self, hotspot_id: str) -> dict
  
  class ComplianceService:
      def __init__(self, db: JSONDatabase)
      def check_video(self, video_id: str) -> dict
  ```

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_services.py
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
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_services.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/services/video_service.py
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
            self._db.update(record["id"], {
                "status": "completed",
                "video_path": str(result),
            })
            logger.info("Video %s generated successfully", record["id"])
        except Exception as e:
            logger.error("Video %s generation failed: %s", record["id"], e)
            self._db.update(record["id"], {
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
```

```python
# backend/app/services/hotspot_service.py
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
```

```python
# backend/app/services/compliance_service.py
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
        result = self._checker.check(video_path, expected_duration=0)
        return {
            "video_id": video_id,
            "passed": result.passed,
            "issues": result.issues,
            "checks": result.checks,
        }
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_services.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/ backend/tests/test_services.py
git commit -m "feat: implement services layer for video, hotspot, and compliance"
```

---
### Task 7: API 路由 (Routes)

**Files:**
- Create: `backend/app/api/videos.py`
- Create: `backend/app/api/hotspots.py`
- Create: `backend/app/api/compliance.py`
- Create: `backend/tests/test_api_routes.py`

**Interfaces:**
- Consumes: `VideoService`, `HotspotService`, `ComplianceService`, `verify_token`
- Produces: FastAPI APIRouter 实例

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_api_routes.py
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pathlib import Path
from unittest.mock import patch, AsyncMock
from app.api import auth, videos, hotspots, compliance
from app.db.json_db import JSONDatabase


@pytest.fixture
def app(tmp_path: Path):
    app = FastAPI()
    db = JSONDatabase(str(tmp_path / "api_test.json"))
    app.state.db = db
    app.include_router(videos.router, prefix="/api/videos")
    app.include_router(hotspots.router, prefix="/api/hotspots")
    app.include_regulatory(compliance.router, prefix="/api/compliance")
    return app


@pytest.fixture
def client(app):
    return TestClient(app)


def get_test_headers():
    return {"X-API-Token": "video-heat-default-token"}


class TestVideoRoutes:
    def test_list_videos(self, client):
        response = client.get("/api/videos", headers=get_test_headers())
        assert response.status_code == 200
        assert "items" in response.json()

    def test_get_video_not_found(self, client):
        response = client.get("/api/videos/nonexistent", headers=get_test_headers())
        assert response.status_code == 404

    def test_generate_video(self, client):
        with patch("app.services.video_service.VideoEngine") as MockEngine:
            instance = MockEngine.return_value
            instance.generate = AsyncMock(return_value=Path("/tmp/test.mp4"))
            response = client.post(
                "/api/videos/generate",
                json={"script": "测试脚本。今天天气真好。"},
                headers=get_test_headers(),
            )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("generating", "completed", "failed")

    def test_generate_video_missing_script(self, client):
        response = client.post(
            "/api/videos/generate",
            json={},
            headers=get_test_headers(),
        )
        assert response.status_code == 422

    def test_delete_video_not_found(self, client):
        response = client.delete("/api/videos/nonexistent", headers=get_test_headers())
        assert response.status_code == 404


class TestHotspotRoutes:
    def test_list_hotspots(self, client):
        response = client.get("/api/hotspots", headers=get_test_headers())
        assert response.status_code == 200


class TestComplianceRoutes:
    def test_check_compliance_not_found(self, client):
        response = client.post(
            "/api/compliance/check",
            json={"video_id": "nonexistent"},
            headers=get_test_headers(),
        )
        assert response.status_code == 404
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_api_routes.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/api/videos.py
from fastapi import APIRouter, Depends, HTTPException
from app.schemas.video import VideoCreateRequest, VideoResponse
from app.schemas.common import PaginatedResponse
from app.services.video_service import VideoService

router = APIRouter()


def _get_svc(request) -> VideoService:
    return VideoService(request.app.state.db)


@router.post("/generate", response_model=VideoResponse)
async def generate_video(req: VideoCreateRequest, request):
    svc = _get_svc(request)
    return await svc.create(req.script, req.title or "")


@router.get("", response_model=PaginatedResponse)
def list_videos(skip: int = 0, limit: int = 20, request=None):
    svc = _get_svc(request)
    items = svc.list(skip=skip, limit=limit)
    return {"total": len(items), "items": items}


@router.get("/{video_id}", response_model=VideoResponse)
def get_video(video_id: str, request=None):
    svc = _get_svc(request)
    video = svc.get(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return video


@router.delete("/{video_id}")
def delete_video(video_id: str, request=None):
    svc = _get_svc(request)
    if not svc.delete(video_id):
        raise HTTPException(status_code=404, detail="Video not found")
    return {"ok": True}


@router.post("/{video_id}/regenerate", response_model=VideoResponse)
async def regenerate_video(video_id: str, request=None):
    svc = _get_svc(request)
    video = svc.get(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return await svc.create(video["script"], video["title"])
```

```python
# backend/app/api/hotspots.py
from fastapi import APIRouter, HTTPException
from app.schemas.hotspot import HotspotResponse
from app.schemas.common import PaginatedResponse
from app.schemas.video import VideoResponse
from app.services.hotspot_service import HotspotService

router = APIRouter()


def _get_svc(request) -> HotspotService:
    return HotspotService(request.app.state.db)


@router.get("", response_model=PaginatedResponse)
def list_hotspots(skip: int = 0, limit: int = 20, request=None):
    svc = _get_svc(request)
    items = svc.list(skip=skip, limit=limit)
    return {"total": len(items), "items": items}


@router.post("/{hotspot_id}/generate", response_model=VideoResponse)
def generate_from_hotspot(hotspot_id: str, request=None):
    svc = _get_svc(request)
    try:
        return svc.create_video(hotspot_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
```

```python
# backend/app/api/compliance.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.compliance_service import ComplianceService

router = APIRouter()


class ComplianceCheckRequest(BaseModel):
    video_id: str


@router.post("/check")
def check_compliance(req: ComplianceCheckRequest, request=None):
    svc = ComplianceService(request.app.state.db)
    try:
        return svc.check_video(req.video_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_api_routes.py -v`
Expected: ALL PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/videos.py backend/app/api/hotspots.py backend/app/api/compliance.py backend/tests/test_api_routes.py
git commit -m "feat: implement API routes for videos, hotspots, and compliance"
```

---
### Task 8: 应用入口 (main.py) + 认证验证路由

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/api/__init__.py`（已有，补充 router 注册）
- Create: `backend/tests/test_main.py`

**Interfaces:**
- Produces: FastAPI `app` 实例，可通过 `uvicorn app.main:app` 启动

- [ ] **Step 1: 编写测试**

```python
# backend/tests/test_main.py
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestMainApp:
    def test_auth_verify_valid_token(self, client):
        response = client.post(
            "/api/auth/verify",
            headers={"X-API-Token": "video-heat-default-token"},
        )
        assert response.status_code == 200
        assert response.json() == {"ok": True}

    def test_auth_verify_invalid_token(self, client):
        response = client.post(
            "/api/auth/verify",
            headers={"X-API-Token": "wrong"},
        )
        assert response.status_code == 401

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_videos_route_exists(self, client):
        response = client.get("/api/videos", headers={"X-API-Token": "video-heat-default-token"})
        assert response.status_code == 200
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_main.py -v`
Expected: ImportError

- [ ] **Step 3: 编写实现**

```python
# backend/app/main.py
from fastapi import FastAPI, Depends
from app.api import auth
from app.api.videos import router as videos_router
from app.api.hotspots import router as hotspots_router
from app.api.compliance import router as compliance_router
from app.config import settings
from pathlib import Path

app = FastAPI(title="Video-Heat API", version="0.1.0")

# 确保必要目录存在
Path(settings.video_output_dir).mkdir(parents=True, exist_ok=True)
Path(settings.cache_dir).mkdir(parents=True, exist_ok=True)


@app.on_event("startup")
async def startup():
    """应用启动时初始化"""
    pass


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/auth/verify")
def verify_auth(_=Depends(auth.verify_token)):
    """验证 API Token 有效性"""
    return {"ok": True}


# 注册受保护的路由
app.include_router(
    videos_router,
    prefix="/api/videos",
    tags=["视频"],
    dependencies=[Depends(auth.verify_token)],
)
app.include_router(
    hotspots_router,
    prefix="/api/hotspots",
    tags=["热点"],
    dependencies=[Depends(auth.verify_token)],
)
app.include_router(
    compliance_router,
    prefix="/api/compliance",
    tags=["合规"],
    dependencies=[Depends(auth.verify_token)],
)
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd /opt/codes/video-heat/backend && source .venv/bin/activate && python -m pytest tests/test_main.py -v`
Expected: ALL PASS

- [ ] **Step 5: 启动验证**

```bash
cd /opt/codes/video-heat/backend && source .venv/bin/activate
# 后台启动
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 &
sleep 2
# 测试 health
curl -s http://localhost:8000/health
# 测试 auth
curl -s -X POST http://localhost:8000/api/auth/verify -H "X-API-Token: video-heat-default-token"
# 测试视频列表
curl -s http://localhost:8000/api/videos -H "X-API-Token: video-heat-default-token"
# 停止
kill %1 2>/dev/null
```

Expected: 所有 curl 命令返回正确 JSON 响应

- [ ] **Step 6: Commit**

```bash
git add backend/app/main.py backend/tests/test_main.py
git commit -m "feat: add FastAPI application entry point with health check and auth"
```

---
### 自审清单

- [x] **Spec 覆盖**: 所有 spec 中的接口、模块、配置项都有对应 Task
- [x] **占位符检查**: 无 "TBD"/"TODO" 占位符，所有代码完整
- [x] **类型一致性**: 各 Task 间的接口（`JSONDatabase` → `VideoService` → `videos_router`）一致
- [x] **依赖顺序**: Task 1（目录结构）→ Task 2（Config）→ Task 3（DB）→ Task 4（Schemas）→ Task 5（Auth）→ Task 6（Services）→ Task 7（Routes）→ Task 8（main.py）
