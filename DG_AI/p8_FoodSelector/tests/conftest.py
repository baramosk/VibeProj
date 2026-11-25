import random
import shutil
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.factory import create_app

KST = timezone(timedelta(hours=9))


class FakeClock:
    """테스트용 시계. now를 직접 바꿀 수 있다."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    d.mkdir()
    shutil.copy(config.DATA_DIR / config.FOODS_FILENAME, d / config.FOODS_FILENAME)
    return d


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(datetime(2026, 11, 25, 12, 0, 0, tzinfo=KST))


@pytest.fixture
def make_client(data_dir: Path, tmp_path: Path, clock: FakeClock) -> Callable[..., TestClient]:
    def _make(seed: int = 0, raise_server_exceptions: bool = True) -> TestClient:
        app = create_app(
            data_dir=data_dir,
            static_dir=tmp_path / "static",
            rng=random.Random(seed),
            clock=clock,
        )
        return TestClient(app, raise_server_exceptions=raise_server_exceptions)

    return _make


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client()
