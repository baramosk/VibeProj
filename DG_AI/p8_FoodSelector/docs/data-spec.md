# FoodSelector 데이터 스펙

> 저장용 데이터 파일(`data/*.json`) 스키마 정의. API 요청/응답 스키마는 [api-spec.md](./api-spec.md) 참고.
> 관련 문서: [requirements.md](./requirements.md)

## 1. 개요

| 파일 | 용도 | 접근 | git | 없을 때 |
|---|---|---|---|---|
| `data/foods.json` | 메뉴 마스터(시드) | 읽기 전용(서버 시작 시 1회 로드, 메모리 보관) | 커밋 | 서버 시작 실패 |
| `data/history.json` | 결정 히스토리 | 읽기/쓰기 | **미추적**(`.gitignore`에 추가) | 자동 생성 |

- 인코딩 UTF-8(BOM 없음), `ensure_ascii=False`, 들여쓰기 2칸.
- 두 파일 모두 최상위는 객체이며 `version` 필드를 가진다(향후 마이그레이션용). 현재 `version`은 `1`.
- 경로는 프로젝트 루트(`main.py` 위치) 기준 `data/` 디렉터리. `data/` 디렉터리가 없으면 자동 생성한다.

## 2. 공통 열거형(Enum)

### 2.1 `category` (카테고리, 6종)

| 값 | 라벨 | 이모지 | 정렬 순서 |
|---|---|---|---|
| `korean` | 한식 | 🍚 | 1 |
| `chinese` | 중식 | 🥟 | 2 |
| `japanese` | 일식 | 🍣 | 3 |
| `western` | 양식 | 🍝 | 4 |
| `snack` | 분식 | 🍢 | 5 |
| `asian` | 아시안 | 🍜 | 6 |

### 2.2 `spicy_level` (맵기, 정수 0~3)

| 값 | 라벨 |
|---|---|
| `0` | 안 매워요 |
| `1` | 살짝 매콤 |
| `2` | 매콤 |
| `3` | 아주 매워요 |

> 필터 UI에서 `max_spicy_level=3`은 "아주 매워도 OK(제한 없음)"로 표기한다.

### 2.3 `tag` (메뉴 특징 태그, 10종)

MVP에서는 결과 카드 표시용이며 필터에는 사용하지 않는다.

| 값 | 라벨 |
|---|---|
| `rice` | 밥 |
| `noodle` | 면 |
| `soup` | 국물 |
| `meat` | 고기 |
| `seafood` | 해산물 |
| `vegetable` | 채소 |
| `fried` | 튀김 |
| `light` | 가볍게 |
| `hearty` | 든든하게 |
| `quick` | 빨리 먹기 |

> 라벨/이모지/정렬 순서는 dev가 `app/` 내부 상수(예: `app/schemas/enums.py` + 라벨 매핑)로 관리하고 `GET /api/meta/filters`로 프론트에 제공한다. 프론트는 라벨을 하드코딩하지 않는다.

## 3. `data/foods.json` — 메뉴 마스터

### 3.1 파일 구조

| 필드 | 타입 | 필수 | 허용 값 | 예시 | 설명 |
|---|---|---|---|---|---|
| `version` | integer | Y | `1` | `1` | 파일 스키마 버전 |
| `foods` | array\<Food\> | Y | 30개 이상, `id` 중복 불가 | `[...]` | 메뉴 목록. 파일 내 순서가 기본 정렬 순서 |

### 3.2 Food 항목

