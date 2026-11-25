from fastapi.testclient import TestClient


def test_meta_filters(client: TestClient) -> None:
    r = client.get("/api/meta/filters")
    assert r.status_code == 200
    body = r.json()
    assert [c["value"] for c in body["categories"]] == [
        "korean",
        "chinese",
        "japanese",
        "western",
        "snack",
        "asian",
    ]
    assert body["categories"][0] == {"value": "korean", "label": "한식", "emoji": "🍚"}
    assert [s["value"] for s in body["spicy_levels"]] == [0, 1, 2, 3]
    assert len(body["tags"]) == 10
    assert body["budget"] == {
        "min_price": 4000,
        "max_price": 16000,
        "presets": [8000, 10000, 15000, 20000],
    }
    assert body["party_size"] == {"min": 1, "max": 10, "default": 1}
    assert body["recent_exclusion"] == {"day_options": [1, 3, 7], "default_days": 3}
    assert body["default_max_spicy_level"] == 3
    assert body["food_count"] == 37


def test_foods_all_in_file_order(client: TestClient) -> None:
    body = client.get("/api/foods").json()
    assert body["total"] == 37
    assert body["items"][0]["id"] == "kimchi_jjigae"
    assert body["items"][-1]["id"] == "tom_yum_goong"


def test_foods_filters(client: TestClient) -> None:
    body = client.get(
        "/api/foods",
        params={
            "category": ["korean", "snack"],
            "max_price": 10000,
            "max_spicy_level": 2,
            "party_size": 1,
        },
    ).json()
    assert body["total"] == len(body["items"]) > 0
    for f in body["items"]:
        assert f["category"] in ("korean", "snack")
        assert f["price"] <= 10000
        assert f["spicy_level"] <= 2
        assert f["min_party_size"] <= 1
    # 혼밥이면 닭갈비(2인 이상) 제외, 2인이면 포함
    solo = {f["id"] for f in client.get("/api/foods", params={"party_size": 1}).json()["items"]}
    duo = {f["id"] for f in client.get("/api/foods", params={"party_size": 2}).json()["items"]}
    assert "dakgalbi" not in solo and "dakgalbi" in duo
    assert len(duo) - len(solo) == 3


def test_foods_empty_result_is_not_error(client: TestClient) -> None:
    r = client.get("/api/foods", params={"max_price": 1000})
    assert r.status_code == 200
    assert r.json() == {"items": [], "total": 0}


def test_foods_validation_error(client: TestClient) -> None:
    r = client.get("/api/foods", params={"category": "dessert"})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["details"][0]["field"] == "query.category.0"
    assert "detail" not in r.json()
    assert client.get("/api/foods", params={"max_spicy_level": 4}).status_code == 422
