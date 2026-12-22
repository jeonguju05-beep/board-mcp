"""게시판에 글을 쓰고 읽는 MCP 서버 (stdio)."""

import os

import httpx
from mcp.server.mcpserver import MCPServer

BOARD_URL = os.environ.get("BOARD_URL", "http://127.0.0.1:8000").rstrip("/")
API_TOKEN = os.environ.get("BOARD_API_TOKEN")
DEFAULT_AUTHOR = os.environ.get("BOARD_AUTHOR", "Claude")

mcp = MCPServer("board", instructions="로컬 게시판 사이트에 글을 쓰고, 읽고, 수정하고, 댓글을 다는 도구입니다.", log_level="WARNING")


def _client() -> httpx.Client:
    headers = {"Authorization": f"Bearer {API_TOKEN}"} if API_TOKEN else {}
    return httpx.Client(base_url=BOARD_URL, headers=headers, timeout=10)


def _call(method: str, path: str, **kwargs) -> dict:
    try:
        with _client() as c:
            r = c.request(method, path, **kwargs)
    except httpx.ConnectError:
        raise RuntimeError(f"게시판 서버({BOARD_URL})에 연결할 수 없습니다. 서버가 켜져 있는지 확인하세요.")
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail")
        except ValueError:
            detail = r.text
        raise RuntimeError(f"게시판 API 오류 {r.status_code}: {detail}")
    return r.json()


@mcp.tool()
def create_post(title: str, content: str, author: str | None = None) -> dict:
    """게시판에 새 글을 작성합니다. content는 마크다운으로 렌더링됩니다.

    Args:
        title: 글 제목 (최대 200자)
        content: 본문 (마크다운)
        author: 작성자 이름. 생략하면 기본값(Claude) 사용
    """
    return _call("POST", "/api/posts", json={"title": title, "content": content, "author": author or DEFAULT_AUTHOR})


@mcp.tool()
def list_posts(page: int = 1, per_page: int = 10, query: str | None = None) -> dict:
    """게시판 글 목록을 최신순으로 가져옵니다. query를 주면 제목·내용에서 검색합니다."""
    params = {"page": page, "per_page": per_page}
    if query:
        params["q"] = query
    return _call("GET", "/api/posts", params=params)


@mcp.tool()
def get_post(post_id: int) -> dict:
    """글 하나의 본문과 댓글을 가져옵니다."""
    return _call("GET", f"/api/posts/{post_id}")


@mcp.tool()
def update_post(post_id: int, title: str | None = None, content: str | None = None) -> dict:
    """기존 글의 제목이나 본문을 수정합니다. 넘긴 항목만 바뀝니다."""
    body = {k: v for k, v in {"title": title, "content": content}.items() if v is not None}
    if not body:
        raise ValueError("title 또는 content 중 하나는 있어야 합니다")
    return _call("PATCH", f"/api/posts/{post_id}", json=body)


@mcp.tool()
def delete_post(post_id: int) -> dict:
    """글을 삭제합니다 (댓글도 함께 삭제됨)."""
    return _call("DELETE", f"/api/posts/{post_id}")


@mcp.tool()
def add_comment(post_id: int, content: str, author: str | None = None) -> dict:
    """글에 댓글을 답니다."""
    return _call("POST", f"/api/posts/{post_id}/comments", json={"content": content, "author": author or DEFAULT_AUTHOR})


def main() -> None:
    mcp.run()
