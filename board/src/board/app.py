import hmac
import html
import math
import os
import re
import secrets
from pathlib import Path
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field, ValidationError
from starlette.middleware.sessions import SessionMiddleware

from . import db
from .models import ServiceIn, ServicePatch, korean_errors, video_embed

BASE = Path(__file__).parent
PER_PAGE = 12
SITE_NAME = "서비스 쇼케이스"
REPO_URL = "https://github.com/jeonguju05-beep/board-mcp"
REPO_RAW = "https://raw.githubusercontent.com/jeonguju05-beep/board-mcp/master"

# 배포 환경(Vercel)에서는 비밀번호/토큰이 없으면 쓰기를 전부 막는다(fail closed).
# 로컬에서 아무것도 설정하지 않으면 누구나 쓸 수 있는 개발 모드.
ON_VERCEL = bool(os.environ.get("VERCEL"))
ADMIN_PASSWORD = os.environ.get("BOARD_ADMIN_PASSWORD")
API_TOKEN = os.environ.get("BOARD_API_TOKEN")
SECRET_KEY = os.environ.get("BOARD_SECRET_KEY") or secrets.token_hex(32)

app = FastAPI(title=SITE_NAME)
app.add_middleware(
    SessionMiddleware, secret_key=SECRET_KEY, same_site="lax",
    https_only=ON_VERCEL, max_age=60 * 60 * 24 * 7,
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")

# html=False: 본문에 들어온 raw HTML은 이스케이프 처리 (XSS 방지)
md = MarkdownIt("commonmark", {"html": False, "linkify": False, "breaks": True}).enable("table")


def _snippet(text: str, n: int = 110) -> str:
    """목록 카드용 요약: 마크다운을 렌더링한 뒤 글자만 뽑는다 (코드 블록은 뺌).

    본문에 쓴 <, > 같은 기호는 그대로 남고, 템플릿에서 이스케이프되어 글자로 보인다.
    """
    rendered = md.render(text)
    rendered = re.sub(r"<pre>.*?</pre>", " ", rendered, flags=re.S)
    plain = html.unescape(re.sub(r"<[^>]+>", " ", rendered))
    plain = " ".join(plain.split())
    return plain if len(plain) <= n else plain[:n].rstrip() + "…"


templates.env.filters["markdown"] = md.render
templates.env.filters["snippet"] = _snippet
templates.env.filters["video"] = video_embed
templates.env.globals["SITE_NAME"] = SITE_NAME

db.init_db()


# ---------------------------------------------------------------- 권한
def _matches(given: str | None, expected: str | None) -> bool:
    return bool(given and expected) and hmac.compare_digest(given.encode(), expected.encode())


def is_admin(request: Request) -> bool:
    if not ADMIN_PASSWORD:
        return not ON_VERCEL
    return request.session.get("admin") is True


class LoginRequired(Exception):
    pass


@app.exception_handler(LoginRequired)
def _to_login(request: Request, _exc: LoginRequired):
    return RedirectResponse(f"/login?next={quote(request.url.path)}", status_code=303)


def require_admin(request: Request):
    if not is_admin(request):
        raise LoginRequired()


def require_token(authorization: str | None = Header(None)):
    if not API_TOKEN:
        if ON_VERCEL:
            raise HTTPException(503, "서버에 BOARD_API_TOKEN이 설정되지 않았습니다")
        return
    if not _matches(authorization, f"Bearer {API_TOKEN}"):
        raise HTTPException(401, "API 토큰이 올바르지 않습니다")


def render(request: Request, name: str, status_code: int = 200, **ctx):
    if name == "form.html":
        ctx["record_prompt"] = record_prompt(_base(request))
    return templates.TemplateResponse(
        request, name, {"is_admin": is_admin(request), **ctx}, status_code=status_code
    )


# ---------------------------------------------------------------- 로그인
def _safe_next(next_: str | None) -> str:
    ok = next_ and next_.startswith("/") and not next_.startswith(("//", "/\\")) and "\\" not in next_
    return next_ if ok else "/"


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request, next: str = "/"):
    return render(request, "login.html", next=_safe_next(next), error=None)


@app.post("/login")
def login(request: Request, password: str = Form(...), next: str = Form("/")):
    if not _matches(password, ADMIN_PASSWORD):
        return render(request, "login.html", next=_safe_next(next), error="비밀번호가 틀렸습니다")
    request.session["admin"] = True
    return RedirectResponse(_safe_next(next), status_code=303)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


# ---------------------------------------------------------------- HTML 페이지
FORM_FIELDS = ["title", "author", "description", "github_url", "demo_url", "deploy_url", "skills"]


