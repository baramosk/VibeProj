from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.dependencies import get_history_service
from app.schemas.errors import ErrorResponse
from app.schemas.history import (
    HistoryClearResponse,
    HistoryCreateRequest,
    HistoryItem,
    HistoryListResponse,
)
from app.services.history_service import HistoryService

router = APIRouter(prefix="/history", tags=["history"])

HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]


@router.get(
    "",
    response_model=HistoryListResponse,
    responses={422: {"model": ErrorResponse}},
)
def list_history(
    service: HistoryServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> HistoryListResponse:
    items, total = service.list_page(limit, offset)
    return HistoryListResponse(items=items, total=total, limit=limit, offset=offset)


@router.post(
    "",
    response_model=HistoryItem,
    status_code=201,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_history(body: HistoryCreateRequest, service: HistoryServiceDep) -> HistoryItem:
    return service.create(body.food_id, body.party_size)


@router.delete(
    "/{history_id}",
    status_code=204,
    response_class=Response,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def delete_history(
    history_id: Annotated[str, Path(pattern=r"^h_[0-9a-f]{32}$")],
    service: HistoryServiceDep,
) -> Response:
    service.delete(history_id)
    return Response(status_code=204)


@router.delete("", response_model=HistoryClearResponse)
def clear_history(service: HistoryServiceDep) -> HistoryClearResponse:
    return HistoryClearResponse(deleted_count=service.clear())
