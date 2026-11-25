# 오늘 점심 뭐 먹지? 🍱 (FoodSelector)

조건(카테고리, 예산, 맵기, 인원, 최근 먹은 메뉴 제외)을 고르면 메뉴를 1개 무작위로 추천해 주는 점심 메뉴 추천 서비스입니다. 마음에 들면 "이걸로 결정!"을 눌러 기록을 남기고, 기록 탭에서 지난 선택을 다시 볼 수 있습니다.

- 백엔드: Python FastAPI (uvicorn으로 실행)
- 프론트엔드: HTML / CSS / 바닐라 JS (빌드 도구 없음, 모바일 우선 UI)
- 데이터: JSON 파일 (DB 없음)

---

## 1. 준비물

| 항목 | 요구 사항 |
|---|---|
| OS | Windows 10/11 (기준 환경). macOS/Linux도 동작하도록 구현되어 있으나 이 README는 Windows 명령 기준입니다. |
| Python | **Python 3.13** (`C:\Python313` 권장) |
| 브라우저 | Chrome, Edge, Safari 등 최신 브라우저 |

> **주의:** PATH의 `python`이 Anaconda 등 다른 버전(예: 3.9)을 가리킬 수 있습니다. 이 프로젝트는 3.13 기준으로 만들어졌습니다. 루트의 `main.py`는 어떤 Python으로 실행하더라도 `.venv`(3.13 우선)를 스스로 만들고 그 안에서 다시 실행하므로, 보통은 신경 쓰지 않아도 됩니다.

Python 3.13이 설치되어 있는지 확인하려면 PowerShell이나 Git Bash에서 다음을 실행하세요.

```powershell
py -3.13 --version
```