| 필드 | 타입 | 필수 | 허용 값/범위 | 예시 | 설명 |
|---|---|---|---|---|---|
| `id` | string | Y | 정규식 `^[a-z0-9_]{2,40}$`, 파일 내 유일 | `"kimchi_jjigae"` | 메뉴 식별자(사람이 읽을 수 있는 영문 slug). 히스토리가 참조하므로 한 번 정하면 변경 금지 |
| `name` | string | Y | 1~30자 | `"김치찌개"` | 메뉴 이름(한국어) |
| `category` | string(enum) | Y | 2.1의 6종 | `"korean"` | 카테고리(메뉴당 1개) |
| `price` | integer | Y | 1000~100000, 100원 단위 | `9000` | **1인 기준** 예상 가격(원). 2인 이상 메뉴는 총액 / `min_party_size` |
| `spicy_level` | integer | Y | 0~3 | `2` | 맵기 단계(2.2) |
| `min_party_size` | integer | Y | 1~4 | `1` | 이 메뉴를 고르기에 적합한 최소 인원. 혼밥 불가 메뉴는 2 |
| `tags` | array\<string(enum)\> | Y | 2.3의 값, 0~4개, 중복 불가 | `["rice", "soup"]` | 특징 태그 |
| `emoji` | string | Y | 1~8자(이모지 1개 권장, 변형 선택자 포함 가능) | `"🍲"` | 이미지 대신 쓰는 대표 이모지 |
| `description` | string | Y | 1~40자 | `"얼큰한 국물에 밥 한 공기 뚝딱"` | 결과 카드용 한 줄 소개 |

### 3.3 JSON 예시

```json
{
  "version": 1,
  "foods": [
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
    },
    {
      "id": "tangsuyuk",
      "name": "탕수육",
      "category": "chinese",
      "price": 9000,
      "spicy_level": 0,
      "min_party_size": 2,
      "tags": ["meat", "fried"],
      "emoji": "🍖",
      "description": "바삭한 튀김에 새콤달콤 소스"
    },
    {
      "id": "pho",
      "name": "쌀국수",
      "category": "asian",
      "price": 10000,
      "spicy_level": 0,
      "min_party_size": 1,
      "tags": ["noodle", "soup", "light"],
      "emoji": "🍜",
      "description": "맑은 육수에 숙주 듬뿍, 속 편한 한 그릇"
    }
  ]
}
```

### 3.4 시드 데이터 기준 및 초안 (37개)

**시드 기준**
- 총 30개 이상, 카테고리별 최소 5개(카테고리 간 개수 차이 2개 이내).
- 맵기 0~3 단계가 모두 존재하고, 각 단계 최소 3개.
- `min_party_size = 2` 메뉴 2개 이상(인원 필터 검증용), 나머지는 1.
- 가격은 4,000~16,000원(1인 기준) 범위에 분포, 예산 프리셋(8,000/10,000/15,000/20,000) 각각에서 후보가 1개 이상 나오도록.
- 이모지·설명은 모든 항목에 필수.

**초안 (dev는 이 표를 그대로 `data/foods.json`으로 옮긴다. 파일 내 순서 = 표 순서)**

