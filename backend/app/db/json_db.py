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
