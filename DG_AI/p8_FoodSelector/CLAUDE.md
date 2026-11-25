# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 프로젝트
FoodSelector — "오늘 뭐 먹지?" 메뉴 추천 서비스. Python FastAPI 백엔드 + HTML/CSS/바닐라 JS 프론트엔드(배달 앱 감성, 모바일 우선).
이 폴더는 `VibeProj` 모노레포(git 루트: `C:/Users/great/VibeProj`)의 하위 프로젝트다.

## Python 환경 (중요)
- 작업 환경은 **Python 3.13** (`C:\Python313`). PATH의 `python`은 Anaconda **3.9**이므로 절대 그대로 쓰지 않는다.
- 가상환경 생성: `py -3.13 -m venv .venv` (이 폴더 안에)
- 서버 실행: `python main.py` (http://127.0.0.1:8000, `PORT` 환경변수로 변경). 루트 `main.py`가 3.9로 실행돼도 스스로 `.venv`(없으면 생성+설치)로 재실행한다 — 이 부트스트랩 영역은 3.9 호환 문법을 유지할 것. 개발용 리로드: `.venv/Scripts/python -m uvicorn main:app --reload`
- 그 외 명령은 venv 경로로: `.venv/Scripts/python -m pytest -q`, `.venv/Scripts/python -m ruff check .`
- 윈도우에서 서버 종료는 프로세스 트리째(`taskkill /F /T /PID <pid>`) — venv python은 런처+자식 2단 프로세스다.
- 데이터: `data/foods.json`(메뉴 시드, 읽기 전용), `data/history.json`(런타임 생성, git 제외). API 문서는 `/api/docs`.
- 새 패키지는 `requirements.txt`에 버전 고정으로 추가.

## 에이전트 분담
- `plan`: 요구사항 분석, `docs/`에 데이터(JSON)·API 스펙 작성 (코드 X)
- `dev`: FastAPI 백엔드 / 비즈니스 로직 / 테스트
- `design`: HTML/CSS/JS UI
- 새 엔드포인트·데이터 구조가 생기는 큰 기능은 plan으로 스펙을 먼저 쓰고, 작은 수정은 바로 구현해도 된다(판단해서).
- 스펙이 있으면 `docs/`가 기준이다. 구현이 스펙과 달라지면 스펙도 같이 갱신한다.

## 언어
- 문서, 코드 주석, UI 문구, 커밋 메시지 모두 **한국어**. 변수·함수·필드명·경로는 영어(snake_case JSON 필드).

## Git
- `main`에 직접 커밋한다(브랜치/PR 없음). 커밋 전 `git checkout main` 상태인지 확인.
- 모노레포이므로 `p8_FoodSelector/` 하위 변경만 스테이징한다 (`git add -A` 금지, 경로 지정).
- `.venv/`, `__pycache__/`, `.env`는 커밋하지 않는다.