| # | id | name | category | price | spicy_level | min_party_size | tags | emoji | description |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `kimchi_jjigae` | 김치찌개 | korean | 9000 | 2 | 1 | rice, soup | 🍲 | 얼큰한 국물에 밥 한 공기 뚝딱 |
| 2 | `doenjang_jjigae` | 된장찌개 | korean | 9000 | 1 | 1 | rice, soup, vegetable | 🍲 | 구수하고 든든한 집밥 한 상 |
| 3 | `bibimbap` | 비빔밥 | korean | 9500 | 1 | 1 | rice, vegetable, light | 🍚 | 나물 듬뿍, 고추장 쓱쓱 |
| 4 | `jeyuk_bokkeum` | 제육볶음 | korean | 10000 | 2 | 1 | rice, meat, hearty | 🥘 | 매콤달달 불맛 제육에 쌈 한 입 |
| 5 | `dwaeji_gukbap` | 돼지국밥 | korean | 10000 | 0 | 1 | rice, soup, meat, hearty | 🍲 | 뽀얀 국물에 부추 한 줌 |
| 6 | `mul_naengmyeon` | 물냉면 | korean | 11000 | 0 | 1 | noodle, soup, light | 🍜 | 살얼음 동동 시원한 한 그릇 |
| 7 | `dakgalbi` | 닭갈비 | korean | 13000 | 2 | 2 | meat, hearty | 🍗 | 철판에 볶아 먹는 매콤 닭갈비 |
| 8 | `jjajangmyeon` | 짜장면 | chinese | 7000 | 0 | 1 | noodle, quick | 🍜 | 실패 없는 점심의 정석 |
| 9 | `jjamppong` | 짬뽕 | chinese | 8500 | 3 | 1 | noodle, soup, seafood | 🍜 | 해물 가득 얼큰한 빨간 국물 |
| 10 | `tangsuyuk` | 탕수육 | chinese | 9000 | 0 | 2 | meat, fried | 🍖 | 바삭한 튀김에 새콤달콤 소스 |
| 11 | `mapo_tofu_rice` | 마파두부밥 | chinese | 9000 | 2 | 1 | rice, vegetable | 🍛 | 얼얼한 두부 소스를 밥 위에 |
| 12 | `chinese_fried_rice` | 볶음밥 | chinese | 8000 | 0 | 1 | rice, quick | 🍳 | 고슬고슬 불맛 볶음밥 |
| 13 | `malatang` | 마라탕 | chinese | 12000 | 3 | 1 | soup, vegetable | 🌶️ | 원하는 재료 골라 담는 얼얼함 |
| 14 | `donkatsu` | 돈카츠 | japanese | 11000 | 0 | 1 | rice, meat, fried, hearty | 🍱 | 겉바속촉 두툼한 돈카츠 |
| 15 | `assorted_sushi` | 모둠초밥 | japanese | 15000 | 0 | 1 | rice, seafood, light | 🍣 | 신선한 초밥 한 판으로 기분 전환 |
| 16 | `tonkotsu_ramen` | 돈코츠 라멘 | japanese | 10000 | 0 | 1 | noodle, soup, meat | 🍜 | 진한 육수에 차슈 한 장 |
| 17 | `udon` | 우동 | japanese | 8000 | 0 | 1 | noodle, soup, light, quick | 🍜 | 탱글한 면발에 따끈한 국물 |
| 18 | `gyudon` | 규동 | japanese | 9500 | 0 | 1 | rice, meat, quick | 🍚 | 달큰한 소고기 덮밥 한 그릇 |
| 19 | `kaisendon` | 카이센동 | japanese | 16000 | 0 | 1 | rice, seafood | 🐟 | 회가 듬뿍 올라간 해산물 덮밥 |
| 20 | `tomato_pasta` | 토마토 파스타 | western | 13000 | 0 | 1 | noodle | 🍝 | 새콤달콤 토마토 소스 파스타 |
| 21 | `cream_pasta` | 크림 파스타 | western | 14000 | 0 | 1 | noodle, hearty | 🍝 | 꾸덕한 크림 소스로 든든하게 |
| 22 | `handmade_burger` | 수제버거 | western | 11000 | 0 | 1 | meat, hearty | 🍔 | 육즙 가득 두툼한 패티 |
| 23 | `pizza` | 피자 | western | 12500 | 0 | 2 | meat, hearty | 🍕 | 여럿이 나눠 먹는 치즈 듬뿍 피자 |
| 24 | `caesar_salad` | 시저 샐러드 | western | 10000 | 0 | 1 | vegetable, light | 🥗 | 가볍고 상큼하게 한 끼 |
| 25 | `sandwich` | 샌드위치 | western | 8000 | 0 | 1 | light, quick | 🥪 | 바쁠 때 간단하게 한 손으로 |
| 26 | `tteokbokki` | 떡볶이 | snack | 6000 | 2 | 1 | quick | 🍢 | 쫄깃한 떡에 달콤 매콤 소스 |
| 27 | `gimbap` | 김밥 | snack | 4000 | 0 | 1 | rice, light, quick | 🍙 | 가성비 최고 든든한 한 줄 |
| 28 | `ramyeon` | 라면 | snack | 5000 | 2 | 1 | noodle, soup, quick | 🍜 | 꼬들꼬들 면발에 계란 하나 |
| 29 | `jjolmyeon` | 쫄면 | snack | 7000 | 2 | 1 | noodle, vegetable | 🍜 | 새콤매콤 쫄깃한 면발 |
| 30 | `assorted_twigim` | 모둠튀김 | snack | 6000 | 0 | 1 | fried, quick | 🍤 | 바삭바삭 골라 먹는 튀김 |
| 31 | `sundae` | 순대 | snack | 6000 | 0 | 1 | meat, quick | 🌭 | 쫀득한 순대에 소금 콕 |
| 32 | `pho` | 쌀국수 | asian | 10000 | 0 | 1 | noodle, soup, light | 🍜 | 맑은 육수에 숙주 듬뿍, 속 편한 한 그릇 |
| 33 | `pad_thai` | 팟타이 | asian | 12000 | 1 | 1 | noodle, seafood | 🍤 | 달콤짭짤 태국식 볶음 쌀국수 |
| 34 | `indian_curry` | 인도 커리 | asian | 13000 | 2 | 1 | rice, hearty | 🍛 | 향긋한 커리에 난 한 조각 |
| 35 | `nasi_goreng` | 나시고렝 | asian | 11000 | 1 | 1 | rice, seafood | 🍳 | 이국적인 인도네시아 볶음밥 |
| 36 | `banh_mi` | 반미 | asian | 8000 | 0 | 1 | meat, light, quick | 🥖 | 바삭한 바게트 속 고기와 채소 |
| 37 | `tom_yum_goong` | 똠얌꿍 | asian | 14000 | 3 | 1 | soup, seafood | 🦐 | 새콤 얼큰한 태국식 새우 수프 |

