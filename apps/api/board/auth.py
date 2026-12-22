"""권한: 관리자 비밀번호 로그인(웹은 쿠키, 앱은 Bearer) 또는 API 토큰(MCP·CLI)."""

import hmac
import os
import secrets

from fastapi import HTTPException, Request
from itsdangerous import BadSignature, URLSafeTimedSerializer

# 배포 환경(Vercel)에서는 비밀번호/토큰이 없으면 쓰기를 전부 막는다(fail closed).
# 로컬에서 아무것도 설정하지 않으면 누구나 쓸 수 있는 개발 모드.
ON_VERCEL = bool(os.environ.get("VERCEL"))
ADMIN_PASSWORD = os.environ.get("BOARD_ADMIN_PASSWORD")
API_TOKEN = os.environ.get("BOARD_API_TOKEN")
SECRET_KEY = os.environ.get("BOARD_SECRET_KEY") or secrets.token_hex(32)

COOKIE = "board_session"
MAX_AGE = 60 * 60 * 24 * 7
DEV_OPEN = not ON_VERCEL and not ADMIN_PASSWORD and not API_TOKEN

_signer = URLSafeTimedSerializer(SECRET_KEY, salt="admin-session")


def _same(given: str | None, expected: str | None) -> bool:
    return bool(given and expected) and hmac.compare_digest(given.encode(), expected.encode())


def check_password(password: str) -> bool:
    return _same(password, ADMIN_PASSWORD)


def issue_session() -> str:
    return _signer.dumps("admin")


def _valid_session(token: str | None) -> bool:
    if not token:
        return False
    try:
        return _signer.loads(token, max_age=MAX_AGE) == "admin"
    except BadSignature:  # 만료(SignatureExpired)도 포함
        return False


def bearer_ok(authorization: str | None) -> bool:
    """Authorization 헤더가 API 토큰이거나 로그인으로 받은 토큰인지. 개발 모드에서는 항상 참."""
    if DEV_OPEN:
        return True
    scheme, _, token = (authorization or "").partition(" ")
    return scheme.lower() == "bearer" and (_same(token, API_TOKEN) or _valid_session(token))


def is_admin(request: Request) -> bool:
    return bearer_ok(request.headers.get("authorization")) or _valid_session(request.cookies.get(COOKIE))


def require_admin(request: Request) -> None:
    if not is_admin(request):
        raise HTTPException(401, "로그인하거나 올바른 API 토큰을 보내세요", headers={"WWW-Authenticate": "Bearer"})
