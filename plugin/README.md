# service-showcase (Claude Code 플러그인)

[서비스 쇼케이스 게시판](https://board-mcp-sand.vercel.app)에 Claude Code가 웹 서비스 소개 글을 바로 등록하게 해 주는 플러그인입니다.

- **MCP 서버 `board`**: 서비스 등록·조회·수정·삭제, 댓글, Skill Set 조회 (`create_post`, `list_posts`, `list_skills`, `get_post`, `update_post`, `delete_post`, `add_comment`)
- **스킬 `register-service`**: 저장소에서 GitHub 링크·배포 링크·기술 스택을 찾아 채우고, 데모 영상처럼 못 찾은 필수 항목은 물어본 뒤 확인을 받고 등록

## 설치

필요: [uv](https://docs.astral.sh/uv/) (MCP 서버를 `uv run`으로 실행합니다)

```
/plugin install service-showcase --marketplace jeonguju05-beep/board-mcp
```

예전 Claude Code라면:

```
/plugin marketplace add jeonguju05-beep/board-mcp
/plugin install service-showcase@service-showcase
```

설치할 때 두 값을 묻습니다.

| 옵션 | 설명 |
|---|---|
| `board_url` | 게시판 주소. 기본값 `https://board-mcp-sand.vercel.app` |
| `api_token` | 게시판 서버의 `BOARD_API_TOKEN` (등록·수정·삭제용, 안전하게 저장됨). 읽기만 할 거라면 비워 둬도 됩니다 |

나중에 바꾸려면 `claude plugin configure service-showcase`.

## 사용

"이 프로젝트 쇼케이스에 등록해줘" → `register-service` 스킬이 필수 항목 7개(서비스 이름, 저자, 설명, GitHub 링크, 데모 영상, 배포 링크, Skill Set)를 모아 표로 보여주고, 확인을 받으면 등록합니다.

## 라이선스

[MIT](LICENSE)
