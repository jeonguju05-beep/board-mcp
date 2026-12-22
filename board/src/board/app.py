import math
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field

from . import db

BASE = Path(__file__).parent
PER_PAGE = 10
API_TOKEN = os.environ.get("BOARD_API_TOKEN")  # 설정하면 API 쓰기 요청에 토큰 필요

app = FastAPI(title="게시판")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")

# html=False: 본문에 들어온 raw HTML은 이스케이프 처리 (XSS 방지)
md = MarkdownIt("commonmark", {"html": False, "linkify": False, "breaks": True}).enable("table")
templates.env.filters["markdown"] = md.render

db.init_db()


# ---------------------------------------------------------------- HTML 페이지
@app.get("/", response_class=HTMLResponse)
def index(request: Request, page: int = 1, q: str | None = None):
    page = max(page, 1)
    posts, total = db.list_posts(page, PER_PAGE, q)
    pages = max(math.ceil(total / PER_PAGE), 1)
    return templates.TemplateResponse(
        request, "index.html",
        {"posts": posts, "page": page, "pages": pages, "total": total, "q": q or ""},
    )


@app.get("/posts/new", response_class=HTMLResponse)
def new_post_form(request: Request):
    return templates.TemplateResponse(request, "form.html", {"post": None})


@app.post("/posts/new")
def new_post(title: str = Form(...), content: str = Form(...), author: str = Form("")):
    post_id = db.create_post(title.strip(), content, author.strip())
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.get("/posts/{post_id}", response_class=HTMLResponse)
def view_post(request: Request, post_id: int):
    post = db.get_post(post_id, increment_views=True)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return templates.TemplateResponse(request, "post.html", {"post": post})


@app.get("/posts/{post_id}/edit", response_class=HTMLResponse)
def edit_post_form(request: Request, post_id: int):
    post = db.get_post(post_id)
    if post is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return templates.TemplateResponse(request, "form.html", {"post": post})


@app.post("/posts/{post_id}/edit")
def edit_post(post_id: int, title: str = Form(...), content: str = Form(...)):
    if not db.update_post(post_id, title.strip(), content):
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return RedirectResponse(f"/posts/{post_id}", status_code=303)


@app.post("/posts/{post_id}/delete")
def remove_post(post_id: int):
    db.delete_post(post_id)
    return RedirectResponse("/", status_code=303)


@app.post("/posts/{post_id}/comments")
def comment(post_id: int, content: str = Form(...), author: str = Form("")):
    if db.add_comment(post_id, content.strip(), author.strip()) is None:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return RedirectResponse(f"/posts/{post_id}#comments", status_code=303)


# ---------------------------------------------------------------- JSON API
def require_token(authorization: str | None = Header(None)):
    if API_TOKEN and authorization != f"Bearer {API_TOKEN}":
        raise HTTPException(401, "API 토큰이 올바르지 않습니다")


class PostIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    author: str = "Claude"


class PostPatch(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    content: str | None = Field(None, min_length=1)


class CommentIn(BaseModel):
    content: str = Field(min_length=1)
    author: str = "Claude"


def _url(request: Request, post_id: int) -> str:
    return str(request.url_for("view_post", post_id=post_id))


@app.get("/api/posts")
def api_list(page: int = 1, per_page: int = 10, q: str | None = None):
    per_page = min(max(per_page, 1), 100)
    posts, total = db.list_posts(max(page, 1), per_page, q)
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
