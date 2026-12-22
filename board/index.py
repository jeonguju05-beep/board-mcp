"""Vercel 진입점: src 레이아웃의 board 패키지를 불러온다."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from board.app import app  # noqa: E402,F401
