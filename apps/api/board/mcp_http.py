"""원격 MCP 서버 (/mcp, Streamable HTTP). 플러그인의 stdio 서버와 도구 이름·인자가 같다.

조회와 댓글은 누구나, 등록·수정·삭제는 Authorization: Bearer <API 토큰> 헤더가 있어야 한다.
"""

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import ValidationError

from . import db, service
from .auth import ON_VERCEL, bearer_ok
from .models import CommentIn, ServiceIn, ServicePatch, korean_errors

mcp = MCPServer(
    "service-showcase",
    instructions=(
        "웹 서비스를 소개하는 게시판입니다. 글 하나가 서비스 하나이고, 서비스 이름·저자·설명·"
        "GitHub 링크·데모 영상 링크·배포 링크·Skill Set(사용 기술)이 모두 필수입니다. "
        "값을 지어내지 말고, 모르는 항목은 사용자에게 물어본 뒤 등록하세요. "
        "데모 영상이 없으면 멈추지 말고 이 서버와 같은 주소의 /record-demo.md 가이드대로 "
        "직접 녹화하거나, 녹화 창을 띄워 사용자가 조작하도록 안내하세요."
    ),
    log_level="WARNING",
)


def _require_token(ctx: Context) -> None:
    if not bearer_ok((ctx.headers or {}).get("authorization")):
        raise ToolError("권한이 없습니다. MCP 연결에 Authorization: Bearer <API 토큰> 헤더를 추가하세요.")


def _check(model, **fields) -> dict:
    try:
        return model(**fields).model_dump(exclude_none=True)
    except ValidationError as e:
        raise ToolError("; ".join(f"{k}: {v}" for k, v in korean_errors(e).items())) from e


def _found(value):
    if not value:
        raise ToolError("글을 찾을 수 없습니다")
    return value


@mcp.tool()
def list_posts(page: int = 1, per_page: int = 12, query: str | None = None, skill: str | None = None) -> dict:
    """등록된 서비스 목록을 최신순으로 가져옵니다. query는 이름·설명·기술·저자 검색, skill은 정확히 일치하는 기술."""
    return service.list_posts(page, per_page, query, skill)


@mcp.tool()
def get_post(post_id: int) -> dict:
    """서비스 소개 글 하나의 전체 내용과 댓글을 가져옵니다."""
    return _found(service.get_post(post_id))


@mcp.tool()
def list_skills() -> list[dict]:
    """게시판 전체의 Skill Set과 기술별 서비스 수. 새 글의 기술 이름 표기를 맞출 때 참고하세요."""
    return service.list_skills()


@mcp.tool()
def create_post(
    ctx: Context, title: str, author: str, description: str,
    github_url: str, demo_url: str, deploy_url: str, skills: list[str],
) -> dict:
    """웹 서비스 소개 글을 등록합니다. 모든 항목이 필수입니다 (토큰 필요).

    description은 마크다운(10자 이상), github_url은 github.com 주소, skills는 최대 20개.
    demo_url이 YouTube·Vimeo·mp4·webm이면 페이지에서 바로 재생됩니다.
    """
    _require_token(ctx)
    data = _check(
        ServiceIn, title=title, author=author, description=description, github_url=github_url,
        demo_url=demo_url, deploy_url=deploy_url, skills=skills,
    )
    post_id = db.create_post(data)
    return {"id": post_id, "path": f"/posts/{post_id}"}


@mcp.tool()
def update_post(
    ctx: Context, post_id: int, title: str | None = None, author: str | None = None,
    description: str | None = None, github_url: str | None = None, demo_url: str | None = None,
    deploy_url: str | None = None, skills: list[str] | None = None,
) -> dict:
    """서비스 소개 글에서 넘긴 항목만 수정합니다. skills는 목록 전체가 교체됩니다 (토큰 필요)."""
    _require_token(ctx)
    data = _check(
        ServicePatch, title=title, author=author, description=description, github_url=github_url,
        demo_url=demo_url, deploy_url=deploy_url, skills=skills,
    )
    if not data:
        raise ToolError("바꿀 항목을 하나 이상 넘기세요")
    _found(db.update_post(post_id, data))
    return {"id": post_id, "path": f"/posts/{post_id}"}


@mcp.tool()
def delete_post(ctx: Context, post_id: int) -> dict:
    """서비스 소개 글을 댓글과 함께 삭제합니다 (토큰 필요)."""
    _require_token(ctx)
    _found(db.delete_post(post_id))
    return {"deleted": post_id}


@mcp.tool()
def add_comment(post_id: int, content: str, author: str = "AI 에이전트") -> dict:
    """서비스 소개 글에 댓글을 답니다."""
    data = _check(CommentIn, content=content, author=author)
    return {"id": _found(db.add_comment(post_id, data["content"], data["author"])), "post_id": post_id}


# 서버리스라 세션을 메모리에 둘 수 없으므로 stateless.
# DNS rebinding 보호는 로컬에서만 켠다 (배포에서는 도메인이 여러 개이고 쓰기는 토큰으로 막는다).
http_app = mcp.streamable_http_app(
    streamable_http_path="/mcp", stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False) if ON_VERCEL else None,
)
