---
name: verify
description: FoodSelector 변경 사항 검증. 코드 변경 후 "확인해줘/검증해줘/잘 되는지 봐줘" 또는 작업 완료 보고 전에 사용. venv의 pytest 실행 + uvicorn 기동 후 API 스모크 테스트.
---

FoodSelector 프로젝트(`p8_FoodSelector/`)의 변경을 아래 순서로 검증하고 결과를 한국어로 보고한다.
모든 Python 명령은 `.venv/Scripts/python`으로 실행한다 (PATH의 `python`은 3.9라 사용 금지).

1. **환경 확인**
   - `.venv/`가 없으면: `py -3.13 -m venv .venv` 후 `.venv/Scripts/python -m pip install -r requirements.txt`
   - `requirements.txt`가 바뀌었으면 다시 설치

2. **정적 검사** (ruff가 설치돼 있을 때만)
   - `.venv/Scripts/python -m ruff check .`

3. **테스트**
   - `.venv/Scripts/python -m pytest -q`
   - 실패 시 실패한 테스트 이름과 핵심 에러를 정리. 테스트가 없으면 "테스트 없음"이라고 명시

4. **서버 스모크 테스트**
   - `PORT=8765 python main.py`를 백그라운드로 실행 (main.py가 .venv로 자동 전환)
   - `curl -s http://127.0.0.1:8765/api/meta/filters`가 200인지, `docs/api-spec.md`(있으면)의 주요 GET 엔드포인트가 정상 JSON을 반환하는지 확인
   - 정적 프론트엔드를 서빙한다면 `/` 또는 index 페이지가 200인지 확인
   - 확인 후 서버 프로세스를 반드시 트리째 종료 (`taskkill /F /T /PID <pid>`)

5. **보고**: 단계별 ✅/❌ 표와, 실패 항목의 원인·수정 제안. 건너뛴 단계는 이유와 함께 "건너뜀"으로 표시.
