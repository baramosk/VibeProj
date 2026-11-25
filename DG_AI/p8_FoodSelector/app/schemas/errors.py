"""공통 에러 응답 모델."""

from pydantic import BaseModel

from app.schemas.enums import ErrorCode


class ErrorBody(BaseModel):
    code: ErrorCode
    message: str
    details: dict | list | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody
