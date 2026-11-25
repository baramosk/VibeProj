"""앱 조립: 서비스, 예외 핸들러, /api 라우터, 정적 파일."""

import logging
import random
import re
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from app import config
from app.dependencies import Services
from app.errors import AppError
from app.repositories.foods_repository import FoodsRepository
from app.repositories.history_repository import HistoryRepository
from app.routers import foods, history, meta, recommendations
from app.schemas.enums import ErrorCode
from app.services.food_service import FoodService
from app.services.history_service import HistoryService
from app.services.meta_service import MetaService
from app.services.recommendation_service import RecommendationService

logger = logging.getLogger("foodselector")

PLACEHOLDER_HTML = (
    '<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
    "<title>FoodSelector</title>\n</head>\n<body>\n<p>디자인 준비 중</p>\n</body>\n</html>\n"
)


def _local_now() -> datetime:
    return datetime.now().astimezone()


def _error_response(
    status_code: int, code: ErrorCode, message: str, details: Any = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code.value, "message": message, "details": details}},
    )


class SPAStaticFiles(StaticFiles):
    """/api 하위 경로는 정적 파일이 아니라 공통 에러(404/405)로 응답하는 StaticFiles."""

    def __init__(self, *args: Any, api_app: FastAPI, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._api_app = api_app
        self._patterns: list[tuple[re.Pattern[str], set[str]]] | None = None

    def _api_patterns(self) -> list[tuple[re.Pattern[str], set[str]]]:
        """OpenAPI 스키마에서 (경로 정규식, 허용 메서드) 목록을 만든다."""
        if self._patterns is None:
            self._patterns = []
            for template, methods in self._api_app.openapi()["paths"].items():
                regex = re.compile("^" + re.sub(r"\{[^}]+\}", "[^/]+", template) + "$")
                self._patterns.append((regex, {m.upper() for m in methods}))
        return self._patterns

    async def get_response(self, path: str, scope: Scope) -> Any:
        # Windows에서는 path 구분자가 역슬래시일 수 있어 정규화한다.
        norm = path.replace("\\", "/")
        if norm == "api" or norm.startswith("api/"):
            full = "/" + norm.rstrip("/")
            for regex, _methods in self._api_patterns():
                if regex.match(full):
                    raise StarletteHTTPException(status_code=405)
            raise StarletteHTTPException(status_code=404)
        return await super().get_response(path, scope)


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(p) for p in err["loc"]),
                "message": str(err["msg"]),
                "type": str(err["type"]),
            }
            for err in exc.errors()
        ]
        return _error_response(
            422, ErrorCode.VALIDATION_ERROR, "요청 값이 올바르지 않아요.", jsonable_encoder(details)
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return _error_response(404, ErrorCode.ROUTE_NOT_FOUND, "요청한 경로를 찾을 수 없어요.")
        if exc.status_code == 405:
            return _error_response(
                405, ErrorCode.METHOD_NOT_ALLOWED, "허용되지 않는 요청 방식이에요."
            )
        return _error_response(
            exc.status_code, ErrorCode.INTERNAL_ERROR, "요청을 처리하지 못했어요."
        )

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("처리되지 않은 서버 오류", exc_info=exc)
        return _error_response(
            500, ErrorCode.INTERNAL_ERROR, "서버에 문제가 생겼어요. 잠시 후 다시 시도해 주세요."
        )


def _ensure_static(static_dir: Path) -> None:
    static_dir.mkdir(parents=True, exist_ok=True)
    index = static_dir / "index.html"
    if not index.exists():
        index.write_text(PLACEHOLDER_HTML, encoding="utf-8")


def create_app(
    data_dir: Path | None = None,
    static_dir: Path | None = None,
    rng: random.Random | None = None,
    clock: Callable[[], datetime] | None = None,
) -> FastAPI:
    """앱 생성. foods.json 로드 실패 시 예외로 기동을 중단한다."""
    data_dir = Path(data_dir) if data_dir is not None else config.DATA_DIR
    static_dir = Path(static_dir) if static_dir is not None else config.STATIC_DIR
    rng = rng or random.Random()
    clock = clock or _local_now

    foods_repo = FoodsRepository(data_dir / config.FOODS_FILENAME)
    history_repo = HistoryRepository(data_dir / config.HISTORY_FILENAME, clock=clock)
    food_service = FoodService(foods_repo)
    history_service = HistoryService(history_repo, food_service, clock)

    app = FastAPI(
        title="FoodSelector", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None
    )
    app.state.services = Services(
        meta=MetaService(foods_repo),
        foods=food_service,
        history=history_service,
        recommendation=RecommendationService(food_service, history_service, rng, clock),
    )
    _register_exception_handlers(app)

    api = APIRouter(prefix="/api")
    api.include_router(meta.router)
    api.include_router(foods.router)
    api.include_router(recommendations.router)
    api.include_router(history.router)
    app.include_router(api)

    _ensure_static(static_dir)
    app.mount("/", SPAStaticFiles(directory=static_dir, html=True, api_app=app), name="static")
    return app
