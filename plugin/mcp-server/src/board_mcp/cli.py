"""showcase: 서비스 쇼케이스 게시판 CLI.

MCP 서버(board-mcp)와 같은 BoardClient로 게시판 API를 부른다.
주소·토큰 우선순위: 옵션(--url/--token) > 환경변수(BOARD_URL/BOARD_API_TOKEN) > 설정 파일 > 기본값.
"""

import argparse
import getpass
import json
import os
import sys
import webbrowser
from pathlib import Path

from .client import BoardClient, BoardError
from .detect import detect

DEFAULT_URL = "https://board-mcp-sand.vercel.app"
LABELS = {
    "title": "서비스 이름", "author": "저자", "github_url": "GitHub 링크", "deploy_url": "배포 링크",
    "demo_url": "데모 영상", "skills": "Skill Set", "description": "설명",
}


# ---------------------------------------------------------------- 설정
def config_path() -> Path:
    if os.name == "nt" and os.environ.get("APPDATA"):
        base = Path(os.environ["APPDATA"])
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "showcase" / "config.json"


def load_config() -> dict:
    try:
        return json.loads(config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(cfg: dict) -> None:
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        p.chmod(0o600)
    except OSError:
        pass


def make_client(args) -> BoardClient:
    cfg = load_config()
    url = args.url or os.environ.get("BOARD_URL") or cfg.get("url") or DEFAULT_URL
    token = args.token or os.environ.get("BOARD_API_TOKEN") or cfg.get("token")
    return BoardClient(url, token)


# ---------------------------------------------------------------- 출력
def out_json(data) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def print_posts(data: dict) -> None:
    posts = data["posts"]
    if not posts:
        print("등록된 서비스가 없습니다.")
        return
    for p in posts:
        print(f"#{p['id']}  {p['title']}  · {p['author']} · {p['created_at'][:10]}")
        print(f"     {', '.join(p['skills']) or '-'}")
        print(f"     배포 {p['deploy_url']}")
    pages = -(-data["total"] // data["per_page"])
    print(f"\n전체 {data['total']}개 · {data['page']}/{max(pages, 1)} 페이지")


def print_post(p: dict, url: str) -> None:
    print(f"#{p['id']}  {p['title']}")
    print(f"저자 {p['author']} · {p['created_at']}" + (f" · 수정 {p['updated_at']}" if p["updated_at"] != p["created_at"] else "") + f" · 조회 {p['views']}")
    print(f"페이지     {url}/posts/{p['id']}")
    print(f"배포 링크  {p['deploy_url']}")
    print(f"GitHub     {p['github_url']}")
    print(f"데모 영상  {p['demo_url']}")
    print(f"Skill Set  {', '.join(p['skills'])}")
    print("\n" + p["description"].strip())
    if p.get("comments"):
        print(f"\n댓글 {len(p['comments'])}")
        for c in p["comments"]:
            print(f"  - {c['author']} ({c['created_at']}): {c['content']}")


def print_draft(d: dict) -> None:
    for k in ("title", "author", "deploy_url", "github_url", "demo_url", "skills"):
        v = d.get(k)
        if k == "skills":
            v = ", ".join(v) if v else None
        print(f"  {LABELS[k]:<8} {v if v else '(비어 있음)'}")
    desc = (d.get("description") or "").strip()
    print(f"  {LABELS['description']:<8} " + (desc.replace("\n", "\n           ") if desc else "(비어 있음)"))


# ---------------------------------------------------------------- 입력 도우미
def split_skills(values: list[str] | None) -> list[str] | None:
    if not values:
        return None
    out = []
    for v in values:
        out += [s.strip() for s in v.split(",") if s.strip()]
    return out


def read_description(args) -> str | None:
    if getattr(args, "description_file", None):
        if args.description_file == "-":
            return sys.stdin.read()
        return Path(args.description_file).read_text(encoding="utf-8")
    return getattr(args, "description", None)


def interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def ask(label: str, default: str | None = None) -> str | None:
    hint = f" [{default}]" if default else ""
    v = input(f"{label}{hint}: ").strip()
    return v or default


def confirm(question: str, yes: bool) -> bool:
    if yes:
        return True
    if not interactive():
        raise SystemExit("확인할 수 없는 환경입니다. 그대로 진행하려면 --yes를 붙이세요.")
    return input(f"{question} [y/N]: ").strip().lower() in ("y", "yes", "ㅛ")


# ---------------------------------------------------------------- 명령
def cmd_list(args, c: BoardClient):
    data = c.list_posts(args.page, args.per_page, args.query, args.skill)
    out_json(data) if args.json else print_posts(data)


def cmd_get(args, c: BoardClient):
    p = c.get_post(args.id)
    out_json(p) if args.json else print_post(p, c.url)


def cmd_skills(args, c: BoardClient):
    data = c.list_skills()
    if args.json:
        return out_json(data)
    if not data:
        return print("등록된 기술이 없습니다.")
    for s in data:
        print(f"{s['count']:>3}  {s['skill']}")


def _post_fields(args) -> dict:
    return {
        "title": args.title, "author": args.author, "description": read_description(args),
        "github_url": args.github, "demo_url": args.demo, "deploy_url": args.deploy,
        "skills": split_skills(args.skill),
    }


def cmd_create(args, c: BoardClient):
    fields = _post_fields(args)
    missing = [LABELS[k] for k, v in fields.items() if not v]
    if missing:
        raise SystemExit("필수 항목이 빠졌습니다: " + ", ".join(missing))
    res = c.create_post(**fields)
    out_json(res) if args.json else print(f"등록했습니다: #{res['id']} {res['url']}")


def cmd_update(args, c: BoardClient):
    res = c.update_post(args.id, **_post_fields(args))
    out_json(res) if args.json else print(f"수정했습니다: #{res['id']} {res['url']}")


def cmd_delete(args, c: BoardClient):
    p = c.get_post(args.id)
    if not confirm(f"#{p['id']} '{p['title']}'을(를) 삭제할까요? 댓글도 함께 지워집니다.", args.yes):
        return print("취소했습니다.")
    res = c.delete_post(args.id)
    out_json(res) if args.json else print(f"삭제했습니다: #{res['deleted']}")


def cmd_comment(args, c: BoardClient):
    res = c.add_comment(args.id, args.text, args.author)
    out_json(res) if args.json else print(f"댓글을 달았습니다: {res['url']}")


def cmd_open(args, c: BoardClient):
    url = f"{c.url}/posts/{args.id}" if args.id else c.url
    webbrowser.open(url)
    print(url)


def cmd_register(args, c: BoardClient):
    """저장소를 읽어 필수 항목을 채우고, 빠진 것은 묻고, 확인받은 뒤 등록."""
    root = Path(args.path)
    if not root.is_dir():
        raise SystemExit(f"폴더가 아닙니다: {root}")
    found = detect(root)
    d = {
        "title": args.title or found["title"],
        "author": args.author or found["author"],
        "description": read_description(args) or found["description"],
        "github_url": args.github or found["github_url"],
        "deploy_url": args.deploy or found["deploy_url"],
        "demo_url": args.demo,
        "skills": split_skills(args.skill) or found["skills"],
    }
    print(f"{root.resolve()} 에서 찾은 값:")
    print_draft(d)

    if interactive() and not args.yes:
        print("\n빈 항목을 채우고, 바꿀 값은 새로 입력하세요 (Enter는 그대로).")
        if not d["demo_url"]:
            print(f"데모 영상이 없으면 녹화 가이드를 참고하세요: {c.url}/record-demo.md")
        for k in ("title", "author", "deploy_url", "github_url", "demo_url"):
            d[k] = ask(LABELS[k], d[k])
        skills = ask(LABELS["skills"] + " (쉼표로 구분)", ", ".join(d["skills"]) if d["skills"] else None)
        d["skills"] = split_skills([skills]) if skills else []
        path = ask("설명 파일 경로 (Enter면 위 설명 사용)")
        if path:
            d["description"] = Path(path).read_text(encoding="utf-8")

    missing = [LABELS[k] for k, v in d.items() if not v]
    if args.dry_run:
        if missing:
            print("\n비어 있는 필수 항목: " + ", ".join(missing))
        print("\n--dry-run: 등록하지 않았습니다.")
        return out_json(d) if args.json else None
    if missing:
        raise SystemExit("\n아직 비어 있는 필수 항목: " + ", ".join(missing) + "\n옵션으로 넘기거나 터미널에서 직접 실행해 입력하세요. 값을 지어내지 않습니다.")
    print("\n등록할 내용:")
    print_draft(d)
    if not confirm(f"{c.url} 에 공개로 등록할까요?", args.yes):
        return print("취소했습니다.")
    res = c.create_post(**d)
    out_json(res) if args.json else print(f"등록했습니다: #{res['id']} {res['url']}")


def cmd_config(args, _c):
    cfg = load_config()
    if args.action == "show":
        print(f"설정 파일: {config_path()}")
        print(f"url    {cfg.get('url') or f'(없음, 기본값 {DEFAULT_URL})'}")
        print(f"token  {'설정됨' if cfg.get('token') else '(없음)'}")
        for env in ("BOARD_URL", "BOARD_API_TOKEN"):
            if os.environ.get(env):
                print(f"※ 환경변수 {env}가 설정되어 있어 파일 값보다 우선합니다.")
        return
    if args.action == "unset":
        cfg.pop(args.key, None)
        save_config(cfg)
        return print(f"{args.key} 값을 지웠습니다.")
    # set
    value = args.value
    if args.key == "token" and value is None:
        value = getpass.getpass("API 토큰: ") if interactive() else sys.stdin.readline().strip()
    if not value:
        raise SystemExit("값이 비어 있습니다.")
    cfg[args.key] = value.rstrip("/") if args.key == "url" else value
    save_config(cfg)
    print(f"{args.key} 값을 저장했습니다: {config_path()}")


# ---------------------------------------------------------------- 인자
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="showcase",
        description="서비스 쇼케이스 게시판 CLI: 웹 서비스 소개 글을 조회·등록·수정·삭제합니다.",
    )
    p.add_argument("--url", help=f"게시판 주소 (기본: 설정 파일 또는 {DEFAULT_URL})")
    p.add_argument("--token", help="API 토큰 (등록·수정·삭제·댓글에 필요). 환경변수 BOARD_API_TOKEN 권장")
    p.add_argument("--json", action="store_true", help="결과를 JSON으로 출력")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="<명령>")

    s = sub.add_parser("list", help="서비스 목록 (최신순)")
    s.add_argument("-q", "--query", help="이름·설명·기술·저자 검색")
    s.add_argument("-s", "--skill", help="이 기술을 쓴 서비스만")
    s.add_argument("-p", "--page", type=int, default=1)
    s.add_argument("-n", "--per-page", type=int, default=12)
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("get", help="서비스 하나의 전체 내용과 댓글")
    s.add_argument("id", type=int)
    s.set_defaults(fn=cmd_get)

    s = sub.add_parser("skills", help="전체 Skill Set과 서비스 수")
    s.set_defaults(fn=cmd_skills)

    def post_options(s, required: bool):
        s.add_argument("--title", required=required, help="서비스 이름")
        s.add_argument("--author", required=required, help="저자")
        s.add_argument("--github", required=required, help="GitHub 저장소 주소")
        s.add_argument("--demo", required=required, help="데모 영상 주소 (YouTube·Vimeo·mp4)")
        s.add_argument("--deploy", required=required, help="배포 링크")
        s.add_argument("-k", "--skill", action="append", required=required,
                       help="사용 기술. 여러 번 쓰거나 쉼표로 구분 (예: -k React -k 'FastAPI, PostgreSQL')")
        g = s.add_mutually_exclusive_group(required=required)
        g.add_argument("--description", help="설명 (마크다운)")
        g.add_argument("--description-file", metavar="PATH", help="설명 파일 경로, '-'면 표준입력")

    s = sub.add_parser("create", help="서비스 등록 (모든 항목 필수)")
    post_options(s, required=True)
    s.set_defaults(fn=cmd_create)

    s = sub.add_parser("update", help="서비스 수정 (넘긴 항목만)")
    s.add_argument("id", type=int)
    post_options(s, required=False)
    s.set_defaults(fn=cmd_update)

    s = sub.add_parser("delete", help="서비스 삭제")
    s.add_argument("id", type=int)
    s.add_argument("-y", "--yes", action="store_true", help="확인 없이 삭제")
    s.set_defaults(fn=cmd_delete)

    s = sub.add_parser("comment", help="댓글 달기")
    s.add_argument("id", type=int)
    s.add_argument("text")
    s.add_argument("--author", default="익명")
    s.set_defaults(fn=cmd_comment)

    s = sub.add_parser("register", help="저장소를 읽어 필수 항목을 채우고 확인 후 등록")
    s.add_argument("path", nargs="?", default=".", help="저장소 폴더 (기본: 현재 폴더)")
    post_options(s, required=False)
    s.add_argument("--dry-run", action="store_true", help="찾은 값만 보여주고 등록하지 않음")
    s.add_argument("-y", "--yes", action="store_true", help="묻지 않고 등록 (빈 필수 항목이 있으면 실패)")
    s.set_defaults(fn=cmd_register)

    s = sub.add_parser("open", help="게시판이나 글을 브라우저로 열기")
    s.add_argument("id", type=int, nargs="?")
    s.set_defaults(fn=cmd_open)

    s = sub.add_parser("config", help="게시판 주소와 토큰 저장")
    cs = s.add_subparsers(dest="action", required=True, metavar="<show|set|unset>")
    cs.add_parser("show", help="현재 설정 보기 (토큰 값은 숨김)")
    x = cs.add_parser("set", help="값 저장. token은 값을 생략하면 숨겨서 입력받음")
    x.add_argument("key", choices=["url", "token"])
    x.add_argument("value", nargs="?")
    x = cs.add_parser("unset", help="값 지우기")
    x.add_argument("key", choices=["url", "token"])
    s.set_defaults(fn=cmd_config)
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    try:
        args.fn(args, None if args.cmd == "config" else make_client(args))
    except BoardError as e:
        print(f"오류: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n취소했습니다.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
