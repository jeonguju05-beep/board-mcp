# service-showcase (Claude Code 플러그인)

[서비스 쇼케이스 게시판](https://board-mcp-sand.vercel.app)에 Claude Code가 웹 서비스 소개 글을 바로 등록하게 해 주는 플러그인입니다.

- **MCP 서버 `board`**: 서비스 등록·조회·수정·삭제, 댓글, Skill Set 조회 (`create_post`, `list_posts`, `list_skills`, `get_post`, `update_post`, `delete_post`, `add_comment`)
- **스킬 `register-service`**: 저장소에서 GitHub 링크·배포 링크·기술 스택을 찾아 채우고, 데모 영상이 없으면 직접 녹화하거나 사용자가 조작해 녹화하도록 안내한 뒤, 확인을 받고 등록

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

## 함께 들어 있는 CLI (`showcase`)

MCP 서버와 같은 패키지에 들어 있는 명령줄 도구입니다. 사람이 터미널에서, 또는 스크립트·CI에서 게시판을 다룰 때 씁니다.

```bash
uv tool install "git+https://github.com/jeonguju05-beep/board-mcp#subdirectory=plugin/mcp-server"
showcase config set token          # API 토큰을 숨겨서 입력 (등록·수정·삭제·댓글용)
```

| 명령 | 하는 일 |
|---|---|
| `showcase list [-q 검색어] [-s 기술]` | 서비스 목록·검색·기술 필터 |
| `showcase get <id>` | 전체 내용과 댓글 |
| `showcase skills` | 전체 Skill Set과 서비스 수 |
| `showcase create --title … --author … --github … --demo … --deploy … -k 기술 --description …` | 등록 (모든 항목 필수) |
| `showcase update <id> [바꿀 항목]` | 넘긴 항목만 수정 |
| `showcase delete <id> [-y]` | 삭제 (확인 후) |
| `showcase comment <id> "내용" [--author 이름]` | 댓글 |
| `showcase register [폴더] [--demo URL] [--dry-run]` | 저장소에서 GitHub 링크·저자·Skill Set·설명을 찾아 채우고, 빈 항목은 묻고, 확인받은 뒤 등록 (`register-service` 스킬의 CLI판) |
| `showcase open [id]` | 브라우저로 열기 |
| `showcase config show\|set\|unset` | 게시판 주소·토큰 저장 |

- 모든 명령에 `--json`을 붙이면 JSON으로 출력합니다.
- 주소와 토큰은 `--url`/`--token` 옵션 > `BOARD_URL`/`BOARD_API_TOKEN` 환경변수 > 설정 파일 > 기본값(배포 사이트) 순으로 씁니다.
- 설명이 길면 `--description-file 파일` 또는 `--description-file -`(표준입력)을 쓰세요.
- 실패하면 종료 코드 1(API 오류) 또는 2(잘못된 인자)를 돌려줍니다.

## 라이선스

[MIT](LICENSE)
