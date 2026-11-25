from typing import Annotated

from fastapi import APIRouter, Depends

from app.dependencies import get_meta_service
from app.schemas.errors import ErrorResponse
from app.schemas.meta import FilterMetaResponse
from app.services.meta_service import MetaService

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get(
    "/filters",
    response_model=FilterMetaResponse,
    responses={500: {"model": ErrorResponse}},
)
def get_filters(service: Annotated[MetaService, Depends(get_meta_service)]) -> FilterMetaResponse:
    return service.get_filters()
