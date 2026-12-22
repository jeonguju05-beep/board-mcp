"""AI 에이전트용 글: 복사용 프롬프트, llms.txt, 녹화 가이드, 글별 마크다운 (llmstxt.org)."""

import re
from pathlib import Path

SITE_NAME = "서비스 쇼케이스"
REPO_URL = "https://github.com/jeonguju05-beep/board-mcp"
REPO_RAW = "https://raw.githubusercontent.com/jeonguju05-beep/board-mcp/master"
GUIDE = Path(__file__).parent / "agent" / "record-demo.md"


def line(text: str) -> str:
    """사용자 입력을 마크다운 한 줄에 안전하게: 줄바꿈과 링크 괄호를 정리."""
    return " ".join(str(text).split()).replace("[", "(").replace("]", ")")


def register_prompt(base: str) -> str:
    """홈의 '프롬프트 복사' 버튼: 아무 AI 에이전트에나 붙여 넣는 등록 요청."""
    return f"""내가 만든 웹 서비스를 '{SITE_NAME}'({base})에 등록해줘.

1. {base}/llms.txt 를 읽고 필수 항목과 등록 방법을 확인해.
2. 대상은 지금 열려 있는 저장소야. 비어 있거나 서비스가 아니면 어떤 저장소인지 나한테 물어봐.
3. 서비스 이름, 설명, GitHub 링크, 배포 링크, 사용 기술은 저장소에서 찾아서 채워. 지어내지 말고, 못 찾은 것만 물어봐.
4. 데모 영상이 없으면 멈추지 말고 {base}/record-demo.md 를 따라 배포된 서비스를 직접 녹화해. 로그인처럼 내가 해야 하는 화면이 있으면 녹화 창을 띄우고 내가 조작하도록 안내해.
5. 영상을 공개로 올리기 전과 글을 등록하기 전에 나한테 보여주고 확인받아."""


def record_prompt(base: str) -> str:
    """등록 폼의 '녹화 프롬프트 복사' 버튼: 영상만 만들 때."""
    return f"""{base}/record-demo.md 를 읽고, 지금 열려 있는 저장소의 배포된 서비스를 30~90초 데모 영상으로 녹화해줘.

- 할 수 있으면 네가 직접 화면을 조작해서 녹화해. 로그인처럼 내가 해야 하는 화면이 있으면 녹화 창을 띄우고 내가 조작하도록 안내해.
- 배포 주소를 못 찾으면 나한테 물어봐.
- 녹화한 영상을 나한테 먼저 보여주고, 내가 확인하면 공개 주소를 만들어서 알려줘."""


def record_guide(base: str) -> str:
    return GUIDE.read_text(encoding="utf-8").replace("{base}", base)


