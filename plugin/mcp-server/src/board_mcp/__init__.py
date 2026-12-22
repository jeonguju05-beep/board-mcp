"""웹 서비스 소개 게시판(서비스 쇼케이스)에 글을 쓰고 읽는 MCP 서버 (stdio).

같은 패키지의 `showcase` 명령(cli.py)도 이 서버와 같은 BoardClient를 쓴다.
"""

import os
from functools import wraps

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .client import BoardClient, BoardError

board = BoardClient(
    os.environ.get("BOARD_URL", "http://127.0.0.1:8000"),
    os.environ.get("BOARD_API_TOKEN"),
)

mcp = MCPServer(
    "board",
    instructions=(
        "웹 서비스를 소개하는 게시판입니다. 글 하나가 서비스 하나이고, 서비스 이름·저자·설명·"
        "GitHub 링크·데모 영상 링크·배포 링크·Skill Set(사용 기술)이 모두 필수입니다. "
        "값을 지어내지 말고, 모르는 항목은 사용자에게 물어본 뒤 등록하세요. "
        "데모 영상이 없으면 멈추지 말고 "
        f"{board.url}/record-demo.md 가이드대로 직접 녹화하거나, 녹화 창을 띄워 사용자가 조작하도록 안내하세요."
    ),
    log_level="WARNING",
)


def tool(fn):
    """BoardError를 ToolError로 바꿔서 Claude가 오류 내용을 볼 수 있게 한다."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except BoardError as e:
            raise ToolError(str(e)) from e

    return mcp.tool()(wrapper)


@tool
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
    return board.create_post(
        title=title, author=author, description=description, github_url=github_url,
        demo_url=demo_url, deploy_url=deploy_url, skills=skills,
    )


@tool
def list_posts(page: int = 1, per_page: int = 12, query: str | None = None, skill: str | None = None) -> dict:
    """등록된 서비스 목록을 최신순으로 가져옵니다.

    Args:
        query: 이름·설명·기술·저자에서 검색
        skill: 이 기술을 쓴 서비스만 (대소문자 무시, 정확히 일치)
    """
    return board.list_posts(page, per_page, query, skill)


@tool
def list_skills() -> list:
    """게시판 전체의 Skill Set: 기술마다 그 기술을 쓴 서비스 수. 새 글의 기술 이름 표기를 맞출 때 참고하세요."""
    return board.list_skills()


@tool
def get_post(post_id: int) -> dict:
    """서비스 소개 글 하나의 전체 내용과 댓글을 가져옵니다."""
    return board.get_post(post_id)


@tool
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
    return board.update_post(
        post_id, title=title, author=author, description=description, github_url=github_url,
        demo_url=demo_url, deploy_url=deploy_url, skills=skills,
    )


@tool
def delete_post(post_id: int) -> dict:
    """서비스 소개 글을 삭제합니다 (댓글도 함께 삭제됨)."""
    return board.delete_post(post_id)


@tool
def add_comment(post_id: int, content: str, author: str = "Claude") -> dict:
    """서비스 소개 글에 댓글을 답니다."""
    return board.add_comment(post_id, content, author)


def main() -> None:
    mcp.run()
