"""필터 메타 응답 모델."""

from pydantic import BaseModel

from app.schemas.enums import Category, Tag


class CategoryOption(BaseModel):
    value: Category
    label: str
    emoji: str


class SpicyLevelOption(BaseModel):
    value: int
    label: str


class TagOption(BaseModel):
    value: Tag
    label: str


class BudgetMeta(BaseModel):
    min_price: int
    max_price: int
    presets: list[int]


class PartySizeMeta(BaseModel):
    min: int
    max: int
    default: int


class RecentExclusionMeta(BaseModel):
    day_options: list[int]
    default_days: int


class FilterMetaResponse(BaseModel):
    categories: list[CategoryOption]
    spicy_levels: list[SpicyLevelOption]
    tags: list[TagOption]
    budget: BudgetMeta
    party_size: PartySizeMeta
    recent_exclusion: RecentExclusionMeta
    default_max_spicy_level: int
    food_count: int
