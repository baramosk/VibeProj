import json
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from tests.conftest import FakeClock

MISSING_ID = "h_" + "0" * 32


def test_history_file_auto_created(client: TestClient, data_dir: Path) -> None:
    path = data_dir / "history.json"
    assert json.loads(path.read_text(encoding="utf-8")) == {"version": 1, "items": []}
    assert client.get("/api/history").json() == {
        "items": [],
        "total": 0,
        "limit": 20,
        "offset": 0,
    }


def test_create_snapshot_and_persist(client: TestClient, data_dir: Path) -> None:
    r = client.post("/api/history", json={"food_id": "kimchi_jjigae", "party_size": 2})
    assert r.status_code == 201
    item = r.json()
    assert item["id"].startswith("h_") and len(item["id"]) == 34
    assert item["food_name"] == "김치찌개"
    assert item["category"] == "korean"
    assert item["price"] == 9000
    assert item["emoji"] == "🍲"
    assert item["party_size"] == 2
    assert item["decided_at"] == "2026-11-25T12:00:00+09:00"
    raw = (data_dir / "history.json").read_text(encoding="utf-8")
    assert "김치찌개" in raw  # ensure_ascii=False
    assert json.loads(raw)["items"][0]["id"] == item["id"]
    assert not (data_dir / "history.json.tmp").exists()


def test_create_default_party_size(client: TestClient) -> None:
    assert client.post("/api/history", json={"food_id": "pho"}).json()["party_size"] == 1


def test_create_errors(client: TestClient) -> None:
    r = client.post("/api/history", json={"food_id": "no_such_food"})
    assert r.status_code == 404
    err = r.json()["error"]
    assert err["code"] == "FOOD_NOT_FOUND"
    assert err["details"] == {"food_id": "no_such_food"}
    for payload in (
        {},
        {"food_id": "BAD ID"},
        {"food_id": "pho", "party_size": 11},
        {"food_id": "pho", "extra": 1},
    ):
        r = client.post("/api/history", json=payload)
        assert r.status_code == 422, payload
        assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_list_order_and_pagination(client: TestClient, clock: FakeClock) -> None:
    ids = []
    for food in ("pho", "gimbap", "udon", "pizza"):
        ids.append(client.post("/api/history", json={"food_id": food}).json()["id"])
        clock.now += timedelta(minutes=1)
    # 같은 시각 결정은 저장 순서 역순
    same_a = client.post("/api/history", json={"food_id": "sundae"}).json()["id"]
    same_b = client.post("/api/history", json={"food_id": "ramyeon"}).json()["id"]
    body = client.get("/api/history").json()
    assert body["total"] == 6
    assert [i["id"] for i in body["items"]] == [same_b, same_a, *reversed(ids)]

    page = client.get("/api/history", params={"limit": 2, "offset": 1}).json()
    assert page["limit"] == 2 and page["offset"] == 1 and page["total"] == 6
    assert [i["id"] for i in page["items"]] == [same_a, ids[3]]
    assert client.get("/api/history", params={"offset": 10}).json()["items"] == []


def test_list_validation(client: TestClient) -> None:
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        r = client.get("/api/history", params=params)
        assert r.status_code == 422
        assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_delete_one(client: TestClient) -> None:
    hid = client.post("/api/history", json={"food_id": "pho"}).json()["id"]
    r = client.delete(f"/api/history/{hid}")
    assert r.status_code == 204 and r.content == b""
    assert client.get("/api/history").json()["total"] == 0
    r = client.delete(f"/api/history/{hid}")
    assert r.status_code == 404
    assert r.json()["error"] == {
        "code": "HISTORY_NOT_FOUND",
        "message": "기록을 찾을 수 없어요.",
        "details": {"history_id": hid},
    }


def test_delete_bad_id_format(client: TestClient) -> None:
    r = client.delete("/api/history/abc")
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "path.history_id"
    assert client.delete(f"/api/history/{MISSING_ID}").status_code == 404


def test_clear(client: TestClient) -> None:
    assert client.delete("/api/history").json() == {"deleted_count": 0}
    for food in ("pho", "gimbap", "udon"):
        client.post("/api/history", json={"food_id": food})
    r = client.delete("/api/history")
    assert r.status_code == 200
    assert r.json() == {"deleted_count": 3}
    assert client.get("/api/history").json()["total"] == 0


def test_persists_across_restart(make_client: Callable[..., TestClient]) -> None:
    c1 = make_client()
    hid = c1.post("/api/history", json={"food_id": "pho"}).json()["id"]
    c2 = make_client()
    assert [i["id"] for i in c2.get("/api/history").json()["items"]] == [hid]


def test_corrupt_history_is_backed_up(
    data_dir: Path, make_client: Callable[..., TestClient]
) -> None:
    (data_dir / "history.json").write_text("{broken", encoding="utf-8")
    c = make_client()
    assert c.get("/api/history").json()["total"] == 0
    backups = list(data_dir.glob("history.json.broken-*"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == "{broken"
    assert json.loads((data_dir / "history.json").read_text(encoding="utf-8")) == {
        "version": 1,
        "items": [],
    }


def test_schema_mismatch_is_backed_up(
    data_dir: Path, make_client: Callable[..., TestClient]
) -> None:
    (data_dir / "history.json").write_text('{"version": 2, "items": []}', encoding="utf-8")
    make_client()
    assert len(list(data_dir.glob("history.json.broken-*"))) == 1


def test_empty_file_is_recreated_without_backup(
    data_dir: Path, make_client: Callable[..., TestClient]
) -> None:
    (data_dir / "history.json").write_text("", encoding="utf-8")
    make_client()
    assert list(data_dir.glob("history.json.broken-*")) == []
    assert json.loads((data_dir / "history.json").read_text(encoding="utf-8"))["items"] == []
