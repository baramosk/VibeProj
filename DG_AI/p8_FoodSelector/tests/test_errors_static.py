import json
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.errors import FoodsLoadError
from app.factory import create_app


def _assert_error(resp, status: int, code: str) -> None:
    assert resp.status_code == status
    body = resp.json()
    assert list(body.keys()) == ["error"]
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]
    assert "details" in body["error"]


def test_unknown_api_route_get(client: TestClient) -> None:
    _assert_error(client.get("/api/nope"), 404, "ROUTE_NOT_FOUND")
    assert client.get("/api/nope").json()["error"]["details"] is None


def test_unknown_api_route_post(client: TestClient) -> None:
    _assert_error(client.post("/api/nope", json={}), 404, "ROUTE_NOT_FOUND")


def test_method_not_allowed(client: TestClient) -> None:
    _assert_error(client.put("/api/history", json={}), 405, "METHOD_NOT_ALLOWED")
    _assert_error(client.post("/api/meta/filters"), 405, "METHOD_NOT_ALLOWED")
    _assert_error(client.delete("/api/foods"), 405, "METHOD_NOT_ALLOWED")


def test_internal_error_is_common_format(make_client, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services.meta_service import MetaService

    def boom(self: MetaService):
        raise RuntimeError("secret internals")

    monkeypatch.setattr(MetaService, "get_filters", boom)
    c = make_client(raise_server_exceptions=False)
    r = c.get("/api/meta/filters")
    _assert_error(r, 500, "INTERNAL_ERROR")
    assert "secret" not in r.text


def test_static_index_and_missing(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    _assert_error(client.get("/css/none.css"), 404, "ROUTE_NOT_FOUND")


def test_api_takes_priority_over_static(client: TestClient) -> None:
    assert client.get("/api/meta/filters").headers["content-type"].startswith("application/json")


def test_foods_file_missing_fails_startup(tmp_path: Path) -> None:
    with pytest.raises(FoodsLoadError):
        create_app(data_dir=tmp_path, static_dir=tmp_path / "s", rng=random.Random(0))


def test_foods_file_invalid_fails_startup(data_dir: Path, tmp_path: Path) -> None:
    path = data_dir / "foods.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["foods"].append(dict(raw["foods"][0]))  # id 중복
    path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(FoodsLoadError):
        create_app(data_dir=data_dir, static_dir=tmp_path / "s")
    path.write_text("not json", encoding="utf-8")
    with pytest.raises(FoodsLoadError):
        create_app(data_dir=data_dir, static_dir=tmp_path / "s")


def test_seed_satisfies_spec_criteria() -> None:
    from collections import Counter

    from app import config

    foods = json.loads((config.DATA_DIR / "foods.json").read_text(encoding="utf-8"))["foods"]
    assert len(foods) == 37
    cats = Counter(f["category"] for f in foods)
    assert cats == {"korean": 7, "chinese": 6, "japanese": 6, "western": 6, "snack": 6, "asian": 6}
    spicy = Counter(f["spicy_level"] for f in foods)
    assert spicy == {0: 22, 1: 4, 2: 8, 3: 3}
    assert {f["id"] for f in foods if f["min_party_size"] == 2} == {
        "dakgalbi",
        "tangsuyuk",
        "pizza",
    }
