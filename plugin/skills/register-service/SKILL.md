---
name: register-service
description: 웹 서비스를 서비스 쇼케이스 게시판에 소개 글로 등록하거나 고친다. "게시판에 올려줘", "서비스 소개 글 써줘", "쇼케이스에 등록", "이 프로젝트 소개해줘" 같은 요청, 또는 board MCP의 create_post/update_post를 쓰기 전에 사용. 필수 항목(서비스 이름, 저자, 설명, GitHub 링크, 데모 영상, 배포 링크, Skill Set)을 저장소에서 찾아 채우고, 데모 영상이 없으면 직접 녹화하거나 사용자가 조작해 녹화하도록 안내하고, 그 밖에 못 찾은 것은 사용자에게 묻는다.
---

# 서비스 쇼케이스에 등록하기

게시판 글 하나 = 웹 서비스 하나. 아래 7개 항목이 **모두 필수**이고, 하나라도 빠지면 API가 거부한다.
등록은 `board` MCP 서버의 `create_post` 도구로 한다.

| 항목 | 인자 | 규칙 |
|---|---|---|
| 서비스 이름 | `title` | 100자 이하 |
| 저자 | `author` | 만든 사람·팀, 30자 이하 |
| 설명 | `description` | 마크다운, 10자 이상 |
| GitHub 링크 | `github_url` | `https://github.com/...` |
| 데모 영상 | `demo_url` | http(s). YouTube·Vimeo·mp4면 페이지에서 바로 재생 |
| 배포 링크 | `deploy_url` | http(s), 실제 접속 가능한 주소 |
| Skill Set | `skills` | 기술 이름 리스트, 1~20개 |

## 절차

### 1. 대상 서비스 정하기
사용자가 가리킨 저장소(기본은 현재 작업 폴더)를 대상으로 한다. 먼저 `list_posts(query=<서비스 이름>)`로 이미 등록됐는지 확인하고, 있으면 새로 만들지 말고 `update_post`로 고칠지 묻는다.

### 2. 저장소에서 찾을 수 있는 것 모으기
- **GitHub 링크**: `gh repo view --json url,description,homepageUrl` 또는 `git remote get-url origin` (`.git` 접미사와 `git@github.com:` 형식은 `https://github.com/owner/repo`로 바꾼다).
- **배포 링크**: `gh repo view`의 `homepageUrl`, README의 배포 주소, `package.json`의 `homepage`, Vercel 프로젝트라면 `vercel ls --prod` / `vercel inspect`의 별칭(alias) 주소. `*-<hash>-<team>.vercel.app` 같은 배포별 주소 말고 고정 별칭 주소를 쓴다.
- **Skill Set**: `package.json` 의존성, `pyproject.toml`/`requirements.txt`, `go.mod`, `Dockerfile`, DB·호스팅 설정에서 **실제로 쓰는 주요 기술**만 고른다(개발용 린터·타입 정의 같은 사소한 패키지는 뺀다). 표기는 공식 이름으로: `next` → `Next.js`, `react` → `React`, `fastapi` → `FastAPI`, `psycopg` → `PostgreSQL`. 먼저 `list_skills()`를 불러서 게시판에 이미 있는 표기가 있으면 그대로 맞춘다.
- **설명**: README와 코드를 읽고 아래 틀로 쓴다. 저장소에 없는 기능을 지어내지 않는다.

```markdown
한두 문장 요약: 누구를 위한, 무엇을 하는 서비스인지.

## 주요 기능
- ...

## 사용 방법
1. ...

## 기술적으로 눈여겨볼 점
- (선택) 구조, 배포 방식, 특이한 구현
```

### 3. 못 찾은 것은 묻기
- **데모 영상**은 묻고 끝내지 말고 만든다. 아래 "데모 영상 만들기"를 따른다.
- **저자**는 `git config user.name`이나 GitHub 소유자를 후보로 제시하고 확인받는다. 실명을 추측해 넣지 않는다.
- 배포 링크를 못 찾으면 묻는다.
- 어떤 항목도 **가짜 값이나 자리표시자(예: `https://example.com`, `TBD`)로 채우지 않는다.** 모르면 묻는다.

#### 데모 영상 만들기
README에 영상 링크가 없다고 "영상이 없어서 등록할 수 없다"로 멈추지 않는다.
1. `curl -s https://board-mcp-sand.vercel.app/record-demo.md`로 녹화 가이드를 읽는다(게시판 주소를 바꿔 쓰면 그 주소로).
2. 로그인 없이 볼 수 있는 서비스는 **바로 직접 녹화**한다. 로그인·카메라처럼 사용자가 해야 하는 화면이 있으면 녹화 창을 띄워 **사용자가 조작하도록 안내**한다.
3. 녹화한 파일을 사용자에게 보여주고 공개해도 되는지 확인받은 뒤, 가이드대로 공개 주소를 만들어 `demo_url`로 쓴다.

사용자가 이미 영상이 있다고 하면 그 주소를 쓴다.

### 4. 확인받고 등록
게시판은 공개 사이트이므로, 등록 전에 7개 항목을 표로 보여주고 사용자 확인을 받는다. 가능하면 `curl -sI`로 배포 링크와 GitHub 링크가 열리는지(200/30x) 확인하고, 안 열리면 알려준다.
확인을 받으면 `create_post`를 호출하고, 돌아온 `url`을 사용자에게 알려준다.

### 5. 오류가 나면
- `422`: 메시지에 어떤 항목이 왜 틀렸는지 나온다. 고쳐서 다시 시도한다.
- `401`/`503`: MCP 서버의 `BOARD_API_TOKEN`이 없거나 틀렸다. 사용자에게 토큰 설정을 확인하라고 알린다.
- 연결 실패: `BOARD_URL`의 서버가 꺼져 있다. 로컬이면 `cd apps/api && uv run board`로 켠다.