카테고리 분포: korean 7, chinese 6, japanese 6, western 6, snack 6, asian 6.
맵기 분포: 0단계 22, 1단계 4, 2단계 8, 3단계 3. `min_party_size=2`: 닭갈비, 탕수육, 피자.

### 3.5 로드/검증 규칙

1. 서버 시작 시 1회 읽어 메모리에 보관한다(요청마다 다시 읽지 않음). 파일 변경 반영은 서버 재시작.
2. Pydantic 모델(`FoodRecord`)로 검증한다. 다음 중 하나라도 해당하면 **서버 시작 실패**(원인·파일 경로를 담은 에러 로그 후 종료):
   - 파일 없음, JSON 파싱 실패, `version != 1`
   - 필드 누락/타입·범위·enum 위반, `id` 중복, `foods` 0개
3. 앱은 `foods.json`에 절대 쓰지 않는다.

## 4. `data/history.json` — 결정 히스토리

### 4.1 파일 구조

| 필드 | 타입 | 필수 | 허용 값 | 예시 | 설명 |
|---|---|---|---|---|---|
| `version` | integer | Y | `1` | `1` | 파일 스키마 버전 |
| `items` | array\<HistoryRecord\> | Y | 0개 이상 | `[]` | 히스토리 항목. **저장 순서는 추가 순(오래된 것 먼저)**. 조회 시 `decided_at` 내림차순 정렬 |

### 4.2 HistoryRecord 항목

