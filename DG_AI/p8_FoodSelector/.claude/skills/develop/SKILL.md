---
name: develop
description: "/develop [추가 요구사항] — plan → dev → design 서브에이전트를 순차 연계해 메뉴 추천 풀스택 앱(FastAPI + HTML/CSS/JS) 전체를 설계·구현·검증한다."
argument-hint: "[추가 요구사항(선택)]"
disable-model-invocation: true
---

당신은 이 파이프라인의 **오케스트레이터**다. 직접 코드를 쓰지 말고, Agent 도구로 `plan` → `dev` → `design` 서브에이전트를 **순서대로** 호출하고, 단계 사이에서 산출물을 확인·전달한다. 진행 상황은 단계마다 한 줄로 사용자에게 알린다.

## 입력
- 기본 목표: **"오늘 뭐 먹지?" 메뉴 추천 풀스택 앱** — 사용자가 조건(카테고리, 예산, 맵기, 인원 등)을 고르면 메뉴를 추천하고, 다시 뽑기가 가능한 배달 앱 감성의 모바일 우선 웹앱.
- 추가 요구사항: $ARGUMENTS
  (비어 있으면 기본 목표만으로 MVP를 진행)

## 0단계: 사전 점검 (오케스트레이터 직접)
- `CLAUDE.md`, 기존 `docs/`, `app/`, `static/`을 확인해 이미 있는 것은 재사용·갱신 대상으로 삼는다(덮어쓰기 금지).
- `.venv`(Python 3.13)가 없으면 `py -3.13 -m venv .venv` 생성.

## 1단계: 설계 — `plan` 에이전트
Agent(subagent_type: `plan`)에 다음을 지시:
- 위 목표와 추가 요구사항으로 `docs/requirements.md`, `docs/data-spec.md`, `docs/api-spec.md` 작성
- MVP 범위로 한정하고, 모호한 점은 합리적 기본값을 택한 뒤 문서에 "가정"으로 명시
- 반드시 포함: 메뉴 데이터 파일 `data/foods.json` 스키마와 **최소 30개 이상의 시드 메뉴 예시 기준**, 추천 API 요청/응답, 공통 에러 형식, dev/design 체크리스트

완료 후 오케스트레이터는 세 문서가 실제로 생성됐는지 확인하고, 엔드포인트 목록·핵심 스키마를 요약해 둔다. 문서가 비어 있거나 API 스펙이 없으면 plan을 한 번 더 호출해 보완한다.

## 2단계: 백엔드 — `dev` 에이전트
Agent(subagent_type: `dev`)에 1단계 요약과 문서 경로를 넘기고 지시:
- `docs/` 스펙대로 FastAPI 구현: `app/main.py`, `app/routers/`, `app/schemas/`, `app/services/`, 데이터 로더
- `data/foods.json` 시드 데이터 작성(스펙 기준 개수 이상, 한국어 메뉴명)
- `app/main.py`에서 `static/`을 `/`로 서빙(StaticFiles, html=True)하고 API는 `/api` 접두사 사용 → 프론트와 같은 origin
- `requirements.txt`(fastapi, uvicorn, pytest, httpx, ruff 버전 고정) 작성 후 `.venv`에 설치
- `tests/`에 pytest + TestClient 테스트 작성, `.venv/Scripts/python -m pytest -q` 통과까지 수정
- 최종 보고: 구현한 엔드포인트, 실제 응답 JSON 예시, 테스트 결과

완료 후 오케스트레이터가 직접 `.venv/Scripts/python -m pytest -q`를 실행해 통과를 확인한다. 실패하면 실패 내용을 붙여 dev를 다시 호출한다(최대 2회).

## 3단계: 프론트엔드 — `design` 에이전트
Agent(subagent_type: `design`)에 `docs/api-spec.md` 경로와 **2단계에서 받은 실제 응답 JSON 예시**를 넘기고 지시:
- `static/index.html`, `static/css/`, `static/js/`(API 호출은 `static/js/api.js`에 모음, 상대 경로 `/api/...` 사용)
- 화면 흐름: 시작 화면 → 조건 선택(칩/슬라이더) → 추천 결과 카드(등장 애니메이션) → 다시 뽑기 / 조건 바꾸기
- 로딩·빈 결과·에러 상태, 모바일 우선, CSS 변수 디자인 토큰, 한국어 마이크로카피
- 백엔드 코드는 수정하지 말 것. API 변경이 필요하면 보고만 할 것.

design이 API 변경을 요청하면, 타당한 경우 dev를 다시 호출해 반영하고 `docs/api-spec.md`도 갱신한다.

## 4단계: 통합 검증 (오케스트레이터)
`/verify` 스킬 절차를 따른다:
- ruff check, pytest
- `uvicorn app.main:app --port 8765` 백그라운드 기동 → `/`(index.html) 200, 추천 API 정상 JSON 확인 → 서버 종료
- Playwright 도구가 있으면 `http://127.0.0.1:8765/`를 모바일 크기(390×844)로 열어 스크린샷을 찍고, 추천 흐름(조건 선택 → 추천 → 다시 뽑기)을 실제로 클릭해 본다. 깨진 레이아웃·콘솔 에러가 있으면 design을 다시 호출해 수정.

## 5단계: 최종 보고 (한국어)
- 단계별 결과 표(✅/❌)와 생성된 주요 파일
- 실행 방법: `.venv/Scripts/python -m uvicorn app.main:app --reload` → http://127.0.0.1:8000
- plan이 세운 "가정"과 "확인 필요" 목록
- 남은 이슈 / 다음 개선 제안
- **커밋은 하지 않는다.** 사용자가 요청하면 CLAUDE.md의 git 규칙대로 커밋한다.

## 규칙
- 단계는 반드시 순서대로 진행하고, 이전 단계 산출물이 확인되기 전에 다음 단계로 넘어가지 않는다.
- 같은 단계 재시도는 최대 2회. 그래도 실패하면 멈추고 원인과 함께 사용자에게 보고한다.
- 서브에이전트에게는 필요한 맥락(문서 경로, 요약, 실제 응답 예시)을 프롬프트에 명시적으로 넘긴다 — 서브에이전트는 이 대화를 보지 못한다.
