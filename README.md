# 게시판 + Claude Code MCP

- `board/` — FastAPI + SQLite 게시판 사이트 (목록·검색·글쓰기·수정·삭제·댓글, 마크다운 본문)
- `board-mcp/` — 게시판 API를 호출하는 MCP 서버 (uv, stdio)

## 1. 게시판 실행

```bash
cd board
uv run board          # http://127.0.0.1:8000
```

로컬에서는 기본적으로 SQLite(`./board.db`)를 쓰고, 아무 설정이 없으면 누구나 글을 쓸 수 있는 개발 모드입니다.

| 환경변수 | 설명 |
|---|---|
| `DATABASE_URL` | 있으면 Postgres 사용 (배포 시 Neon) |
| `BOARD_ADMIN_PASSWORD` | 관리자 비밀번호. 글쓰기·수정·삭제는 로그인한 관리자만 |
| `BOARD_API_TOKEN` | API 쓰기(MCP)용 Bearer 토큰 |
| `BOARD_SECRET_KEY` | 로그인 세션 서명 키 |
| `BOARD_DB`, `BOARD_PORT` | 로컬 SQLite 경로, 포트 |

Vercel에서는 비밀번호·토큰이 없으면 쓰기가 전부 막힙니다. 읽기와 웹 댓글은 누구나 가능합니다.

## 배포 (Vercel + Neon)

```bash
cd board
vercel link
vercel integration add neon          # DATABASE_URL 자동 설정
vercel env add BOARD_ADMIN_PASSWORD production --sensitive
vercel env add BOARD_API_TOKEN production --sensitive
vercel env add BOARD_SECRET_KEY production --sensitive
vercel deploy --prod
```

## 2. Claude Code에 연결

루트의 `.mcp.json`에 `board` 서버가 등록되어 있습니다. 기본은 로컬 서버(`http://127.0.0.1:8000`)이고,
`BOARD_URL`, `BOARD_API_TOKEN` 환경변수를 설정하면 그 서버로 붙습니다. 이 폴더에서 `claude`를 실행하면 승인 후 바로 쓸 수 있습니다.

배포된 게시판에 붙이려면 (토큰은 저장소에 넣지 말고 이렇게 로컬 설정에):

```bash
claude mcp add board --scope local -e BOARD_URL=https://<배포주소> -e BOARD_API_TOKEN=<토큰> -- uv run --directory <절대경로>/board-mcp board-mcp
```

### 도구

| 도구 | 설명 |
|---|---|
| `create_post(title, content, author?)` | 새 글 작성 |
| `list_posts(page?, per_page?, query?)` | 목록·검색 |
| `get_post(post_id)` | 본문 + 댓글 |
| `update_post(post_id, title?, content?)` | 수정 |
| `delete_post(post_id)` | 삭제 |
| `add_comment(post_id, content, author?)` | 댓글 |

예: "게시판에 오늘 작업 요약 글 써줘"

## REST API

`GET/POST /api/posts`, `GET/PATCH/DELETE /api/posts/{id}`, `POST /api/posts/{id}/comments` — 문서는 http://127.0.0.1:8000/docs
