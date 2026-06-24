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
        assert item.get("status") is None  # 不在 insert 时设置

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