async def _form_values(request: Request) -> dict:
    form = await request.form()
    return {k: str(form.get(k, "")) for k in FORM_FIELDS}


@app.get("/", response_class=HTMLResponse)
def index(request: Request, page: int = 1, q: str | None = None, skill: str | None = None):
    page = max(page, 1)
    posts, total = db.list_posts(page, PER_PAGE, q, skill)
    pages = max(math.ceil(total / PER_PAGE), 1)
    return render(
        request, "index.html",
        posts=posts, page=page, pages=pages, total=total, q=q or "", skill=skill or "",
        top_skills=db.skill_counts()[:12], agent_prompt=register_prompt(_base(request)),
    )


@app.get("/skills", response_class=HTMLResponse)
def skills_page(request: Request):
    return render(request, "skills.html", skills=db.skill_counts())


@app.get("/posts/new", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
def new_post_form(request: Request):
    return render(request, "form.html", post=None, values={}, errors={})


@app.post("/posts/new", dependencies=[Depends(require_admin)])
async def new_post(request: Request):
    values = await _form_values(request)
    try:
        data = ServiceIn(**values)
    except ValidationError as e:
        return render(request, "form.html", 422, post=None, values=values, errors=korean_errors(e))
    post_id = db.create_post(data.model_dump())
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


# ---------------------------------------------------------------- LLM용 텍스트 (llmstxt.org)
MD_TYPE = "text/markdown; charset=utf-8"


def _base(request: Request) -> str:
    return str(request.base_url).rstrip("/")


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


@app.get("/record-demo.md", response_class=PlainTextResponse)
def record_demo_guide(request: Request):
    text = (BASE / "agent" / "record-demo.md").read_text(encoding="utf-8")
    return PlainTextResponse(text.replace("{base}", _base(request)), media_type=MD_TYPE)


def _line(text: str) -> str:
    """사용자 입력을 마크다운 한 줄에 안전하게: 줄바꿈과 링크 괄호를 정리."""
    return " ".join(str(text).split()).replace("[", "(").replace("]", ")")


@app.get("/llms.txt", response_class=PlainTextResponse)
def llms_txt(request: Request):
    base = str(request.base_url).rstrip("/")
    posts, total = db.list_posts(1, 100)
    services = "\n".join(
        f"- [{_line(p['title'])}]({base}/posts/{p['id']}.md): {_line(p['author'])} · {_line(', '.join(p['skills']))}"
        for p in posts
    ) or "- 아직 등록된 서비스가 없습니다."
    more = f"\n- 100개가 넘는 나머지는 [서비스 목록 JSON]({base}/api/posts?page=2&per_page=100)부터 페이지를 넘겨 보세요." if total > 100 else ""
    body = f"""# {SITE_NAME}

> 직접 만든 웹 서비스를 GitHub 저장소, 데모 영상, 배포 링크와 함께 소개하는 게시판입니다. 글 하나가 서비스 하나이며, 서비스 이름·저자·설명·GitHub 링크·데모 영상·배포 링크·Skill Set(사용 기술)이 모두 필수입니다.

- 읽기는 누구나 할 수 있고 인증이 필요 없습니다. 아래 JSON API나 서비스별 마크다운을 쓰세요.
- 등록·수정·삭제는 관리자 웹 로그인 또는 API 토큰(`Authorization: Bearer <토큰>`)이 필요합니다. 토큰은 운영자에게 받아야 하며, 없으면 401이 돌아옵니다.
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

- [Claude Code 플러그인]({REPO_URL}/tree/master/plugin): MCP 서버와 `register-service` 스킬. `/plugin install service-showcase --marketplace jeonguju05-beep/board-mcp`
- [showcase CLI]({REPO_URL}/tree/master/plugin#함께-들어-있는-cli-showcase): 터미널용. `uv tool install "git+{REPO_URL}#subdirectory=plugin/mcp-server"`

## Optional

- [README]({REPO_RAW}/README.md): 프로젝트 구조, 로컬 실행, 배포 방법
- [테스트 보고서]({REPO_RAW}/docs/test-report/README.md): 운영 사이트 실사용 테스트 결과
- [GitHub 저장소]({REPO_URL})
"""
    return PlainTextResponse(body, media_type=MD_TYPE)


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


@app.get("/posts/{post_id}.md", response_class=PlainTextResponse)
def post_markdown(request: Request, post_id: int):
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    base = str(request.base_url).rstrip("/")
    lines = [
        f"# {_line(post['title'])}",
        "",
        f"- 저자: {_line(post['author'])}",
        f"- 배포 링크: {post['deploy_url']}",
        f"- GitHub: {post['github_url']}",
        f"- 데모 영상: {post['demo_url']}",
        f"- Skill Set: {_line(', '.join(post['skills']))}",
        f"- 등록: {post['created_at']}" + (f" · 수정: {post['updated_at']}" if post["updated_at"] != post["created_at"] else ""),
        f"- 웹 페이지: {base}/posts/{post['id']}",
        "",
        "## 설명",
        "",
        _demote_headings(post["description"].strip()),
    ]
    if post["comments"]:
        lines += ["", f"## 댓글 {len(post['comments'])}", ""]
        lines += [f"- {_line(c['author'])} ({c['created_at']}): {_line(c['content'])}" for c in post["comments"]]
    return PlainTextResponse("\n".join(lines) + "\n", media_type=MD_TYPE)


@app.get("/posts/{post_id}", response_class=HTMLResponse)
def view_post(request: Request, post_id: int):
    post = db.get_post(post_id, increment_views=True)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return render(request, "post.html", post=post)


@app.get("/posts/{post_id}/edit", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
def edit_post_form(request: Request, post_id: int):
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    values = {k: post[k] for k in FORM_FIELDS}
    values["skills"] = ", ".join(post["skills"])
    return render(request, "form.html", post=post, values=values, errors={})


@app.post("/posts/{post_id}/edit", dependencies=[Depends(require_admin)])
async def edit_post(request: Request, post_id: int):
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    values = await _form_values(request)
    try:
        data = ServiceIn(**values)  # 폼은 모든 항목을 다시 보내므로 전체 검증
    except ValidationError as e:
        return render(request, "form.html", 422, post=post, values=values, errors=korean_errors(e))
    db.update_post(post_id, data.model_dump())
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.post("/posts/{post_id}/delete", dependencies=[Depends(require_admin)])
def remove_post(post_id: int):
    db.delete_post(post_id)
    return RedirectResponse("/", status_code=303)


@app.post("/posts/{post_id}/comments")
def comment(
    post_id: int,
    content: str = Form(..., min_length=1, max_length=2000),
    author: str = Form("", max_length=30),
):
    if db.add_comment(post_id, content.strip(), author.strip()) is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return RedirectResponse(f"/posts/{post_id}#comments", status_code=303)


# ---------------------------------------------------------------- JSON API
class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    author: str = Field("Claude", max_length=30)


def _url(request: Request, post_id: int) -> str:
    return str(request.url_for("view_post", post_id=post_id))


def _validate(model, body: dict):
    try:
        return model(**body)
    except ValidationError as e:
        raise HTTPException(422, {"message": "입력값을 확인하세요", "errors": korean_errors(e)})


@app.get("/api/posts")
def api_list(page: int = 1, per_page: int = 12, q: str | None = None, skill: str | None = None):
    page, per_page = max(page, 1), min(max(per_page, 1), 100)
    posts, total = db.list_posts(page, per_page, q, skill)
    for p in posts:
        p["description"] = _snippet(p["description"], 200)
    return {"total": total, "page": page, "per_page": per_page, "posts": posts}


@app.get("/api/skills")
def api_skills():
    return [{"skill": s, "count": n} for s, n in db.skill_counts()]


@app.get("/api/posts/{post_id}")
def api_get(post_id: int):
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return post


@app.post("/api/posts", status_code=201, dependencies=[Depends(require_token)])
def api_create(body: dict, request: Request):
    data = _validate(ServiceIn, body)
    post_id = db.create_post(data.model_dump())
    return {"id": post_id, "url": _url(request, post_id)}


@app.patch("/api/posts/{post_id}", dependencies=[Depends(require_token)])
def api_update(post_id: int, body: dict, request: Request):
    data = _validate(ServicePatch, body).model_dump(exclude_none=True)
    if not data:
        raise HTTPException(422, "바꿀 항목이 없습니다")
    if not db.update_post(post_id, data):
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return {"id": post_id, "url": _url(request, post_id)}


@app.delete("/api/posts/{post_id}", dependencies=[Depends(require_token)])
def api_delete(post_id: int):
    if not db.delete_post(post_id):
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return {"deleted": post_id}


@app.post("/api/posts/{post_id}/comments", status_code=201, dependencies=[Depends(require_token)])
def api_comment(post_id: int, body: CommentIn, request: Request):
    comment_id = db.add_comment(post_id, body.content.strip(), body.author.strip())
    if comment_id is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return {"id": comment_id, "post_id": post_id, "url": _url(request, post_id) + "#comments"}
