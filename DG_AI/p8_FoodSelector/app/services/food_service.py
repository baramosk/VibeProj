"""메뉴 조건 필터링."""

from collections.abc import Iterable

from app.repositories.foods_repository import FoodsRepository
from app.schemas.enums import Category
from app.schemas.food import Food


class FoodService:
    def __init__(self, foods: FoodsRepository) -> None:
        self._foods = foods

    def filter_foods(
        self,
        categories: Iterable[Category] | None = None,
        max_price: int | None = None,
        max_spicy_level: int | None = None,
        party_size: int | None = None,
    ) -> list[Food]:
        """순수 조건 필터. 결과는 foods.json 파일 순서."""
        cats = set(categories or [])
        result: list[Food] = []
        for f in self._foods.list_all():
            if cats and f.category not in cats:
                continue
            if max_price is not None and f.price > max_price:
                continue
            if max_spicy_level is not None and f.spicy_level > max_spicy_level:
                continue
            if party_size is not None and f.min_party_size > party_size:
                continue
            result.append(f)
        return result

    def get(self, food_id: str) -> Food | None:
        return self._foods.get(food_id)
