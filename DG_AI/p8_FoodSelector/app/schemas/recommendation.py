"""추천 요청/응답 모델."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.enums import Category
from app.schemas.food import Food


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categories: Annotated[list[Category], Field(max_length=6)] = Field(default_factory=list)
    max_price: Annotated[int, Field(ge=1000, le=100000)] | None = None
    max_spicy_level: Annotated[int, Field(ge=0, le=3)] = 3
    party_size: Annotated[int, Field(ge=1, le=10)] = 1
    exclude_recent_days: Annotated[int, Field(ge=0, le=30)] = 0
    exclude_food_ids: Annotated[list[str], Field(max_length=100)] = Field(default_factory=list)

    @field_validator("categories")
    @classmethod
    def _dedupe(cls, value: list[Category]) -> list[Category]:
        return list(dict.fromkeys(value))


class AppliedFilters(BaseModel):
    categories: list[Category]
    max_price: int | None
    max_spicy_level: int
    party_size: int
    exclude_recent_days: int


class RecommendationResponse(BaseModel):
    food: Food
    estimated_total_price: int
    candidate_count: int
    remaining_count: int
    excluded_recent_count: int
    is_pool_reset: bool
    filters: AppliedFilters
    recommended_at: datetime
