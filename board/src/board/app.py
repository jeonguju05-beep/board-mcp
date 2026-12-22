import hmac
import math
import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

from . import db

BASE = Path(__file__).parent
PER_PAGE = 10

# 배포 환경(Vercel)에서는 비밀번호/토큰이 없으면 쓰기를 전부 막는다(fail closed).
# 로컬에서 아무것도 설정하지 않으면 누구나 쓸 수 있는 개발 모드.
ON_VERCEL = bool(os.environ.get("VERCEL"))
ADMIN_PASSWORD = os.environ.get("BOARD_ADMIN_PASSWORD")
API_TOKEN = os.environ.get("BOARD_API_TOKEN")
SECRET_KEY = os.environ.get("BOARD_SECRET_KEY") or secrets.token_hex(32)

app = FastAPI(title="게시판")
app.add_middleware(
    SessionMiddleware, secret_key=SECRET_KEY, same_site="lax",
    https_only=ON_VERCEL, max_age=60 * 60 * 24 * 7,
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")

# html=False: 본문에 들어온 raw HTML은 이스케이프 처리 (XSS 방지)
md = MarkdownIt("commonmark", {"html": False, "linkify": False, "breaks": True}).enable("table")
templates.env.filters["markdown"] = md.render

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
    return RedirectResponse(f"/login?next={request.url.path}", status_code=303)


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


def render(request: Request, name: str, **ctx):
    return templates.TemplateResponse(request, name, {"is_admin": is_admin(request), **ctx})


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
@app.get("/", response_class=HTMLResponse)
def index(request: Request, page: int = 1, q: str | None = None):
    page = max(page, 1)
    posts, total = db.list_posts(page, PER_PAGE, q)
    pages = max(math.ceil(total / PER_PAGE), 1)
    return render(request, "index.html", posts=posts, page=page, pages=pages, total=total, q=q or "")


@app.get("/posts/new", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
def new_post_form(request: Request):
    return render(request, "form.html", post=None)


@app.post("/posts/new", dependencies=[Depends(require_admin)])
def new_post(
    title: str = Form(..., max_length=200),
    content: str = Form(..., max_length=50000),
    author: str = Form("", max_length=30),
):
    post_id = db.create_post(title.strip(), content, author.strip())
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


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
    return render(request, "form.html", post=post)


@app.post("/posts/{post_id}/edit", dependencies=[Depends(require_admin)])
def edit_post(
    post_id: int,
    title: str = Form(..., max_length=200),
    content: str = Form(..., max_length=50000),
):
    if not db.update_post(post_id, title.strip(), content):
        raise HTTPException(404, "글을 찾을 수 없습니다")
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
class PostIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=50000)
    author: str = Field("Claude", max_length=30)


class PostPatch(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    content: str | None = Field(None, min_length=1, max_length=50000)


class CommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    author: str = Field("Claude", max_length=30)


def _url(request: Request, post_id: int) -> str:
    return str(request.url_for("view_post", post_id=post_id))


@app.get("/api/posts")
def api_list(page: int = 1, per_page: int = 10, q: str | None = None):
    page, per_page = max(page, 1), min(max(per_page, 1), 100)
    posts, total = db.list_posts(page, per_page, q)
    return {"total": total, "page": page, "per_page": per_page, "posts": posts}


@app.get("/api/posts/{post_id}")
def api_get(post_id: int):
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return post


@app.post("/api/posts", status_code=201, dependencies=[Depends(require_token)])
def api_create(body: PostIn, request: Request):
    post_id = db.create_post(body.title.strip(), body.content, body.author.strip())
    return {"id": post_id, "url": _url(request, post_id)}


@app.patch("/api/posts/{post_id}", dependencies=[Depends(require_token)])
def api_update(post_id: int, body: PostPatch, request: Request):
    if not db.update_post(post_id, body.title, body.content):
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
