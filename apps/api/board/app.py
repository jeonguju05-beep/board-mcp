"""서비스 쇼케이스 API. 화면은 apps/web(React)과 apps/mobile(Expo)이 그린다."""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse

from . import auth, db, models as m, service, texts
from .mcp_http import http_app as mcp_app, mcp

MD_TYPE = "text/markdown; charset=utf-8"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title=f"{texts.SITE_NAME} API", version="1.0.0", lifespan=lifespan,
    description="조회와 댓글은 누구나. 글 등록·수정·삭제는 로그인 쿠키 또는 `Authorization: Bearer <토큰>`이 필요합니다.",
)
db.init_db()

admin_only = [Depends(auth.require_admin)]


@app.exception_handler(RequestValidationError)
def _invalid(_request: Request, exc: RequestValidationError):
    return JSONResponse({"detail": {"message": "입력값을 확인하세요", "errors": m.korean_errors(exc)}}, 422)


def _base(request: Request) -> str:
    return str(request.base_url).rstrip("/")


def _url(request: Request, post_id: int) -> str:
    return f"{_base(request)}/posts/{post_id}"


def _found(value):
    if not value:
        raise HTTPException(404, "글을 찾을 수 없습니다")
    return value


# ---------------------------------------------------------------- 글
@app.get("/api/posts", response_model=m.PostList, tags=["posts"], summary="목록·검색·기술 필터")
def list_posts(page: int = 1, per_page: int = 12, q: str | None = None, skill: str | None = None):
    return service.list_posts(page, per_page, q, skill)


@app.get("/api/posts/{post_id}", response_model=m.PostDetail, tags=["posts"], summary="글 하나와 댓글")
def get_post(post_id: int):
    return _found(service.get_post(post_id))


@app.post("/api/posts", response_model=m.Saved, status_code=201, dependencies=admin_only, tags=["posts"], summary="등록")
def create_post(body: m.ServiceIn, request: Request):
    post_id = db.create_post(body.model_dump())
    return {"id": post_id, "url": _url(request, post_id)}


@app.patch("/api/posts/{post_id}", response_model=m.Saved, dependencies=admin_only, tags=["posts"], summary="넘긴 항목만 수정")
def update_post(post_id: int, body: m.ServicePatch, request: Request):
    data = body.model_dump(exclude_none=True)
    if not data:
        raise HTTPException(422, "바꿀 항목이 없습니다")
    _found(db.update_post(post_id, data))
    return {"id": post_id, "url": _url(request, post_id)}


@app.delete("/api/posts/{post_id}", response_model=m.Deleted, dependencies=admin_only, tags=["posts"], summary="삭제")
def delete_post(post_id: int):
    _found(db.delete_post(post_id))
    return {"deleted": post_id}


@app.post("/api/posts/{post_id}/view", response_model=m.Views, tags=["posts"], summary="조회수 1 올리기")
def view_post(post_id: int):
    return {"views": _found(db.add_view(post_id))}


@app.post("/api/posts/{post_id}/comments", response_model=m.SavedComment, status_code=201, tags=["posts"], summary="댓글 (누구나)")
def add_comment(post_id: int, body: m.CommentIn, request: Request):
    comment_id = _found(db.add_comment(post_id, body.content, body.author))
    return {"id": comment_id, "post_id": post_id, "url": _url(request, post_id) + "#comments"}


@app.get("/api/skills", response_model=list[m.SkillCount], tags=["posts"], summary="기술별 서비스 수")
def list_skills():
    return service.list_skills()


# ---------------------------------------------------------------- 로그인
@app.post("/api/auth/login", response_model=m.Session, tags=["auth"], summary="관리자 로그인")
def login(body: m.LoginIn, response: Response):
    if not auth.check_password(body.password):
        raise HTTPException(401, "비밀번호가 틀렸습니다")
    token = auth.issue_session()
    response.set_cookie(auth.COOKIE, token, max_age=auth.MAX_AGE, httponly=True, secure=auth.ON_VERCEL, samesite="lax")
    return {"admin": True, "token": token, "expires_in": auth.MAX_AGE}


@app.post("/api/auth/logout", response_model=m.Me, tags=["auth"], summary="로그아웃 (쿠키 삭제)")
def logout(response: Response):
    response.delete_cookie(auth.COOKIE)
    return {"admin": False}


@app.get("/api/auth/me", response_model=m.Me, tags=["auth"], summary="지금 관리자인지")
def me(request: Request):
    return {"admin": auth.is_admin(request)}


# ---------------------------------------------------------------- AI 에이전트용
@app.get("/api/prompts", response_model=m.Prompts, tags=["agent"], summary="복사용 에이전트 프롬프트")
def prompts(request: Request):
    base = _base(request)
    return {"register_service": texts.register_prompt(base), "record_demo": texts.record_prompt(base)}


@app.get("/llms.txt", response_class=PlainTextResponse, tags=["agent"])
def llms_txt(request: Request):
    return PlainTextResponse(texts.llms_txt(_base(request), *db.list_posts(1, 100)), media_type=MD_TYPE)


@app.get("/record-demo.md", response_class=PlainTextResponse, tags=["agent"])
def record_demo(request: Request):
    return PlainTextResponse(texts.record_guide(_base(request)), media_type=MD_TYPE)


@app.get("/posts/{post_id}.md", response_class=PlainTextResponse, tags=["agent"])
def post_markdown(request: Request, post_id: int):
    return PlainTextResponse(texts.post_markdown(_base(request), _found(db.get_post(post_id))), media_type=MD_TYPE)


app.router.routes.extend(mcp_app.routes)  # /mcp
