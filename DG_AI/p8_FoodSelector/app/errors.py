"""앱 정의 예외."""

from typing import Any

from app.schemas.enums import ErrorCode


class AppError(Exception):
    """공통 에러 형식으로 변환되는 앱 예외."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int,
        details: dict[str, Any] | list[Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class FoodsLoadError(RuntimeError):
    """foods.json 로드/검증 실패 (서버 시작 실패 사유)."""
