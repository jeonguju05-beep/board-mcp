"""저장소: DATABASE_URL이 있으면 Postgres(Neon), 없으면 로컬 SQLite."""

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


def list_posts(page: int = 1, per_page: int = 10, q: str | None = None):
    where, args = "", []
    if q:
        where = "WHERE LOWER(title) LIKE LOWER(?) OR LOWER(content) LIKE LOWER(?)"
        args = [f"%{q}%", f"%{q}%"]
    with connect() as conn:
        total = conn.one(f"SELECT COUNT(*) AS n FROM posts {where}", args)["n"]
        posts = conn.all(
            f"""SELECT p.id, p.title, p.author, p.views, p.created_at, p.updated_at,
                       (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
                FROM posts p {where} ORDER BY p.id DESC LIMIT ? OFFSET ?""",
            [*args, per_page, (page - 1) * per_page],
        )
    return posts, total


def get_post(post_id: int, increment_views: bool = False):
    with connect() as conn:
        if increment_views:
            conn.execute("UPDATE posts SET views = views + 1 WHERE id = ?", (post_id,))
        post = conn.one("SELECT * FROM posts WHERE id = ?", (post_id,))
        if post is not None:
            post["comments"] = conn.all(
                "SELECT * FROM comments WHERE post_id = ? ORDER BY id", (post_id,)
            )
    return post


def create_post(title: str, content: str, author: str) -> int:
    now = _now()
    with connect() as conn:
        return conn.one(
            "INSERT INTO posts (title, content, author, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?) RETURNING id",
            (title, content, author or "익명", now, now),
        )["id"]


def update_post(post_id: int, title: str | None, content: str | None) -> bool:
    with connect() as conn:
        cur = conn.execute(
            "UPDATE posts SET title = COALESCE(?, title), content = COALESCE(?, content), "
            "updated_at = ? WHERE id = ?",
            (title, content, _now(), post_id),
        )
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
