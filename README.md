# 서비스 쇼케이스 + Claude Code MCP

웹 서비스를 소개하는 게시판입니다. 글 하나가 서비스 하나이고, 아래 항목이 **모두 필수**입니다.

| 항목 | 필드 |
|---|---|
| 서비스 이름 | `title` |
| 저자 | `author` |
| 설명 (마크다운) | `description` |
| GitHub 링크 | `github_url` (github.com만) |
| 데모 영상 | `demo_url` (YouTube·Vimeo·mp4는 페이지에서 바로 재생) |
| 배포 링크 | `deploy_url` |
| Skill Set | `skills` (사용 기술 1~20개) |

`/skills` 페이지에서 전체 기술을 보고, 기술을 누르면 그 기술을 쓴 서비스만 모아 볼 수 있습니다.

- `apps/api/` — 백엔드. FastAPI JSON API + 원격 MCP 서버(`/mcp`) (로컬 SQLite / 배포 Neon Postgres)
- `apps/web/` — 웹 프런트엔드. React + Vite + TypeScript
- `apps/mobile/` — 모바일 앱. Expo(React Native), Android에서 확인
- `vercel.json` — 웹과 API를 한 주소로 묶는 Vercel Services 설정
- `plugin/` — Claude Code 플러그인 `service-showcase`
  - `mcp-server/` — 사이트 API 클라이언트: MCP 서버(`board-mcp`)와 CLI(`showcase`)
  - `skills/register-service/` — 필수 항목을 저장소에서 찾아 채우고, 없는 건 물어본 뒤 등록하는 스킬
- `.claude-plugin/marketplace.json` — 이 저장소를 플러그인 마켓플레이스로 쓰기 위한 목록
- `docs/test-report/` — 배포 사이트 실사용 테스트 보고서 (20개 항목, 스크린샷 19장)

## 1. 실행

```bash
# API  http://127.0.0.1:8000  (문서: /docs)
cd apps/api && uv run board

# 웹   http://localhost:5173  (/api 등은 8000번으로 프록시)
cd apps/web && npm install && npm run dev
```

API 포트를 바꿨다면 웹은 `API_URL=http://127.0.0.1:8010 npm run dev`처럼 실행합니다.
로컬에서는 SQLite(`apps/api/board.db`)를 쓰고, 아무 설정이 없으면 누구나 글을 쓸 수 있는 개발 모드입니다.

| 환경변수 (API) | 설명 |
|---|---|
| `DATABASE_URL` | 있으면 Postgres 사용 (배포 시 Neon) |
| `BOARD_ADMIN_PASSWORD` | 관리자 비밀번호 (웹·앱 로그인) |
| `BOARD_API_TOKEN` | MCP·CLI용 Bearer 토큰 |
| `BOARD_SECRET_KEY` | 로그인 토큰 서명 키 |
| `BOARD_DB`, `BOARD_PORT` | 로컬 SQLite 경로, 포트 |

Vercel에서는 비밀번호·토큰이 없으면 쓰기가 전부 막힙니다. 읽기와 댓글은 누구나 가능합니다.

### 모바일 앱

JDK와 Android SDK가 필요합니다(Android Studio에 들어 있음). 네이티브 모듈을 쓰므로 Expo Go 대신 직접 빌드합니다.

```bash
cd apps/mobile && npm install
npx expo run:android                                   # 운영 API에 연결
EXPO_PUBLIC_API_URL=http://10.0.2.2:8000 npx expo run:android   # 에뮬레이터에서 내 PC의 API에 연결
```

### 테스트

```bash
cd apps/api && uv run pytest
cd apps/web && npm run build         # 타입 검사 + 빌드
cd apps/mobile && npm run typecheck
```

## API

전체 형식은 `/docs`(OpenAPI)에 있습니다. 🔒은 웹 로그인 쿠키 또는 `Authorization: Bearer <토큰>`이 필요합니다. 토큰은 `BOARD_API_TOKEN`이나 로그인 응답의 `token`입니다.

| 메서드 | 주소 | 설명 |
|---|---|---|
| GET | `/api/posts?q=&skill=&page=&per_page=` | 목록·검색·기술 필터 (설명은 200자 요약) |
| GET | `/api/posts/{id}` | 글 전체 + 댓글 + 영상 재생 방식(`demo`) |
| POST 🔒 | `/api/posts` | 등록 |
| PATCH 🔒 | `/api/posts/{id}` | 넘긴 항목만 수정 |
| DELETE 🔒 | `/api/posts/{id}` | 삭제 |
| POST | `/api/posts/{id}/view` | 조회수 올리기 |
| POST | `/api/posts/{id}/comments` | 댓글 |
| GET | `/api/skills` | 기술별 서비스 수 |
| POST | `/api/auth/login`, `/api/auth/logout` | 로그인·로그아웃 |
| GET | `/api/auth/me` | 지금 관리자인지 |
| GET | `/api/prompts` | 복사용 에이전트 프롬프트 |
| GET | `/llms.txt`, `/record-demo.md`, `/posts/{id}.md` | AI 에이전트용 글 |

