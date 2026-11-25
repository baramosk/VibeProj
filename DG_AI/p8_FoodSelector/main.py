"""FoodSelector 엔트리포인트.

실행: 프로젝트 루트에서 `python main.py` (어떤 파이썬이든 .venv로 자동 전환).
개발 리로드: `.venv/Scripts/python -m uvicorn main:app --reload`

주의: 이 파일의 부트스트랩 영역은 Python 3.9에서도 파싱/실행되어야 하므로
3.10+ 문법(match, X | Y 타입 등)과 fastapi import를 쓰지 않는다.
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(ROOT, ".venv")


def _venv_python():
    if os.name == "nt":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def _in_project_venv():
    return os.path.normcase(os.path.abspath(sys.prefix)) == os.path.normcase(
        os.path.abspath(VENV_DIR)
    )


def _create_venv():
    print("[부트스트랩] .venv 가상환경을 만들어요...")
    if os.name == "nt":
        try:
            if subprocess.call(["py", "-3.13", "-m", "venv", VENV_DIR], cwd=ROOT) == 0:
                return
        except OSError:
            pass
        print("[부트스트랩] py -3.13을 쓸 수 없어 현재 파이썬으로 만들어요.")
    if subprocess.call([sys.executable, "-m", "venv", VENV_DIR], cwd=ROOT) != 0:
        print("[부트스트랩] 가상환경 생성에 실패했어요.")
        sys.exit(1)


def _bootstrap():
    """현재 인터프리터가 프로젝트 .venv가 아니면 .venv를 준비하고 그 파이썬으로 재실행한다."""
    venv_python = _venv_python()
    if not os.path.exists(venv_python):
        _create_venv()
    check = subprocess.call(
        [venv_python, "-c", "import fastapi, uvicorn"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if check != 0:
        print("[부트스트랩] 필요한 패키지를 설치해요 (requirements.txt)...")
        req = os.path.join(ROOT, "requirements.txt")
        if subprocess.call([venv_python, "-m", "pip", "install", "-r", req], cwd=ROOT) != 0:
            print("[부트스트랩] 패키지 설치에 실패했어요.")
            sys.exit(1)
    try:
        code = subprocess.call([venv_python, os.path.abspath(__file__)] + sys.argv[1:], cwd=ROOT)
    except KeyboardInterrupt:
        code = 130
    sys.exit(code)


if __name__ == "__main__" and not _in_project_venv():
    _bootstrap()

from app.factory import create_app

app = create_app()

if __name__ == "__main__":
    import uvicorn

    from app.config import HOST, get_port

    # 콘솔 인코딩(cp949 등)이 이모지를 못 찍어도 죽지 않도록 한다.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    port = get_port()
    print(f"🍱 http://{HOST}:{port} 에서 실행 중")
    uvicorn.run(app, host=HOST, port=port)
