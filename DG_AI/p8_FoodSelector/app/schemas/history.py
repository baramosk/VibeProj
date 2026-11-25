"""히스토리 저장/요청/응답 모델."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.schemas.enums import Category


class HistoryItem(BaseModel):
    id: Annotated[str, Field(pattern=r"^h_[0-9a-f]{32}$")]
    food_id: Annotated[str, Field(pattern=r"^[a-z0-9_]{2,40}$")]
    food_name: Annotated[str, Field(min_length=1, max_length=30)]
    category: Category
    price: Annotated[int, Field(ge=1000, le=100000)]
    emoji: Annotated[str, Field(min_length=1, max_length=8)]
    party_size: Annotated[int, Field(ge=1, le=10)]
    decided_at: AwareDatetime


class HistoryFile(BaseModel):
    version: Literal[1]
    items: list[HistoryItem]


class HistoryCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    food_id: Annotated[str, Field(pattern=r"^[a-z0-9_]{2,40}$")]
    party_size: Annotated[int, Field(ge=1, le=10)] = 1


class HistoryListResponse(BaseModel):
    items: list[HistoryItem]
    total: int
    limit: int
    offset: int


class HistoryClearResponse(BaseModel):
    deleted_count: int
