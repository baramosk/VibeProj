"""히스토리 비즈니스 로직."""

import uuid
from collections.abc import Callable
from datetime import datetime, timedelta

from app.errors import AppError
from app.repositories.history_repository import HistoryRepository
from app.schemas.enums import ErrorCode
from app.schemas.history import HistoryItem
from app.services.food_service import FoodService


class HistoryService:
    def __init__(
        self,
        repo: HistoryRepository,
        foods: FoodService,
        clock: Callable[[], datetime],
    ) -> None:
        self._repo = repo
        self._foods = foods
        self._clock = clock

    def list_page(self, limit: int, offset: int) -> tuple[list[HistoryItem], int]:
        """decided_at 내림차순(같으면 저장 순서 역순) 정렬 후 페이지."""
        indexed = list(enumerate(self._repo.list_all()))
        indexed.sort(key=lambda p: (p[1].decided_at, p[0]), reverse=True)
        items = [item for _, item in indexed]
        return items[offset : offset + limit], len(items)

    def create(self, food_id: str, party_size: int) -> HistoryItem:
        food = self._foods.get(food_id)
        if food is None:
            raise AppError(
                ErrorCode.FOOD_NOT_FOUND,
                "메뉴 정보를 찾을 수 없어요.",
                404,
                {"food_id": food_id},
            )
        item = HistoryItem(
            id="h_" + uuid.uuid4().hex,
            food_id=food.id,
            food_name=food.name,
            category=food.category,
            price=food.price,
            emoji=food.emoji,
            party_size=party_size,
            decided_at=self._clock().replace(microsecond=0),
        )
        return self._repo.add(item)

    def delete(self, history_id: str) -> None:
        if not self._repo.delete(history_id):
            raise AppError(
                ErrorCode.HISTORY_NOT_FOUND,
                "기록을 찾을 수 없어요.",
                404,
                {"history_id": history_id},
            )

    def clear(self) -> int:
        return self._repo.clear()

    def recent_food_ids(self, days: int) -> set[str]:
        """최근 N일(오늘 포함, 로컬 날짜 기준) 내 결정된 food_id 집합. data-spec 4.5."""
        if days <= 0:
            return set()
        now = self._clock()
        cutoff = now.date() - timedelta(days=days)
        return {
            item.food_id
            for item in self._repo.list_all()
            if item.decided_at.astimezone(now.tzinfo).date() >= cutoff
        }
