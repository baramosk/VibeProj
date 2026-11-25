"""메뉴(Food) 저장/응답 모델."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.enums import Category, Tag


class Food(BaseModel):
    id: Annotated[str, Field(pattern=r"^[a-z0-9_]{2,40}$")]
    name: Annotated[str, Field(min_length=1, max_length=30)]
    category: Category
    price: Annotated[int, Field(ge=1000, le=100000, multiple_of=100)]
    spicy_level: Annotated[int, Field(ge=0, le=3)]
    min_party_size: Annotated[int, Field(ge=1, le=4)]
    tags: Annotated[list[Tag], Field(max_length=4)]
    emoji: Annotated[str, Field(min_length=1, max_length=8)]
    description: Annotated[str, Field(min_length=1, max_length=40)]

    @field_validator("tags")
    @classmethod
    def _unique_tags(cls, value: list[Tag]) -> list[Tag]:
        if len(set(value)) != len(value):
            raise ValueError("tags에 중복이 있습니다")
        return value


class FoodsFile(BaseModel):
    version: Literal[1]
    foods: Annotated[list[Food], Field(min_length=1)]

    @model_validator(mode="after")
    def _unique_ids(self) -> "FoodsFile":
        ids = [f.id for f in self.foods]
        if len(set(ids)) != len(ids):
            raise ValueError("foods의 id가 중복되었습니다")
        return self


class FoodListResponse(BaseModel):
    items: list[Food]
    total: int
