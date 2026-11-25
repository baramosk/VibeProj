# FoodSelector API 스펙

> 기준 URL: `http://127.0.0.1:8000` (프론트와 같은 origin, CORS 없음)
> 관련 문서: [requirements.md](./requirements.md), [data-spec.md](./data-spec.md)

## 1. 공통 규칙

| 항목 | 규칙 |
|---|---|
| 접두사 | 모든 API는 `/api`로 시작. 그 외 경로는 정적 파일(`static/`) |
| 형식 | 요청/응답 본문 `application/json; charset=utf-8`. 필드명 snake_case |
| 시간 | ISO 8601 + 오프셋(`2026-11-25T12:10:32+09:00`), 서버 로컬 타임존, 초 단위 |
| 금액 | 정수(원) |
| 요청 본문 | 정의되지 않은 필드가 오면 422(`extra="forbid"`) |
| 성공 코드 | 조회 200, 생성 201, 본문 없는 삭제 204 |
| 에러 | 2장의 공통 형식만 사용. FastAPI 기본 `{"detail": ...}`는 노출하지 않음 |

### 1.1 정적 서빙

| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | `/` | `static/index.html` |
| GET | `/css/*`, `/js/*` | `static/css/`, `static/js/` 파일 |

- `StaticFiles(directory=<루트>/static, html=True)`를 `/`에 마운트하되 API 라우터를 **먼저** 등록한다.
- `/api/...` 경로에서 매칭되는 라우트가 없으면 공통 에러 형식의 404 `ROUTE_NOT_FOUND`를 반환해야 한다(테스트로 확인).

## 2. 공통 에러 형식

```json
{
  "error": {
    "code": "NO_MATCHING_FOOD",
    "message": "조건에 맞는 메뉴가 없어요.",
    "details": null
  }
}
```

| 필드 | 타입 | 필수 | 설명 |
|---|---|---|---|
| `error` | object | Y | 에러 래퍼 |
| `error.code` | string(enum) | Y | 기계 판별용 코드(아래 표). 프론트 분기는 이 값으로 한다 |
| `error.message` | string | Y | 사용자에게 보여줄 수 있는 한국어 메시지 |
| `error.details` | object \| array \| null | Y | 부가 정보. 없으면 `null` |

### 2.1 에러 코드

| HTTP | code | 발생 상황 | details |
|---|---|---|---|
| 404 | `ROUTE_NOT_FOUND` | 존재하지 않는 `/api` 경로 | `null` |
| 404 | `FOOD_NOT_FOUND` | `food_id`가 시드에 없음 | `{"food_id": "..."}` |
| 404 | `HISTORY_NOT_FOUND` | `history_id`가 없음 | `{"history_id": "..."}` |
| 404 | `NO_MATCHING_FOOD` | 추천 후보 0개 | `{"candidate_count_without_recent_exclusion": int}` |
| 405 | `METHOD_NOT_ALLOWED` | 허용되지 않은 메서드 | `null` |
| 422 | `VALIDATION_ERROR` | 요청 값 검증 실패(쿼리/경로/본문, 깨진 JSON 본문 포함 — FastAPI가 `json_invalid`로 보고) | `[{"field": str, "message": str, "type": str}]` |
| 500 | `INTERNAL_ERROR` | 처리되지 않은 서버 오류(스택트레이스는 로그에만) | `null` |

