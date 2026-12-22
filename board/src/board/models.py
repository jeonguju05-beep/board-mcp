"""서비스 소개 글 입력 검증. 웹 폼과 API가 같은 규칙을 쓴다."""

import re
from urllib.parse import urlparse

from pydantic import BaseModel, Field, ValidationError, field_validator

MAX_SKILLS = 20

LABELS = {
    "title": "서비스 이름",
    "author": "저자",
    "description": "설명",
    "github_url": "GitHub 링크",
    "demo_url": "데모 영상",
    "deploy_url": "배포 링크",
    "skills": "Skill Set",
}


def _http_url(v: str) -> str:
    v = v.strip()
    p = urlparse(v)
    if p.scheme not in ("http", "https") or not p.netloc or " " in v:
        raise ValueError("http:// 또는 https://로 시작하는 올바른 주소를 입력하세요")
    return v


def _github_url(v: str) -> str:
    v = _http_url(v)
    host = urlparse(v).netloc.lower()
    if host not in ("github.com", "www.github.com"):
        raise ValueError("github.com 저장소 주소를 입력하세요")
    return v


def normalize_skills(v: list[str] | str) -> list[str]:
    """쉼표 구분 문자열이나 리스트를 받아 공백 정리, 중복(대소문자 무시) 제거."""
    items = v.split(",") if isinstance(v, str) else v
    out, seen = [], set()
    for s in items:
        s = " ".join(str(s).replace(",", " ").split())
        if not s:
            continue
        if len(s) > 30:
            raise ValueError(f"기술 이름은 30자 이하로 입력하세요: {s[:30]}…")
        if s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    if not out:
        raise ValueError("사용한 기술을 하나 이상 입력하세요")
    if len(out) > MAX_SKILLS:
        raise ValueError(f"기술은 최대 {MAX_SKILLS}개까지 입력할 수 있습니다")
    return out


class ServiceIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    author: str = Field(min_length=1, max_length=30)
    description: str = Field(min_length=10, max_length=50000)
    github_url: str = Field(max_length=500)
    demo_url: str = Field(max_length=500)
    deploy_url: str = Field(max_length=500)
    skills: list[str] | str

    @field_validator("title", "author", "description", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("github_url")
    @classmethod
    def _gh(cls, v):
        return _github_url(v)

    @field_validator("demo_url", "deploy_url")
    @classmethod
    def _url(cls, v):
        return _http_url(v)

    @field_validator("skills")
    @classmethod
    def _skills(cls, v):
        return normalize_skills(v)


class ServicePatch(BaseModel):
    """수정: 넘긴 항목만 바꾼다. 넘긴 값은 생성할 때와 같은 규칙으로 검사."""

    title: str | None = Field(None, min_length=1, max_length=100)
    author: str | None = Field(None, min_length=1, max_length=30)
    description: str | None = Field(None, min_length=10, max_length=50000)
    github_url: str | None = Field(None, max_length=500)
    demo_url: str | None = Field(None, max_length=500)
    deploy_url: str | None = Field(None, max_length=500)
    skills: list[str] | str | None = None

    @field_validator("title", "author", "description", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("github_url")
    @classmethod
    def _gh(cls, v):
        return None if v is None else _github_url(v)

    @field_validator("demo_url", "deploy_url")
    @classmethod
    def _url(cls, v):
        return None if v is None else _http_url(v)

    @field_validator("skills")
    @classmethod
    def _skills(cls, v):
        return None if v is None else normalize_skills(v)


def korean_errors(exc: ValidationError) -> dict[str, str]:
    """pydantic 오류를 {필드: 한국어 메시지}로."""
    out = {}
    for e in exc.errors():
        field = str(e["loc"][0]) if e["loc"] else "_"
        label = LABELS.get(field, field)
        t, ctx = e["type"], e.get("ctx", {})
        if t == "missing" or (t == "string_too_short" and ctx.get("min_length") == 1):
            msg = f"{label}: 필수 항목입니다"
        elif t == "string_too_short":
            msg = f"{label}: {ctx.get('min_length')}자 이상 입력하세요"
        elif t == "string_too_long":
            msg = f"{label}: {ctx.get('max_length')}자 이하로 입력하세요"
        elif t == "value_error":
            msg = str(ctx.get("error", e["msg"]))
        else:
            msg = f"{label}: {e['msg']}"
        out.setdefault(field, msg)
    return out


# ---------------------------------------------------------------- 데모 영상
_YT = re.compile(
    r"^https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)"
    r"([A-Za-z0-9_-]{11})"
)
_VIMEO = re.compile(r"^https?://(?:www\.)?vimeo\.com/(\d+)")
_FILE = re.compile(r"\.(mp4|webm|mov|ogg)$", re.I)


def video_embed(url: str) -> dict:
    """데모 영상 주소 → 화면에 넣을 방식. youtube/vimeo는 iframe, 영상 파일은 <video>, 그 외는 링크."""
    if m := _YT.match(url):
        return {"kind": "iframe", "src": f"https://www.youtube-nocookie.com/embed/{m[1]}"}
    if m := _VIMEO.match(url):
        return {"kind": "iframe", "src": f"https://player.vimeo.com/video/{m[1]}"}
    if _FILE.search(urlparse(url).path):
        return {"kind": "video", "src": url}
    return {"kind": "link", "src": url}