def llms_txt(base: str, posts: list[dict], total: int) -> str:
    services = "\n".join(
        f"- [{line(p['title'])}]({base}/posts/{p['id']}.md): {line(p['author'])} · {line(', '.join(p['skills']))}"
        for p in posts
    ) or "- 아직 등록된 서비스가 없습니다."
    more = f"\n- 100개가 넘는 나머지는 [서비스 목록 JSON]({base}/api/posts?page=2&per_page=100)부터 페이지를 넘겨 보세요." if total > 100 else ""
    body = f"""# {SITE_NAME}

> 직접 만든 웹 서비스를 GitHub 저장소, 데모 영상, 배포 링크와 함께 소개하는 게시판입니다. 글 하나가 서비스 하나이며, 서비스 이름·저자·설명·GitHub 링크·데모 영상·배포 링크·Skill Set(사용 기술)이 모두 필수입니다.

- 읽기는 누구나 할 수 있고 인증이 필요 없습니다. 아래 JSON API나 서비스별 마크다운을 쓰세요.
- 댓글은 누구나 달 수 있습니다. 글 등록·수정·삭제는 관리자 로그인 또는 API 토큰(`Authorization: Bearer <토큰>`)이 필요합니다. 토큰은 운영자에게 받아야 하며, 없으면 401이 돌아옵니다.
- 등록할 때 값을 지어내지 마세요. 데모 영상과 배포 링크는 실제 주소여야 하고, 모르는 항목은 사람에게 물어보세요.
- 데모 영상이 없으면 거기서 멈추지 마세요. [데모 영상 녹화 가이드]({base}/record-demo.md)를 따라 배포된 서비스를 직접 녹화하거나, 녹화 창을 띄워 사용자가 조작하도록 안내하세요.
- 영상을 공개로 올리기 전과 글을 등록하기 전에 사용자에게 보여주고 확인을 받으세요.
- 설명(description)은 마크다운입니다. HTML은 글자로 표시됩니다.

## 등록된 서비스

{services}{more}

## 등록 절차

1. 저장소에서 서비스 이름, 설명, GitHub 링크, 배포 링크, 사용 기술을 찾습니다. 저자와 못 찾은 항목은 사용자에게 확인합니다.
2. 데모 영상 주소가 없으면 [녹화 가이드]({base}/record-demo.md)대로 만듭니다.
3. 모든 항목을 사용자에게 보여주고 확인받습니다.
4. 아래 플러그인의 `create_post`, `showcase create`, 또는 `POST /api/posts`로 등록하고 글 주소를 알려줍니다. API 토큰이 없으면 정리한 내용을 사용자에게 주고 운영자에게 토큰을 받도록 안내합니다.

## API

- [서비스 목록]({base}/api/posts): JSON. `q`(검색), `skill`(기술 필터), `page`, `per_page`(최대 100) 쿼리를 받습니다. 목록의 description은 200자 요약입니다.
- [서비스 하나]({base}/api/posts/1): `/api/posts/{{id}}`. 전체 설명과 댓글을 포함한 JSON.
- [서비스 하나 (마크다운)]({base}/posts/1.md): `/posts/{{id}}.md`. 사람이 읽는 상세 페이지의 마크다운판.
- [Skill Set]({base}/api/skills): 기술별 서비스 수.
- [OpenAPI 문서]({base}/docs): 등록(`POST /api/posts`), 수정(`PATCH /api/posts/{{id}}`), 삭제(`DELETE /api/posts/{{id}}`), 댓글(`POST /api/posts/{{id}}/comments`)의 요청 형식.

## 도구

- [원격 MCP 서버]({base}/mcp): 설치 없이 주소로 연결합니다(Streamable HTTP). 조회와 댓글은 바로 쓰고, 등록·수정·삭제는 `Authorization: Bearer <토큰>` 헤더가 필요합니다. 예: `claude mcp add --transport http showcase {base}/mcp`
- [Claude Code 플러그인]({REPO_URL}/tree/master/plugin): MCP 서버와 `register-service` 스킬. `/plugin install service-showcase --marketplace jeonguju05-beep/board-mcp`
- [showcase CLI]({REPO_URL}/tree/master/plugin#함께-들어-있는-cli-showcase): 터미널용. `uv tool install "git+{REPO_URL}#subdirectory=plugin/mcp-server"`

## Optional

- [README]({REPO_RAW}/README.md): 프로젝트 구조, 로컬 실행, 배포 방법
- [테스트 보고서]({REPO_RAW}/docs/test-report/README.md): 운영 사이트 실사용 테스트 결과
- [GitHub 저장소]({REPO_URL})
"""
    return body


def _demote_headings(md_text: str, by: int = 2) -> str:
    """설명 안의 제목을 문서 구조보다 아래 단계로 (코드 블록 안은 그대로)."""
    out, fence = [], False
    for line in md_text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and (m := re.match(r"^(#{1,6})(\s.*)$", line)):
            line = "#" * min(len(m[1]) + by, 6) + m[2]
        out.append(line)
    return "\n".join(out)


def post_markdown(base: str, post: dict) -> str:
    lines = [
        f"# {line(post['title'])}",
        "",
        f"- 저자: {line(post['author'])}",
        f"- 배포 링크: {post['deploy_url']}",
        f"- GitHub: {post['github_url']}",
        f"- 데모 영상: {post['demo_url']}",
        f"- Skill Set: {line(', '.join(post['skills']))}",
        f"- 등록: {post['created_at']}" + (f" · 수정: {post['updated_at']}" if post["updated_at"] != post["created_at"] else ""),
        f"- 웹 페이지: {base}/posts/{post['id']}",
        "",
        "## 설명",
        "",
        _demote_headings(post["description"].strip()),
    ]
    if post["comments"]:
        lines += ["", f"## 댓글 {len(post['comments'])}", ""]
        lines += [f"- {line(c['author'])} ({c['created_at']}): {line(c['content'])}" for c in post["comments"]]
    return "\n".join(lines) + "\n"
