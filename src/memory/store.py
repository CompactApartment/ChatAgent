from __future__ import annotations

import json
import os
from datetime import datetime

from .models import DecisionRecord


class LongTermStore:
    def __init__(self, storage_path: str = "~/.chatagent/memory/"):
        self.storage_path = os.path.expanduser(storage_path)
        os.makedirs(self.storage_path, exist_ok=True)
        self._index_path = os.path.join(self.storage_path, "index.json")
        self._index: list[dict] = []
        self._load_index()

    def save(self, task_id: str, data: dict) -> DecisionRecord:
        record = DecisionRecord.from_dict(data)
        record_path = os.path.join(self.storage_path, f"{task_id}.json")
        with open(record_path, "w", encoding="utf-8") as f:
            json.dump(record.to_dict(), f, ensure_ascii=False, indent=2)
        self._update_index(record)
        return record

    def load(self, task_id: str) -> DecisionRecord | None:
        record_path = os.path.join(self.storage_path, f"{task_id}.json")
        if not os.path.exists(record_path):
            return None
        with open(record_path, encoding="utf-8") as f:
            data = json.load(f)
        return DecisionRecord.from_dict(data)

    def list_recent(self, limit: int = 20) -> list[dict]:
        return self._index[-limit:]

    def search(self, keyword: str) -> list[dict]:
        results = []
        kw = keyword.lower()
        for entry in self._index:
            if kw in entry.get("topic", "").lower():
                results.append(entry)
            elif kw in entry.get("confirmed_direction", "").lower():
                results.append(entry)
            elif any(kw in d for d in entry.get("dimensions_covered", [])):
                results.append(entry)
        return results

    def _load_index(self) -> None:
        if os.path.exists(self._index_path):
            with open(self._index_path, encoding="utf-8") as f:
                self._index = json.load(f)

    def _save_index(self) -> None:
        with open(self._index_path, "w", encoding="utf-8") as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)

    def _update_index(self, record: DecisionRecord) -> None:
        entry = {
            "task_id": record.task_id,
            "topic": record.topic,
            "confirmed_direction": record.confirmed_direction,
            "iteration_count": record.iteration_count,
            "convergence_signal": record.convergence_signal,
            "dimensions_covered": record.dimensions_covered,
            "created_at": record.created_at,
        }
        for i, e in enumerate(self._index):
            if e.get("task_id") == record.task_id:
                self._index[i] = entry
                self._save_index()
                return
        self._index.append(entry)
        self._save_index()