`Python 3.13.x`가 출력되면 준비가 끝난 것입니다. 명령이 없다면 [python.org](https://www.python.org/downloads/)에서 3.13을 설치하세요.

---

## 2. 프로젝트 실행 방법

### 2.1 가장 쉬운 방법: `python main.py`

프로젝트 폴더(이 README가 있는 곳)에서 다음 한 줄만 실행하면 됩니다.

```powershell
cd C:\Users\great\VibeProj\DG_AI\p8_FoodSelector
python main.py
```

처음 실행하면 아래 순서로 자동 준비가 진행됩니다.

1. `.venv` 가상환경이 없으면 Python 3.13으로 생성합니다 (`py -3.13 -m venv .venv`).
2. `requirements.txt`의 패키지를 가상환경에 설치합니다 (이미 설치되어 있으면 건너뜀).
3. 가상환경의 Python으로 서버를 다시 실행합니다.

콘솔에 다음과 같은 메시지가 나오면 서버가 켜진 것입니다.

```
🍱 http://127.0.0.1:8000 에서 실행 중
```

서버를 끄려면 실행 중인 터미널에서 `Ctrl + C`를 누릅니다.

### 2.2 수동으로 준비하기 (선택)

자동 부트스트랩 대신 가상환경을 직접 만들고 싶다면 다음 순서로 진행하세요.

```powershell
cd C:\Users\great\VibeProj\DG_AI\p8_FoodSelector

# 1) 가상환경 생성 (Python 3.13)
py -3.13 -m venv .venv

# 2) 패키지 설치
.venv\Scripts\python -m pip install -r requirements.txt

# 3) 서버 실행
.venv\Scripts\python main.py
```

### 2.3 개발 중 자동 리로드 (코드 수정 즉시 반영)

파일을 저장할 때마다 서버를 자동으로 재시작하려면 uvicorn의 `--reload` 옵션을 씁니다.

```powershell
.venv\Scripts\python -m uvicorn main:app --reload
```

이 방식은 기본 주소가 `http://127.0.0.1:8000`이며, 포트 변경은 아래 3장의 `PORT` 설정을 따릅니다. (`--reload`로 실행할 때는 `main.py`의 `__main__` 블록을 거치지 않으므로, 포트를 바꾸려면 `--port` 옵션을 쓰세요. 예: `--port 8080`)

---

## 3. 설정 (환경 변수)

| 변수 | 기본값 | 설명 |
|---|---|---|
| `PORT` | `8000` | 서버 포트. 1~65535 범위의 정수가 아니면 기본값 `8000`을 씁니다. |

포트를 바꿔 실행하는 예시입니다.

```powershell
# PowerShell
$env:PORT = "8080"
python main.py
```

```bash
# Git Bash
PORT=8080 python main.py
```

> 서버는 보안상 `127.0.0.1`(이 PC 안에서만 접속 가능)에만 열립니다. 같은 Wi-Fi의 휴대폰에서는 접속할 수 없습니다.

---

## 4. 브라우저에서 접속하기

서버를 켠 뒤 브라우저 주소창에 아래 주소를 입력하세요.

| 화면 | 주소 |
|---|---|
| 메인 화면 (추천 / 기록 탭) | http://127.0.0.1:8000 |
| API 문서 (Swagger UI) | http://127.0.0.1:8000/api/docs |
| OpenAPI 스펙 (JSON) | http://127.0.0.1:8000/api/openapi.json |

포트를 바꿨다면 `8000` 부분을 바꾼 포트 번호로 바꿔서 접속하세요.

### 4.1 화면 사용법

1. **추천 탭 🎲**
   - 먹고 싶은 카테고리(한식, 중식, 일식, 양식, 분식, 아시안)를 고릅니다. 아무것도 고르지 않으면 전체가 대상입니다.
   - 1인 예산, 매운 정도, 인원 수, "최근에 먹은 메뉴 빼기" 기간을 고릅니다.
   - 하단 **메뉴 뽑기 🎲**을 누르면 조건에 맞는 메뉴 1개가 나옵니다.
   - **다시 뽑기**: 같은 조건에서 다른 메뉴를 뽑습니다. 한 바퀴를 다 돌면 처음부터 다시 뽑습니다.
   - **이걸로 결정!**: 선택한 메뉴를 기록 탭에 저장하고, 최근 먹은 메뉴로 취급해 다음 추천에서 제외합니다.
   - 조건에 맞는 메뉴가 없으면 "최근 제외를 끄고 다시 뽑기" 같은 안내가 나옵니다.
2. **기록 탭 📒**
   - 결정했던 메뉴 목록(최신순)을 봅니다. 이번 주 기록 수와 가장 많이 먹은 종류도 보입니다.
   - 🗑️ 버튼으로 기록을 하나씩 지울 수 있고, **전체 삭제**로 한 번에 지울 수 있습니다 (되돌릴 수 없으니 주의하세요).
   - **더 보기**로 오래된 기록을 불러옵니다.

### 4.2 휴대폰에서 같이 보고 싶다면 (선택)

기본 설정은 이 PC에서만 접속됩니다. 휴대폰에서 테스트하려면 서버를 외부 주소에 열어야 하며, 이때는 보안 위험이 생기므로 **신뢰할 수 있는 네트워크에서만** 하세요. 현재 코드는 `app/config.py`의 `HOST`를 `"0.0.0.0"`으로 바꾸면 같은 네트워크에서 접속할 수 있지만, Windows 방화벽에서 해당 포트 허용이 필요합니다. 기본 설정을 유지하는 것을 권장합니다.

---

## 5. 데이터 파일

| 파일 | 설명 | 수정 여부 |
|---|---|---|
| `data/foods.json` | 메뉴 마스터(이름, 카테고리, 가격, 맵기, 태그 등). 프로젝트에 포함된 시드 데이터입니다. | 직접 수정 가능하나 형식은 `docs/data-spec.md`를 따라야 합니다. 앱은 읽기만 합니다. |
| `data/history.json` | 결정한 메뉴 기록. 앱이 실행 중 자동으로 만들고 갱신합니다. | 직접 편집하지 마세요. git에는 올라가지 않습니다(`.gitignore`). |

`history.json`을 초기화하고 싶다면 서버를 끈 뒤 파일을 지우면 됩니다. 다음 실행 때 새로 만들어집니다. 기록 탭의 **전체 삭제**를 쓰는 것이 더 간편합니다.

---

## 6. API 개요

모든 API는 `/api`로 시작합니다. 자세한 요청/응답 형식은 `http://127.0.0.1:8000/api/docs` 또는 `docs/api-spec.md`를 보세요.

| 메서드 | 경로 | 설명 | 성공 코드 |
|---|---|---|---|
| GET | `/api/meta/filters` | 필터 선택지 (카테고리, 맵기, 예산, 인원, 제외 기간 등) | 200 |
| GET | `/api/foods` | 조건에 맞는 메뉴 목록과 개수 | 200 |
| POST | `/api/recommendations` | 조건에 맞는 메뉴 1개 추천 (다시 뽑기 포함) | 200 |
| GET | `/api/history` | 기록 목록 (최신순, 페이지네이션) | 200 |
| POST | `/api/history` | 메뉴 결정 → 기록 저장 | 201 |
| DELETE | `/api/history/{history_id}` | 기록 개별 삭제 | 204 |
| DELETE | `/api/history` | 기록 전체 삭제 | 200 |

에러 응답은 모든 API에서 같은 형식입니다.

```json
{ "error": { "code": "NO_MATCHING_FOOD", "message": "...", "details": null } }
```

---

## 7. 테스트와 코드 검사

테스트와 린터는 모두 가상환경의 Python으로 실행합니다.

```powershell
# 전체 테스트 (tests/ 폴더)
.venv\Scripts\python -m pytest -q

# 린트 검사 (pyproject.toml 설정 사용)
.venv\Scripts\python -m ruff check .
```

가상환경이 아직 없다면 2.2절을 먼저 따라 하세요.

---

## 8. 폴더 구조

```
p8_FoodSelector/
├─ main.py              # 엔트리포인트: 가상환경 부트스트랩 + 서버 실행
├─ requirements.txt     # 버전이 고정된 패키지 목록
├─ pyproject.toml       # ruff, pytest 설정
├─ app/                 # FastAPI 백엔드
│  ├─ config.py         # 경로, 호스트, 포트 설정
│  ├─ factory.py        # 앱 조립: 라우터, 에러 처리, 정적 파일
│  ├─ routers/          # API 엔드포인트
│  ├─ schemas/          # Pydantic 모델, 열거형
│  ├─ services/         # 추천, 기록 등 비즈니스 로직
│  └─ repositories/     # JSON 파일 읽기/쓰기
├─ static/              # 프론트엔드 (index.html, css/, js/)
├─ data/                # 메뉴 시드와 기록 파일
├─ docs/                # 요구사항, API 스펙, 데이터 스펙
└─ tests/               # pytest 테스트
```

---

## 9. 문제 해결

| 증상 | 원인과 해결 |
|---|---|
| `Python was not found` 또는 Microsoft Store 창이 뜸 | Python이 설치되지 않았거나 PATH에 없습니다. 1장을 참고해 Python 3.13을 설치하세요. |
| `.venv` 생성 또는 패키지 설치 실패 | 인터넷 연결을 확인하고 다시 `python main.py`를 실행하세요. 계속 실패하면 `.venv` 폴더를 지우고 다시 시도하세요. |
| `[Errno 10048]` / 포트가 이미 사용 중 | 다른 프로그램이나 이전에 켠 서버가 8000번 포트를 쓰고 있습니다. `PORT`로 다른 포트를 지정하세요. |
| 서버를 껐는데 계속 접속됨 | 이전 실행이 남아 있을 수 있습니다. 작업 관리자에서 Python 프로세스를 종료하거나 `taskkill /F /T /PID <pid>`를 쓰세요 (venv의 Python은 실행 프로세스가 2개 뜹니다). |
| 화면에 "메뉴판을 불러오지 못했어요" | 서버가 꺼져 있거나 주소가 틀렸을 수 있습니다. 터미널에 서버 로그가 있는지, 주소의 포트가 맞는지 확인하세요. 화면의 "다시 시도" 버튼도 사용할 수 있습니다. |
| 화면에 "디자인 준비 중"만 보임 | `static/index.html`이 없어 임시 페이지가 만들어진 경우입니다. 프로젝트 파일이 빠지지 않았는지 확인하세요. |
| 기록이 갑자기 사라짐 | `data/history.json`이 삭제되었거나 손상되었을 수 있습니다. 파일을 직접 편집하지 않았는지 확인하세요. |

---

## 10. 참고 문서

- [docs/requirements.md](docs/requirements.md): 요구사항 정의서
- [docs/api-spec.md](docs/api-spec.md): API 스펙
- [docs/data-spec.md](docs/data-spec.md): 데이터 파일 형식과 규칙
- [CLAUDE.md](CLAUDE.md): 개발 환경과 작업 규칙
