"""foods.json 읽기 전용 저장소. 시작 시 1회 로드해 메모리에 보관한다."""

import json
from pathlib import Path

from pydantic import ValidationError

from app.errors import FoodsLoadError
from app.schemas.food import Food, FoodsFile


class FoodsRepository:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._foods: list[Food] = self._load(path)
        self._by_id: dict[str, Food] = {f.id: f for f in self._foods}

    @staticmethod
    def _load(path: Path) -> list[Food]:
        if not path.is_file():
            raise FoodsLoadError(f"메뉴 파일을 찾을 수 없어요: {path}")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise FoodsLoadError(f"메뉴 파일을 읽을 수 없어요: {path} ({exc})") from exc
        try:
            return FoodsFile.model_validate(raw).foods
        except ValidationError as exc:
            raise FoodsLoadError(f"메뉴 파일 형식이 올바르지 않아요: {path}\n{exc}") from exc

    def list_all(self) -> list[Food]:
        return list(self._foods)

    def get(self, food_id: str) -> Food | None:
        return self._by_id.get(food_id)
