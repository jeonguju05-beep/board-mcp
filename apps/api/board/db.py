"""저장소: DATABASE_URL이 있으면 Postgres(Neon), 없으면 로컬 SQLite.

posts 한 행 = 웹 서비스 소개 글 하나.
본문(설명)은 content 컬럼에 저장하고, 밖으로는 description이라는 이름으로 내보낸다.
skills는 쉼표로 이어 붙인 문자열로 저장하고, 밖으로는 리스트로 내보낸다.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATABASE_URL = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
IS_PG = bool(DATABASE_URL)
SQLITE_PATH = Path(os.environ.get("BOARD_DB", Path.cwd() / "board.db"))
KST = timezone(timedelta(hours=9))

_PK = "SERIAL PRIMARY KEY" if IS_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
SCHEMA = [
    f"""CREATE TABLE IF NOT EXISTS posts (
        id         {_PK},
        title      TEXT    NOT NULL,
        content    TEXT    NOT NULL,
        author     TEXT    NOT NULL,
        views      INTEGER NOT NULL DEFAULT 0,
        created_at TEXT    NOT NULL,
        updated_at TEXT    NOT NULL
    )""",
    f"""CREATE TABLE IF NOT EXISTS comments (
        id         {_PK},
        post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
        author     TEXT    NOT NULL,
        content    TEXT    NOT NULL,
        created_at TEXT    NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS comments_post_id ON comments(post_id)",
]
# 서비스 소개용으로 나중에 추가된 컬럼 (기존 DB에도 붙도록 init_db에서 추가)
NEW_COLUMNS = ["github_url", "demo_url", "deploy_url", "skills"]
FIELDS = ["title", "description", "author", "github_url", "demo_url", "deploy_url", "skills"]


def _now() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")


class _Conn:
    """SQLite/Postgres 공통 래퍼. SQL은 '?' 자리표시자로 작성."""

    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql: str, args=()):
        if IS_PG:
            sql = sql.replace("?", "%s")
        return self.raw.execute(sql, tuple(args))

    def one(self, sql, args=()):
        row = self.execute(sql, args).fetchone()
        return dict(row) if row is not None else None

    def all(self, sql, args=()):
        return [dict(r) for r in self.execute(sql, args).fetchall()]


@contextmanager
def connect():
    if IS_PG:
        import psycopg
        from psycopg.rows import dict_row

        raw = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    else:
        raw = sqlite3.connect(SQLITE_PATH)
        raw.row_factory = sqlite3.Row
        raw.execute("PRAGMA foreign_keys = ON")
    try:
        yield _Conn(raw)
        raw.commit()
    finally:
        raw.close()


def init_db() -> None:
    with connect() as conn:
        for stmt in SCHEMA:
            conn.execute(stmt)
        if IS_PG:
            for col in NEW_COLUMNS:
                conn.execute(f"ALTER TABLE posts ADD COLUMN IF NOT EXISTS {col} TEXT NOT NULL DEFAULT ''")
        else:
            have = {r["name"] for r in conn.all("PRAGMA table_info(posts)")}
            for col in NEW_COLUMNS:
                if col not in have:
                    conn.execute(f"ALTER TABLE posts ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")


# ---------------------------------------------------------------- 변환
def _split_skills(s: str) -> list[str]:
    return [x for x in (s or "").split(",") if x]


def _out(row: dict) -> dict:
    row["skills"] = _split_skills(row.get("skills", ""))
    if "content" in row:
        row["description"] = row.pop("content")
    return row


def _to_columns(data: dict) -> dict:
    cols = {}
    for k, v in data.items():
        if v is None or k not in FIELDS:
            continue
        cols["content" if k == "description" else k] = ",".join(v) if k == "skills" else v
    return cols


# ---------------------------------------------------------------- 조회
def list_posts(page: int = 1, per_page: int = 12, q: str | None = None, skill: str | None = None):
    conds, args = [], []
    if q:
        conds.append(
            "(LOWER(title) LIKE LOWER(?) OR LOWER(content) LIKE LOWER(?) "
            "OR LOWER(skills) LIKE LOWER(?) OR LOWER(author) LIKE LOWER(?))"
        )
        args += [f"%{q}%"] * 4
    if skill:
        conds.append("LOWER(',' || skills || ',') LIKE LOWER(?)")
        args.append(f"%,{skill},%")
    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    with connect() as conn:
        total = conn.one(f"SELECT COUNT(*) AS n FROM posts {where}", args)["n"]
        posts = conn.all(
            f"""SELECT p.id, p.title, p.content, p.author, p.github_url, p.demo_url, p.deploy_url,
                       p.skills, p.views, p.created_at, p.updated_at,
                       (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
                FROM posts p {where} ORDER BY p.id DESC LIMIT ? OFFSET ?""",
            [*args, per_page, (page - 1) * per_page],
        )
    return [_out(p) for p in posts], total


def get_post(post_id: int):
    with connect() as conn:
        post = conn.one("SELECT * FROM posts WHERE id = ?", (post_id,))
        if post is None:
            return None
        post["comments"] = conn.all("SELECT * FROM comments WHERE post_id = ? ORDER BY id", (post_id,))
    return _out(post)


def add_view(post_id: int) -> int | None:
    with connect() as conn:
        row = conn.one("UPDATE posts SET views = views + 1 WHERE id = ? RETURNING views", (post_id,))
    return row["views"] if row else None


def skill_counts() -> list[tuple[str, int]]:
    """모든 기술과 그 기술을 쓴 서비스 수. 대소문자가 달라도 같은 기술로 센다."""
    with connect() as conn:
        rows = conn.all("SELECT skills FROM posts")
    counts: dict[str, list] = {}
    for r in rows:
        for s in _split_skills(r["skills"]):
            entry = counts.setdefault(s.lower(), [s, 0])
            entry[1] += 1
    return sorted(((name, n) for name, n in counts.values()), key=lambda x: (-x[1], x[0].lower()))


# ---------------------------------------------------------------- 쓰기
def create_post(data: dict) -> int:
    cols = _to_columns(data)
    now = _now()
    cols["created_at"] = cols["updated_at"] = now
    names = ", ".join(cols)
    marks = ", ".join("?" for _ in cols)
    with connect() as conn:
        return conn.one(f"INSERT INTO posts ({names}) VALUES ({marks}) RETURNING id", list(cols.values()))["id"]


def update_post(post_id: int, data: dict) -> bool:
    cols = _to_columns(data)
    cols["updated_at"] = _now()
    sets = ", ".join(f"{k} = ?" for k in cols)
    with connect() as conn:
        cur = conn.execute(f"UPDATE posts SET {sets} WHERE id = ?", [*cols.values(), post_id])
        return cur.rowcount > 0


def delete_post(post_id: int) -> bool:
    with connect() as conn:
        return conn.execute("DELETE FROM posts WHERE id = ?", (post_id,)).rowcount > 0


def add_comment(post_id: int, content: str, author: str) -> int | None:
    with connect() as conn:
        if conn.one("SELECT id FROM posts WHERE id = ?", (post_id,)) is None:
            return None
        return conn.one(
            "INSERT INTO comments (post_id, author, content, created_at) "
            "VALUES (?, ?, ?, ?) RETURNING id",
            (post_id, author or "익명", content, _now()),
        )["id"]
