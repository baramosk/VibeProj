"""경로/실행 설정. 모든 경로는 현재 작업 디렉터리가 아닌 프로젝트 루트 기준."""

import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
STATIC_DIR: Path = BASE_DIR / "static"

FOODS_FILENAME = "foods.json"
HISTORY_FILENAME = "history.json"

HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def get_port() -> int:
    """환경변수 PORT가 올바른 정수면 그 값, 아니면 기본 포트."""
    raw = os.environ.get("PORT", "")
    try:
        port = int(raw)
    except ValueError:
        return DEFAULT_PORT
    return port if 1 <= port <= 65535 else DEFAULT_PORT
