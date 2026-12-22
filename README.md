# 게시판 + Claude Code MCP

- `board/` — FastAPI + SQLite 게시판 사이트 (목록·검색·글쓰기·수정·삭제·댓글, 마크다운 본문)
- `board-mcp/` — 게시판 API를 호출하는 MCP 서버 (uv, stdio)

## 1. 게시판 실행

```bash
cd board
uv run board          # http://127.0.0.1:8000
```

환경변수: `BOARD_PORT`(기본 8000), `BOARD_DB`(기본 `./board.db`), `BOARD_API_TOKEN`(설정 시 API 쓰기에 토큰 필요).

## 2. Claude Code에 연결

루트의 `.mcp.json`에 `board` 서버가 등록되어 있습니다. 이 폴더에서 `claude`를 실행하면 승인 후 바로 쓸 수 있습니다.
다른 폴더에서도 쓰려면:

```bash
claude mcp add board --scope user -e BOARD_URL=http://127.0.0.1:8000 -- uv run --directory <절대경로>/board-mcp board-mcp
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
