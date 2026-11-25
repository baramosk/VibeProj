"""history.json 저장소. 메모리 캐시 + 즉시 저장(write-through), 원자적 쓰기."""

import json
import logging
import os
import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from app.schemas.history import HistoryFile, HistoryItem

logger = logging.getLogger(__name__)


class HistoryRepository:
    def __init__(self, path: Path, clock: Callable[[], datetime] | None = None) -> None:
        self._path = path
        self._clock = clock or (lambda: datetime.now().astimezone())
        self._lock = threading.Lock()
        self._items: list[HistoryItem] = []
        path.parent.mkdir(parents=True, exist_ok=True)
        self._items = self._load_or_recover()

    # --- 로드/복구 ---
    def _load_or_recover(self) -> list[HistoryItem]:
        if not self._path.exists():
            self._write([])
            return []
        try:
            text = self._path.read_text(encoding="utf-8")
        except OSError:
            return self._recover("읽기 실패")
        if text.strip() == "":
            self._write([])
            return []
        try:
            return HistoryFile.model_validate(json.loads(text)).items
        except (ValueError, ValidationError):
            return self._recover("JSON 파싱/형식 오류")

    def _recover(self, reason: str) -> list[HistoryItem]:
        stamp = self._clock().strftime("%Y%m%d%H%M%S")
        backup = self._path.with_name(f"{self._path.name}.broken-{stamp}")
        n = 1
        while backup.exists():
            backup = self._path.with_name(f"{self._path.name}.broken-{stamp}-{n}")
            n += 1
        os.replace(self._path, backup)
        logger.warning("히스토리 파일이 손상되어 백업 후 재생성해요 (%s): %s", reason, backup)
        self._write([])
        return []

    def _write(self, items: list[HistoryItem]) -> None:
        payload = HistoryFile(version=1, items=items).model_dump(mode="json")
        tmp = self._path.with_name(self._path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self._path)

    # --- 조회/변경 ---
    def list_all(self) -> list[HistoryItem]:
        """저장 순서(오래된 것 먼저) 그대로의 복사본."""
        with self._lock:
            return list(self._items)

    def add(self, item: HistoryItem) -> HistoryItem:
        with self._lock:
            new_items = [*self._items, item]
            self._write(new_items)
            self._items = new_items
        return item

    def delete(self, history_id: str) -> bool:
        with self._lock:
            new_items = [i for i in self._items if i.id != history_id]
            if len(new_items) == len(self._items):
                return False
            self._write(new_items)
            self._items = new_items
            return True

    def clear(self) -> int:
        with self._lock:
            count = len(self._items)
            if count:
                self._write([])
                self._items = []
            return count
