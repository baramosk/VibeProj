from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_food_service
from app.schemas.enums import Category
from app.schemas.errors import ErrorResponse
from app.schemas.food import FoodListResponse
from app.services.food_service import FoodService

router = APIRouter(prefix="/foods", tags=["foods"])


@router.get(
    "",
    response_model=FoodListResponse,
    responses={422: {"model": ErrorResponse}},
)
def list_foods(
    service: Annotated[FoodService, Depends(get_food_service)],
    category: Annotated[list[Category] | None, Query()] = None,
    max_price: Annotated[int | None, Query(ge=1000, le=100000)] = None,
    max_spicy_level: Annotated[int | None, Query(ge=0, le=3)] = None,
    party_size: Annotated[int | None, Query(ge=1, le=10)] = None,
) -> FoodListResponse:
    items = service.filter_foods(
        categories=category,
        max_price=max_price,
        max_spicy_level=max_spicy_level,
        party_size=party_size,
    )
    return FoodListResponse(items=items, total=len(items))