`VALIDATION_ERROR`의 `details` 항목:
- `field`: Pydantic `loc`를 `.`으로 연결한 값. 예) `body.party_size`, `query.category.0`
- `message`: Pydantic 에러 메시지(원문 사용 가능)
- `type`: Pydantic 에러 type. 예) `greater_than_equal`, `enum`, `extra_forbidden`

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "요청 값이 올바르지 않아요.",
    "details": [
      {"field": "body.party_size", "message": "Input should be greater than or equal to 1", "type": "greater_than_equal"}
    ]
  }
}
```

구현 지침: `RequestValidationError`, `StarletteHTTPException`, 앱 정의 예외(`AppError(code, message, status_code, details)`), `Exception`에 대한 예외 핸들러를 등록해 모두 위 형식으로 변환한다.

## 3. 엔드포인트 목록

| # | 메서드 | 경로 | 요약 | 성공 |
|---|---|---|---|---|
| 1 | GET | `/api/meta/filters` | 필터 선택지(카테고리/맵기/예산/인원/최근 제외 기간/태그 라벨) | 200 |
| 2 | GET | `/api/foods` | 조건에 맞는 메뉴 목록 + 개수 | 200 |
| 3 | POST | `/api/recommendations` | 조건 기반 메뉴 1개 무작위 추천(다시 뽑기 포함) | 200 |
| 4 | GET | `/api/history` | 히스토리 목록(최신순, 페이지네이션) | 200 |
| 5 | POST | `/api/history` | 메뉴 결정 → 히스토리 저장 | 201 |
| 6 | DELETE | `/api/history/{history_id}` | 히스토리 개별 삭제 | 204 |
| 7 | DELETE | `/api/history` | 히스토리 전체 삭제 | 200 |

## 4. 메타 / 메뉴

### 4.1 `GET /api/meta/filters`

필터 UI 구성에 필요한 선택지. 프론트는 라벨/옵션을 하드코딩하지 않고 이 응답으로 렌더링한다.

- 요청: 파라미터 없음
- 응답 200: `FilterMetaResponse`

```json
{
  "categories": [
    {"value": "korean", "label": "한식", "emoji": "🍚"},
    {"value": "chinese", "label": "중식", "emoji": "🥟"},
    {"value": "japanese", "label": "일식", "emoji": "🍣"},
    {"value": "western", "label": "양식", "emoji": "🍝"},
    {"value": "snack", "label": "분식", "emoji": "🍢"},
    {"value": "asian", "label": "아시안", "emoji": "🍜"}
  ],
  "spicy_levels": [
    {"value": 0, "label": "안 매워요"},
    {"value": 1, "label": "살짝 매콤"},
    {"value": 2, "label": "매콤"},
    {"value": 3, "label": "아주 매워요"}
  ],
  "tags": [
    {"value": "rice", "label": "밥"},
    {"value": "noodle", "label": "면"},
    {"value": "soup", "label": "국물"},
    {"value": "meat", "label": "고기"},
    {"value": "seafood", "label": "해산물"},
    {"value": "vegetable", "label": "채소"},
    {"value": "fried", "label": "튀김"},
    {"value": "light", "label": "가볍게"},
    {"value": "hearty", "label": "든든하게"},
    {"value": "quick", "label": "빨리 먹기"}
  ],
  "budget": {
    "min_price": 4000,
    "max_price": 16000,
    "presets": [8000, 10000, 15000, 20000]
  },
  "party_size": {"min": 1, "max": 10, "default": 1},
  "recent_exclusion": {"day_options": [1, 3, 7], "default_days": 3},
  "default_max_spicy_level": 3,
  "food_count": 37
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `categories` | `CategoryOption[]` | 정렬 순서대로(data-spec 2.1) |
| `spicy_levels` | `SpicyLevelOption[]` | 0~3 오름차순 |
| `tags` | `TagOption[]` | 결과 카드 태그 라벨 표시용 |
| `budget.min_price` / `budget.max_price` | int | 시드의 실제 최소/최대 1인 가격(계산값) |
| `budget.presets` | int[] | 예산 칩 값(고정 상수). "상관없음" 칩은 프론트가 추가하고 요청 시 `max_price: null` |
| `party_size` | `{min, max, default}` | 인원 스테퍼 범위 |
| `recent_exclusion.day_options` | int[] | 최근 제외 기간 칩. 토글 OFF는 `exclude_recent_days: 0` |
| `recent_exclusion.default_days` | int | UI 기본값(토글 ON + 3일) |
| `default_max_spicy_level` | int | 맵기 기본 선택 |
| `food_count` | int | 전체 메뉴 수 |

에러: 500 `INTERNAL_ERROR`만.

### 4.2 `GET /api/foods`

현재 조건에 맞는 메뉴 목록. "조건에 맞는 메뉴 N개" 표시 및 디버깅용. 최근 제외/다시 뽑기 제외는 적용하지 않는다(순수 조건 필터).

쿼리 파라미터:

| 이름 | 타입 | 필수 | 허용 값 | 기본 | 설명 |
|---|---|---|---|---|---|
| `category` | string(enum), 반복 가능 | N | 6종 | 없음(전체) | `?category=korean&category=snack` |
| `max_price` | int | N | 1000~100000 | 없음 | `price <= max_price` |
| `max_spicy_level` | int | N | 0~3 | 없음 | `spicy_level <= max_spicy_level` |
| `party_size` | int | N | 1~10 | 없음 | `min_party_size <= party_size` |

응답 200: `FoodListResponse` — 정렬은 `foods.json` 파일 순서.

```json
{
  "items": [
    {
      "id": "kimchi_jjigae",
      "name": "김치찌개",
      "category": "korean",
      "price": 9000,
      "spicy_level": 2,
      "min_party_size": 1,
      "tags": ["rice", "soup"],
      "emoji": "🍲",
      "description": "얼큰한 국물에 밥 한 공기 뚝딱"
    }
  ],
  "total": 1
}
```

- 결과가 0개여도 에러가 아니라 `{"items": [], "total": 0}`.
- 에러: 422 `VALIDATION_ERROR`(알 수 없는 카테고리, 범위 밖 값).

## 5. 추천

### 5.1 `POST /api/recommendations`

조건을 만족하는 후보 중 1개를 균등 무작위로 추천한다. 서버는 상태를 저장하지 않는다(다시 뽑기도 같은 엔드포인트).

요청 본문: `RecommendationRequest`

| 필드 | 타입 | 필수 | 허용 값 | 기본 | 설명 |
|---|---|---|---|---|---|
| `categories` | `Category[]` | N | 6종, 최대 6개 | `[]` | 빈 배열 = 전체. 중복은 제거 |
| `max_price` | int \| null | N | 1000~100000 | `null` | `null` = 예산 제한 없음 |
| `max_spicy_level` | int | N | 0~3 | `3` | 맵기 상한 |
| `party_size` | int | N | 1~10 | `1` | 인원 |
| `exclude_recent_days` | int | N | 0~30 | `0` | 0 = 최근 제외 끄기. UI 기본은 3을 전송 |
| `exclude_food_ids` | string[] | N | 최대 100개 | `[]` | 다시 뽑기 시 이미 본 메뉴 id. 존재하지 않는 id는 무시 |

```json
{
  "categories": ["korean", "snack"],
  "max_price": 10000,
  "max_spicy_level": 2,
  "party_size": 1,
  "exclude_recent_days": 3,
  "exclude_food_ids": ["tteokbokki"]
}
```

처리 순서(서비스 로직):
1. **조건 필터**: categories / max_price / max_spicy_level / party_size 적용 → 집합 A
2. **최근 제외**: A에서 최근 `exclude_recent_days`일 히스토리의 `food_id` 제거 → 집합 B (규칙: data-spec 4.5)
3. B가 비면 404 `NO_MATCHING_FOOD`, `details.candidate_count_without_recent_exclusion = len(A)`
4. **다시 뽑기 제외**: B에서 `exclude_food_ids` 제거 → 집합 C
5. C가 비면 C = B로 되돌리고 `is_pool_reset = true` (아니면 `false`)
6. C에서 주입된 `random.Random`으로 1개 균등 선택

응답 200: `RecommendationResponse`

```json
{
  "food": {
    "id": "kimchi_jjigae",
    "name": "김치찌개",
    "category": "korean",
    "price": 9000,
    "spicy_level": 2,
    "min_party_size": 1,
    "tags": ["rice", "soup"],
    "emoji": "🍲",
    "description": "얼큰한 국물에 밥 한 공기 뚝딱"
  },
  "estimated_total_price": 9000,
  "candidate_count": 8,
  "remaining_count": 7,
  "excluded_recent_count": 1,
  "is_pool_reset": false,
  "filters": {
    "categories": ["korean", "snack"],
    "max_price": 10000,
    "max_spicy_level": 2,
    "party_size": 1,
    "exclude_recent_days": 3
  },
  "recommended_at": "2026-11-25T12:08:01+09:00"
}
```

| 필드 | 타입 | 설명 |
|---|---|---|
| `food` | `Food` | 추천 메뉴 |
| `estimated_total_price` | int | `food.price * party_size` |
| `candidate_count` | int | 집합 B 크기(조건 + 최근 제외 후 전체 후보 수) |
| `remaining_count` | int | 집합 C 크기(이번 추천 대상 풀, 뽑힌 메뉴 포함). 풀 리셋 시 `candidate_count`와 같음 |
| `excluded_recent_count` | int | A와 B의 차이(최근 먹어서 빠진 메뉴 수) |
| `is_pool_reset` | bool | 다시 뽑기 후보 소진으로 제외 목록을 무시했는지 |
| `filters` | `AppliedFilters` | 정규화된 적용 조건(중복 제거된 categories, 기본값 채움). `exclude_food_ids`는 포함하지 않음 |
| `recommended_at` | datetime | 추천 시각 |

에러:

| HTTP | code | 예 |
|---|---|---|
| 404 | `NO_MATCHING_FOOD` | `{"error": {"code": "NO_MATCHING_FOOD", "message": "조건에 맞는 메뉴가 없어요.", "details": {"candidate_count_without_recent_exclusion": 2}}}` |
| 422 | `VALIDATION_ERROR` | `party_size: 0`, `categories: ["dessert"]`, 정의되지 않은 필드 |

## 6. 히스토리

### 6.1 `GET /api/history`

쿼리 파라미터:

| 이름 | 타입 | 필수 | 허용 값 | 기본 | 설명 |
|---|---|---|---|---|---|
| `limit` | int | N | 1~100 | 20 | 페이지 크기 |
| `offset` | int | N | 0 이상 | 0 | 건너뛸 개수 |

정렬: `decided_at` 내림차순(같으면 저장 순서 역순).

응답 200: `HistoryListResponse`

```json
{
  "items": [
    {
      "id": "h_3f9c1a7e2b4d4c0f9e8a6b5c4d3e2f1a",
      "food_id": "kimchi_jjigae",
      "food_name": "김치찌개",
      "category": "korean",
      "price": 9000,
      "emoji": "🍲",
      "party_size": 2,
      "decided_at": "2026-11-25T12:10:32+09:00"
    }
  ],
  "total": 2,
  "limit": 20,
  "offset": 0
}
```

- `total`: 전체 히스토리 건수. 프론트는 `offset + items.length < total`이면 "더 보기" 표시.
- 비어 있으면 `{"items": [], "total": 0, "limit": 20, "offset": 0}`.
- 에러: 422 `VALIDATION_ERROR`.

### 6.2 `POST /api/history`

추천된 메뉴를 "이걸로 결정" → 저장. 서버가 `foods.json`에서 메뉴를 찾아 스냅샷 필드를 채우고 `id`, `decided_at`을 생성한다.

요청 본문: `HistoryCreateRequest`

| 필드 | 타입 | 필수 | 허용 값 | 기본 | 설명 |
|---|---|---|---|---|---|
| `food_id` | string | Y | `^[a-z0-9_]{2,40}$` | - | 결정한 메뉴 id |
| `party_size` | int | N | 1~10 | `1` | 결정 시 인원 |

```json
{"food_id": "kimchi_jjigae", "party_size": 2}
```

응답 201: `HistoryItem` (6.1의 항목과 동일 형식)

에러:

| HTTP | code | 상황 |
|---|---|---|
| 404 | `FOOD_NOT_FOUND` | `food_id`가 시드에 없음. `details: {"food_id": "..."}` |
| 422 | `VALIDATION_ERROR` | `food_id` 누락/형식 위반, `party_size` 범위 밖 |

### 6.3 `DELETE /api/history/{history_id}`

| 경로 파라미터 | 타입 | 허용 값 |
|---|---|---|
| `history_id` | string | `^h_[0-9a-f]{32}$` |

- 응답 204: 본문 없음
- 에러: 404 `HISTORY_NOT_FOUND`(`details: {"history_id": "..."}`), 422 `VALIDATION_ERROR`(형식 위반)

### 6.4 `DELETE /api/history`

전체 삭제. 확인 다이얼로그는 프론트 책임(서버는 추가 확인 파라미터 없음).

응답 200: `HistoryClearResponse`

```json
{"deleted_count": 12}
```

- 비어 있어도 200 `{"deleted_count": 0}`.

## 7. Pydantic 모델 정의 (구현 기준)

> 표기: `타입 = 기본값 (제약)`. 제약은 Pydantic `Field`/`Annotated`로 표현. 요청 모델은 `model_config = ConfigDict(extra="forbid")`.

### 7.1 Enum (`app/schemas/enums.py` 권장)

| 모델 | 기반 | 값 |
|---|---|---|
| `Category` | `str, Enum` | `korean`, `chinese`, `japanese`, `western`, `snack`, `asian` |
| `Tag` | `str, Enum` | `rice`, `noodle`, `soup`, `meat`, `seafood`, `vegetable`, `fried`, `light`, `hearty`, `quick` |
| `ErrorCode` | `str, Enum` | 2.1 표의 code 7종 |

`spicy_level`은 Enum 대신 `int (ge=0, le=3)`.

### 7.2 공용 / 저장

| 모델 | 필드 |
|---|---|
| `Food` (= 저장 `FoodRecord`) | `id: str (pattern=^[a-z0-9_]{2,40}$)`, `name: str (min_length=1, max_length=30)`, `category: Category`, `price: int (ge=1000, le=100000, multiple_of=100)`, `spicy_level: int (ge=0, le=3)`, `min_party_size: int (ge=1, le=4)`, `tags: list[Tag] (max_length=4, 중복 불가)`, `emoji: str (min_length=1, max_length=8)`, `description: str (min_length=1, max_length=40)` |
| `FoodsFile` | `version: Literal[1]`, `foods: list[Food] (min_length=1, id 유일 검증)` |
| `HistoryItem` (= 저장 `HistoryRecord`) | `id: str (pattern=^h_[0-9a-f]{32}$)`, `food_id: str`, `food_name: str (1~30)`, `category: Category`, `price: int (ge=1000, le=100000)`, `emoji: str (1~8)`, `party_size: int (ge=1, le=10)`, `decided_at: datetime (tz-aware)` |
| `HistoryFile` | `version: Literal[1]`, `items: list[HistoryItem]` |

### 7.3 요청

| 모델 | 필드 |
|---|---|
| `FoodQuery` (쿼리) | `category: list[Category] = []` (FastAPI `Query`), `max_price: int \| None = None (ge=1000, le=100000)`, `max_spicy_level: int \| None = None (ge=0, le=3)`, `party_size: int \| None = None (ge=1, le=10)` |
| `RecommendationRequest` | `categories: list[Category] = [] (max_length=6, 중복 제거)`, `max_price: int \| None = None (ge=1000, le=100000)`, `max_spicy_level: int = 3 (ge=0, le=3)`, `party_size: int = 1 (ge=1, le=10)`, `exclude_recent_days: int = 0 (ge=0, le=30)`, `exclude_food_ids: list[str] = [] (max_length=100)` |
| `HistoryQuery` (쿼리) | `limit: int = 20 (ge=1, le=100)`, `offset: int = 0 (ge=0)` |
| `HistoryCreateRequest` | `food_id: str (pattern=^[a-z0-9_]{2,40}$)`, `party_size: int = 1 (ge=1, le=10)` |

### 7.4 응답

| 모델 | 필드 |
|---|---|
| `CategoryOption` | `value: Category`, `label: str`, `emoji: str` |
| `SpicyLevelOption` | `value: int`, `label: str` |
| `TagOption` | `value: Tag`, `label: str` |
| `BudgetMeta` | `min_price: int`, `max_price: int`, `presets: list[int]` |
| `PartySizeMeta` | `min: int`, `max: int`, `default: int` |
| `RecentExclusionMeta` | `day_options: list[int]`, `default_days: int` |
| `FilterMetaResponse` | `categories: list[CategoryOption]`, `spicy_levels: list[SpicyLevelOption]`, `tags: list[TagOption]`, `budget: BudgetMeta`, `party_size: PartySizeMeta`, `recent_exclusion: RecentExclusionMeta`, `default_max_spicy_level: int`, `food_count: int` |
| `FoodListResponse` | `items: list[Food]`, `total: int` |
| `AppliedFilters` | `categories: list[Category]`, `max_price: int \| None`, `max_spicy_level: int`, `party_size: int`, `exclude_recent_days: int` |
| `RecommendationResponse` | `food: Food`, `estimated_total_price: int`, `candidate_count: int`, `remaining_count: int`, `excluded_recent_count: int`, `is_pool_reset: bool`, `filters: AppliedFilters`, `recommended_at: datetime` |
| `HistoryListResponse` | `items: list[HistoryItem]`, `total: int`, `limit: int`, `offset: int` |
| `HistoryClearResponse` | `deleted_count: int` |
| `ErrorBody` | `code: ErrorCode`, `message: str`, `details: dict \| list \| None = None` |
| `ErrorResponse` | `error: ErrorBody` |

라우터에는 `response_model`을 지정하고, 에러 응답은 `responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}}`로 OpenAPI 문서에 반영한다.

## 8. 엔트리포인트 / 실행

| 항목 | 규칙 |
|---|---|
| 실행 | 프로젝트 루트에서 `python main.py` (venv 활성화 전제, 미활성화 시 `.venv/Scripts/python main.py`) |
| `main.py` | `app.factory.create_app()`로 모듈 수준 `app` 생성 → `if __name__ == "__main__":`에서 `uvicorn.run(app, host="127.0.0.1", port=8000)` |
| 개발 리로드(선택) | `python -m uvicorn main:app --reload` |
| `create_app()` | 설정(데이터/정적 경로) 주입 가능하게 인자 허용 → 시작 시 foods 로드·검증(실패 시 예외로 기동 중단), history 파일 보장 → 예외 핸들러 등록 → `/api` 라우터 등록 → 정적 파일 `/` 마운트 |
| 의존성 | `fastapi`, `uvicorn`, (테스트) `pytest`, `httpx` — `requirements.txt`에 버전 고정 |

---

## 변경 이력
- 2026-11-25: 최초 작성 — 7개 엔드포인트, 공통 에러 형식, Pydantic 모델 정의, 엔트리포인트 규칙 정의 (plan)
