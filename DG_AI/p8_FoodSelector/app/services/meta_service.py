"""필터 메타 구성."""

from app.repositories.foods_repository import FoodsRepository
from app.schemas import enums
from app.schemas.meta import (
    BudgetMeta,
    CategoryOption,
    FilterMetaResponse,
    PartySizeMeta,
    RecentExclusionMeta,
    SpicyLevelOption,
    TagOption,
)


class MetaService:
    def __init__(self, foods: FoodsRepository) -> None:
        self._foods = foods

    def get_filters(self) -> FilterMetaResponse:
        foods = self._foods.list_all()
        prices = [f.price for f in foods]
        return FilterMetaResponse(
            categories=[
                CategoryOption(value=v, label=lb, emoji=em) for v, lb, em in enums.CATEGORY_LABELS
            ],
            spicy_levels=[SpicyLevelOption(value=v, label=lb) for v, lb in enums.SPICY_LABELS],
            tags=[TagOption(value=v, label=lb) for v, lb in enums.TAG_LABELS],
            budget=BudgetMeta(
                min_price=min(prices),
                max_price=max(prices),
                presets=list(enums.BUDGET_PRESETS),
            ),
            party_size=PartySizeMeta(
                min=enums.PARTY_SIZE_MIN,
                max=enums.PARTY_SIZE_MAX,
                default=enums.PARTY_SIZE_DEFAULT,
            ),
            recent_exclusion=RecentExclusionMeta(
                day_options=list(enums.RECENT_DAY_OPTIONS),
                default_days=enums.RECENT_DEFAULT_DAYS,
            ),
            default_max_spicy_level=enums.DEFAULT_MAX_SPICY_LEVEL,
            food_count=len(foods),
        )
