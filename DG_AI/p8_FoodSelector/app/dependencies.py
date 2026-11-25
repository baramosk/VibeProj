"""서비스 컨테이너와 FastAPI 의존성."""

from dataclasses import dataclass

from fastapi import Request

from app.services.food_service import FoodService
from app.services.history_service import HistoryService
from app.services.meta_service import MetaService
from app.services.recommendation_service import RecommendationService


@dataclass
class Services:
    meta: MetaService
    foods: FoodService
    history: HistoryService
    recommendation: RecommendationService


def _services(request: Request) -> Services:
    services: Services = request.app.state.services
    return services


def get_meta_service(request: Request) -> MetaService:
    return _services(request).meta


def get_food_service(request: Request) -> FoodService:
    return _services(request).foods


def get_history_service(request: Request) -> HistoryService:
    return _services(request).history


def get_recommendation_service(request: Request) -> RecommendationService:
    return _services(request).recommendation