입력 오류는 `422 {"detail": {"message", "errors": {항목: 메시지}}}`로 옵니다.

## 원격 MCP

설치 없이 주소로 연결합니다. 도구 이름과 인자는 플러그인과 같습니다.

```bash
claude mcp add --transport http showcase https://board-mcp-sand.vercel.app/mcp                                    # 조회·댓글
claude mcp add --transport http showcase https://board-mcp-sand.vercel.app/mcp --header "Authorization: Bearer <토큰>"   # 등록까지
```

## 배포 (Vercel + Neon)

저장소 루트에서 배포합니다. 웹과 API가 한 프로젝트로 함께 올라갑니다.

```bash
vercel link
vercel integration add neon          # DATABASE_URL 자동 설정
vercel env add BOARD_ADMIN_PASSWORD production --sensitive
vercel env add BOARD_API_TOKEN production --sensitive
vercel env add BOARD_SECRET_KEY production --sensitive
vercel deploy                        # 미리보기
vercel deploy --prod
```

## 2. Claude Code 플러그인 설치

MCP 서버와 스킬이 플러그인 하나로 묶여 있습니다. 필요: [uv](https://docs.astral.sh/uv/)

```
/plugin install service-showcase --marketplace jeonguju05-beep/board-mcp
```

예전 Claude Code라면 `/plugin marketplace add jeonguju05-beep/board-mcp` 후 `/plugin install service-showcase@service-showcase`.
설치할 때 게시판 주소(`board_url`, 기본값은 배포 사이트)와 API 토큰(`api_token`)을 묻습니다. 나중에 바꾸려면 `claude plugin configure service-showcase`.
로컬 게시판에 붙이려면 `board_url`을 `http://127.0.0.1:8000`으로 바꾸세요.

플러그인 개발 중에는 설치 없이 `claude --plugin-dir ./plugin`으로 불러올 수 있습니다.

### 도구

| 도구 | 설명 |
|---|---|
| `create_post(title, author, description, github_url, demo_url, deploy_url, skills)` | 서비스 등록 (전부 필수) |
| `list_posts(page?, per_page?, query?, skill?)` | 목록·검색·기술 필터 |
| `list_skills()` | 전체 Skill Set과 서비스 수 |
| `get_post(post_id)` | 전체 내용 + 댓글 |
| `update_post(post_id, ...)` | 넘긴 항목만 수정 |
| `delete_post(post_id)` | 삭제 |
| `add_comment(post_id, content, author?)` | 댓글 |

예: "이 프로젝트 쇼케이스에 등록해줘" → `register-service` 스킬이 GitHub·배포 주소·기술 스택을 저장소에서 찾고, 데모 영상이 없으면 직접 녹화하거나 사용자가 조작해 녹화하도록 안내한 뒤, 확인을 받고 올립니다.

플러그인이 없어도 됩니다. 홈의 **프롬프트 복사** 버튼으로 복사한 글을 코딩 에이전트에 붙여 넣으면 `/llms.txt`와 `/record-demo.md`(데모 영상 녹화 가이드)를 읽고 같은 절차로 진행합니다.

## CLI (`showcase`)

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

## LLM용 안내 (`llms.txt`)

[llmstxt.org](https://llmstxt.org) 형식으로 사이트를 설명합니다. LLM이나 에이전트가 이 사이트를 읽을 때 쓰라고 만든 문서입니다.

- [`/llms.txt`](https://board-mcp-sand.vercel.app/llms.txt): 사이트 소개, 등록 규칙, 현재 등록된 서비스 목록(최근 100개), API·도구·문서 링크
- `/posts/{id}.md`: 서비스 하나를 마크다운으로. 각 상세 페이지의 `<head>`에도 `rel="alternate"` 링크가 있습니다.

## REST API

`GET/POST /api/posts`, `GET/PATCH/DELETE /api/posts/{id}`, `POST /api/posts/{id}/comments`, `GET /api/skills` — 문서는 https://board-mcp-sand.vercel.app/docs

## 라이선스

[MIT](LICENSE)