| 필드 | 타입 | 필수 | 허용 값/범위 | 예시 | 설명 |
|---|---|---|---|---|---|
| `id` | string | Y | 정규식 `^h_[0-9a-f]{32}$`, 유일 | `"h_3f9c1a7e2b4d4c0f9e8a6b5c4d3e2f1a"` | 히스토리 식별자. `"h_" + uuid4().hex` |
| `food_id` | string | Y | Food.id 형식 | `"kimchi_jjigae"` | 결정한 메뉴 id. 최근 제외 판단 기준 |
| `food_name` | string | Y | 1~30자 | `"김치찌개"` | 결정 시점 메뉴 이름 스냅샷 |
| `category` | string(enum) | Y | 2.1의 6종 | `"korean"` | 결정 시점 카테고리 스냅샷 |
| `price` | integer | Y | 1000~100000 | `9000` | 결정 시점 1인 가격 스냅샷 |
| `emoji` | string | Y | 1~8자 | `"🍲"` | 결정 시점 이모지 스냅샷 |
| `party_size` | integer | Y | 1~10 | `1` | 결정 시 인원 |
| `decided_at` | string(datetime) | Y | ISO 8601, 오프셋 포함 | `"2026-11-25T12:10:32+09:00"` | 결정 시각(서버 로컬 타임존, 초 단위) |

> 스냅샷 필드를 두는 이유: 시드가 바뀌거나 메뉴가 삭제되어도 히스토리 표시가 깨지지 않게 하기 위함. 히스토리 응답은 `foods.json`을 다시 조회하지 않는다.

### 4.3 JSON 예시

```json
{
  "version": 1,
  "items": [
    {
      "id": "h_8a1f0c2d3e4b4a5f9c8d7e6f5a4b3c2d",
      "food_id": "pho",
      "food_name": "쌀국수",
      "category": "asian",
      "price": 10000,
      "emoji": "🍜",
      "party_size": 1,
      "decided_at": "2026-11-24T12:05:10+09:00"
    },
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
  ]
}
```

빈 파일(자동 생성 시 내용):

```json
{
  "version": 1,
  "items": []
}
```

### 4.4 생성/복구/쓰기 규칙

| 상황 | 동작 |
|---|---|
| `data/` 디렉터리 없음 | 자동 생성 |
| `history.json` 없음 | 서버 시작 시 4.3의 빈 구조로 생성 |
| 파일이 비어 있음(0바이트) | 빈 구조로 덮어씀 |
| JSON 파싱 실패 또는 스키마 검증 실패 | 기존 파일을 `history.json.broken-YYYYMMDDHHMMSS`로 이름 변경(백업) 후 빈 구조로 재생성, WARNING 로그 |
| 쓰기 | 같은 디렉터리의 임시 파일(`history.json.tmp`)에 전체 내용 작성 → `os.replace`로 교체(원자적). 프로세스 내 `threading.Lock`으로 읽기-수정-쓰기 구간 직렬화 |
| 캐시 | 시작 시 로드해 메모리에 보관하고, 변경 시 메모리 갱신 + 파일 즉시 저장(write-through). 실행 중 외부에서 파일을 수정하는 경우는 고려하지 않음 |

### 4.5 최근 제외 판단 규칙 (requirements A-6)

- 입력: `exclude_recent_days = N` (0~30), 현재 시각 `now`(서버 로컬 타임존, 주입 가능).
- `N == 0`: 제외 없음.
- `N >= 1`: `cutoff_date = now.date() - N일`. `decided_at`을 서버 로컬 타임존으로 변환한 날짜가 `cutoff_date` 이상인 항목의 `food_id` 집합을 제외.
- 예) now = 2026-11-25 12:00, N=1 → 2026-11-24, 2026-11-25에 결정한 메뉴 제외.

## 5. 저장 스키마와 API 스키마의 관계

| 저장(파일) | API 응답 | 차이 |
|---|---|---|
| Food (3.2) | `Food` (api-spec 7장) | 동일 필드. 그대로 노출 |
| HistoryRecord (4.2) | `HistoryItem` (api-spec 7장) | 동일 필드. 그대로 노출 |
| - | `RecommendationRequest/Response`, `FilterMeta` 등 | 저장하지 않는 API 전용 모델 |

---

## 변경 이력
- 2026-11-25: 최초 작성 — foods.json/history.json 스키마, enum, 시드 37개 초안, 파일 생성/복구 규칙 정의 (plan)
