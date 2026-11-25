"""추천 로직 (api-spec 5.1 처리 순서)."""

import random
from collections.abc import Callable
from datetime import datetime

from app.errors import AppError
from app.schemas.enums import ErrorCode
from app.schemas.recommendation import (
    AppliedFilters,
    RecommendationRequest,
    RecommendationResponse,
)
from app.services.food_service import FoodService
from app.services.history_service import HistoryService


class RecommendationService:
    def __init__(
        self,
        foods: FoodService,
        history: HistoryService,
        rng: random.Random,
        clock: Callable[[], datetime],
    ) -> None:
        self._foods = foods
        self._history = history
        self._rng = rng
        self._clock = clock

    def recommend(self, req: RecommendationRequest) -> RecommendationResponse:
        # 1. 조건 필터 -> A
        pool_a = self._foods.filter_foods(
            categories=req.categories,
            max_price=req.max_price,
            max_spicy_level=req.max_spicy_level,
            party_size=req.party_size,
        )
        # 2. 최근 제외 -> B
        recent_ids = self._history.recent_food_ids(req.exclude_recent_days)
        pool_b = [f for f in pool_a if f.id not in recent_ids]
        # 3. B가 비면 에러
        if not pool_b:
            raise AppError(
                ErrorCode.NO_MATCHING_FOOD,
                "조건에 맞는 메뉴가 없어요.",
                404,
                {"candidate_count_without_recent_exclusion": len(pool_a)},
            )
        # 4. 다시 뽑기 제외 -> C
        seen = set(req.exclude_food_ids)
        pool_c = [f for f in pool_b if f.id not in seen]
        # 5. C가 비면 B로 리셋
        is_pool_reset = False
        if not pool_c:
            pool_c = pool_b
            is_pool_reset = True
        # 6. 균등 무작위 선택
        food = self._rng.choice(pool_c)
        return RecommendationResponse(
            food=food,
            estimated_total_price=food.price * req.party_size,
            candidate_count=len(pool_b),
            remaining_count=len(pool_c),
            excluded_recent_count=len(pool_a) - len(pool_b),
            is_pool_reset=is_pool_reset,
            filters=AppliedFilters(
                categories=req.categories,
                max_price=req.max_price,
                max_spicy_level=req.max_spicy_level,
                party_size=req.party_size,
                exclude_recent_days=req.exclude_recent_days,
            ),
            recommended_at=self._clock().replace(microsecond=0),
        )
