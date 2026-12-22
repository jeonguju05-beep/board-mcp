"""REST API와 MCP 서버가 함께 쓰는 조회 함수."""

import html
import re

from markdown_it import MarkdownIt

from . import db
from .models import video_embed

_md = MarkdownIt("commonmark", {"html": False, "breaks": True}).enable("table")


def snippet(text: str, n: int = 200) -> str:
    """목록용 요약: 마크다운을 렌더링한 뒤 글자만 뽑는다 (코드 블록은 뺌)."""
    rendered = re.sub(r"<pre>.*?</pre>", " ", _md.render(text), flags=re.S)
    plain = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", rendered)).split())
    return plain if len(plain) <= n else plain[:n].rstrip() + "…"


def list_posts(page: int, per_page: int, q: str | None, skill: str | None) -> dict:
    page, per_page = max(page, 1), min(max(per_page, 1), 100)
    posts, total = db.list_posts(page, per_page, q, skill)
    for p in posts:
        p["description"] = snippet(p["description"])
    return {"total": total, "page": page, "per_page": per_page, "posts": posts}


def get_post(post_id: int) -> dict | None:
    post = db.get_post(post_id)
    if post:
        post["demo"] = video_embed(post["demo_url"])
    return post


def list_skills() -> list[dict]:
    return [{"skill": s, "count": n} for s, n in db.skill_counts()]
