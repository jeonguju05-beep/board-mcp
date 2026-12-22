"""웹 서비스 소개 게시판(서비스 쇼케이스)에 글을 쓰고 읽는 MCP 서버 (stdio)."""

import os

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BOARD_URL = os.environ.get("BOARD_URL", "http://127.0.0.1:8000").rstrip("/")
API_TOKEN = os.environ.get("BOARD_API_TOKEN")

mcp = MCPServer(
    "board",
    instructions=(
        "웹 서비스를 소개하는 게시판입니다. 글 하나가 서비스 하나이고, 서비스 이름·저자·설명·"
        "GitHub 링크·데모 영상 링크·배포 링크·Skill Set(사용 기술)이 모두 필수입니다. "
        "값을 지어내지 말고, 모르는 항목은 사용자에게 물어본 뒤 등록하세요."
    ),
    log_level="WARNING",
)


def _client() -> httpx.Client:
    headers = {"Authorization": f"Bearer {API_TOKEN}"} if API_TOKEN else {}
    return httpx.Client(base_url=BOARD_URL, headers=headers, timeout=15)


def _call(method: str, path: str, **kwargs):
    try:
        with _client() as c:
            r = c.request(method, path, **kwargs)
    except httpx.ConnectError:
        raise ToolError(f"게시판 서버({BOARD_URL})에 연결할 수 없습니다. 서버가 켜져 있는지 확인하세요.")
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail")
        except ValueError:
            detail = r.text
        if isinstance(detail, dict) and "errors" in detail:
            detail = "; ".join(f"{k}: {v}" for k, v in detail["errors"].items())
        raise ToolError(f"게시판 API 오류 {r.status_code}: {detail}")
    return r.json()


@mcp.tool()
def create_post(
    title: str,
    author: str,
    description: str,
    github_url: str,
    demo_url: str,
    deploy_url: str,
    skills: list[str],
) -> dict:
    """웹 서비스 소개 글을 등록합니다. 모든 항목이 필수입니다.

    Args:
        title: 서비스 이름 (최대 100자)
        author: 저자 (만든 사람 또는 팀, 최대 30자)
        description: 서비스 설명. 마크다운. 무엇을 하는 서비스인지, 주요 기능, 사용 방법 등 (10자 이상)
        github_url: GitHub 저장소 주소 (https://github.com/...)
        demo_url: 데모 영상 주소. YouTube·Vimeo·mp4 주소는 페이지에 바로 재생됨
        deploy_url: 배포된 서비스 주소 (http/https)
        skills: 사용한 기술 목록 (Skill Set). 예: ["React", "TypeScript", "FastAPI"]. 최대 20개
    """
    return _call("POST", "/api/posts", json={
        "title": title, "author": author, "description": description,
        "github_url": github_url, "demo_url": demo_url, "deploy_url": deploy_url, "skills": skills,
    })


@mcp.tool()
def list_posts(page: int = 1, per_page: int = 12, query: str | None = None, skill: str | None = None) -> dict:
    """등록된 서비스 목록을 최신순으로 가져옵니다.

    Args:
        query: 이름·설명·기술·저자에서 검색
        skill: 이 기술을 쓴 서비스만 (대소문자 무시, 정확히 일치)
    """
    params = {"page": page, "per_page": per_page}
    if query:
        params["q"] = query
    if skill:
        params["skill"] = skill
    return _call("GET", "/api/posts", params=params)


@mcp.tool()
def list_skills() -> list:
    """게시판 전체의 Skill Set: 기술마다 그 기술을 쓴 서비스 수. 새 글의 기술 이름 표기를 맞출 때 참고하세요."""
    return _call("GET", "/api/skills")


@mcp.tool()
def get_post(post_id: int) -> dict:
    """서비스 소개 글 하나의 전체 내용과 댓글을 가져옵니다."""
    return _call("GET", f"/api/posts/{post_id}")


@mcp.tool()
def update_post(
    post_id: int,
    title: str | None = None,
    author: str | None = None,
    description: str | None = None,
    github_url: str | None = None,
    demo_url: str | None = None,
    deploy_url: str | None = None,
    skills: list[str] | None = None,
) -> dict:
    """서비스 소개 글을 수정합니다. 넘긴 항목만 바뀝니다. skills를 넘기면 목록 전체가 교체됩니다."""
    body = {k: v for k, v in {
        "title": title, "author": author, "description": description, "github_url": github_url,
        "demo_url": demo_url, "deploy_url": deploy_url, "skills": skills,
    }.items() if v is not None}
    if not body:
        raise ToolError("바꿀 항목을 하나 이상 넘기세요")
    return _call("PATCH", f"/api/posts/{post_id}", json=body)


@mcp.tool()
def delete_post(post_id: int) -> dict:
    """서비스 소개 글을 삭제합니다 (댓글도 함께 삭제됨)."""
    return _call("DELETE", f"/api/posts/{post_id}")


@mcp.tool()
def add_comment(post_id: int, content: str, author: str = "Claude") -> dict:
    """서비스 소개 글에 댓글을 답니다."""
    return _call("POST", f"/api/posts/{post_id}/comments", json={"content": content, "author": author})


def main() -> None:
    mcp.run()
