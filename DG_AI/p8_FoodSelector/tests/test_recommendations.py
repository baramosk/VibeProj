import random
from collections.abc import Callable
from datetime import timedelta

from fastapi.testclient import TestClient

from tests.conftest import FakeClock


def _decide(client: TestClient, food_id: str, party_size: int = 1) -> dict:
    r = client.post("/api/history", json={"food_id": food_id, "party_size": party_size})
    assert r.status_code == 201
    return r.json()


def test_empty_body_defaults(client: TestClient) -> None:
    r = client.post("/api/recommendations", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["filters"] == {
        "categories": [],
        "max_price": None,
        "max_spicy_level": 3,
        "party_size": 1,
        "exclude_recent_days": 0,
    }
    # 혼밥 기본값이므로 2인 이상 메뉴 3개 제외 -> 34
    assert body["candidate_count"] == 34
    assert body["remaining_count"] == 34
    assert body["excluded_recent_count"] == 0
    assert body["is_pool_reset"] is False
    assert body["estimated_total_price"] == body["food"]["price"]
    assert body["recommended_at"] == "2026-11-25T12:00:00+09:00"


def test_conditions_applied(client: TestClient) -> None:
    for _ in range(30):
        body = client.post(
            "/api/recommendations",
            json={
                "categories": ["korean", "korean", "snack"],
                "max_price": 10000,
                "max_spicy_level": 2,
                "party_size": 3,
            },
        ).json()
        f = body["food"]
        assert f["category"] in ("korean", "snack")
        assert f["price"] <= 10000 and f["spicy_level"] <= 2
        assert body["estimated_total_price"] == f["price"] * 3
        assert body["filters"]["categories"] == ["korean", "snack"]


def test_same_seed_is_deterministic(make_client: Callable[..., TestClient]) -> None:
    a = [make_client(seed=7).post("/api/recommendations", json={}).json()["food"]["id"]]
    b = [make_client(seed=7).post("/api/recommendations", json={}).json()["food"]["id"]]
    assert a == b
    expected = random.Random(7).choice(
        [f for f in make_client().get("/api/foods", params={"party_size": 1}).json()["items"]]
    )["id"]
    assert a[0] == expected


def test_recent_exclusion(client: TestClient, clock: FakeClock) -> None:
    _decide(client, "kimchi_jjigae")
    body = client.post(
        "/api/recommendations",
        json={"categories": ["korean"], "party_size": 1, "exclude_recent_days": 1},
    ).json()
    # 한식 7개 중 닭갈비(2인) 제외 6개 -> 김치찌개 제외 5개
    assert body["candidate_count"] == 5
    assert body["excluded_recent_count"] == 1
    for _ in range(20):
        r = client.post(
            "/api/recommendations",
            json={"categories": ["korean"], "exclude_recent_days": 1},
        ).json()
        assert r["food"]["id"] != "kimchi_jjigae"
    # 제외를 끄면 포함
    off = client.post("/api/recommendations", json={"categories": ["korean"]}).json()
    assert off["candidate_count"] == 6 and off["excluded_recent_count"] == 0


def test_recent_exclusion_date_boundary(client: TestClient, clock: FakeClock) -> None:
    _decide(client, "kimchi_jjigae")  # 11/25
    clock.now += timedelta(days=3)  # 11/28, N=3 -> cutoff 11/25 (포함)
    r = client.post(
        "/api/recommendations",
        json={"categories": ["korean"], "exclude_recent_days": 3},
    ).json()
    assert r["excluded_recent_count"] == 1
    clock.now += timedelta(days=1)  # 11/29, N=3 -> cutoff 11/26 (제외 안 됨)
    r = client.post(
        "/api/recommendations",
        json={"categories": ["korean"], "exclude_recent_days": 3},
    ).json()
    assert r["excluded_recent_count"] == 0


def test_no_matching_food(client: TestClient) -> None:
    r = client.post("/api/recommendations", json={"max_price": 1000})
    assert r.status_code == 404
    assert r.json() == {
        "error": {
            "code": "NO_MATCHING_FOOD",
            "message": "조건에 맞는 메뉴가 없어요.",
            "details": {"candidate_count_without_recent_exclusion": 0},
        }
    }


def test_no_matching_after_recent_exclusion_reports_count(client: TestClient) -> None:
    _decide(client, "gimbap")
    r = client.post(
        "/api/recommendations",
        json={"max_price": 4000, "exclude_recent_days": 3},
    )
    assert r.status_code == 404
    assert r.json()["error"]["details"] == {"candidate_count_without_recent_exclusion": 1}


def test_exclude_food_ids_and_unknown_ids_ignored(client: TestClient) -> None:
    ids = ["jjajangmyeon", "no_such_food"]
    for _ in range(20):
        body = client.post(
            "/api/recommendations",
            json={"categories": ["chinese"], "max_price": 8000, "exclude_food_ids": ids},
        ).json()
        assert body["food"]["id"] != "jjajangmyeon"
        assert body["is_pool_reset"] is False
        assert body["candidate_count"] == 2  # 짜장면, 볶음밥(8000)
        assert body["remaining_count"] == 1


def test_pool_reset_when_exhausted(client: TestClient) -> None:
    body = client.post(
        "/api/recommendations",
        json={"categories": ["snack"], "max_price": 4000, "exclude_food_ids": ["gimbap"]},
    ).json()
    # 후보 1개를 이미 본 경우(E-3)
    assert body["food"]["id"] == "gimbap"
    assert body["is_pool_reset"] is True
    assert body["remaining_count"] == body["candidate_count"] == 1


def test_validation_errors(client: TestClient) -> None:
    for payload in (
        {"party_size": 0},
        {"categories": ["dessert"]},
        {"unknown_field": 1},
        {"max_spicy_level": 4},
        {"exclude_recent_days": 31},
        {"max_price": 500},
    ):
        r = client.post("/api/recommendations", json=payload)
        assert r.status_code == 422, payload
        err = r.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        assert isinstance(err["details"], list) and err["details"][0]["field"].startswith("body.")
    r = client.post("/api/recommendations", json={"unknown_field": 1})
    assert r.json()["error"]["details"][0]["type"] == "extra_forbidden"


def test_broken_json_body(client: TestClient) -> None:
    r = client.post(
        "/api/recommendations", content="{not json", headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["details"][0]["type"] == "json_invalid"
