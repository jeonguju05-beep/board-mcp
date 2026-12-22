import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("BOARD_DB", Path.cwd() / "board.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    content    TEXT    NOT NULL,
    author     TEXT    NOT NULL DEFAULT '익명',
    views      INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id    INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    author     TEXT    NOT NULL DEFAULT '익명',
    content    TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def list_posts(page: int = 1, per_page: int = 10, q: str | None = None):
    where, args = "", []
    if q:
        where = "WHERE title LIKE ? OR content LIKE ?"
        args = [f"%{q}%", f"%{q}%"]
    with connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM posts {where}", args).fetchone()[0]
        rows = conn.execute(
            f"""SELECT p.id, p.title, p.author, p.views, p.created_at, p.updated_at,
                       (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
                FROM posts p {where} ORDER BY p.id DESC LIMIT ? OFFSET ?""",
            [*args, per_page, (page - 1) * per_page],
        ).fetchall()
    return [dict(r) for r in rows], total


def get_post(post_id: int, increment_views: bool = False):
    with connect() as conn:
        if increment_views:
            conn.execute("UPDATE posts SET views = views + 1 WHERE id = ?", (post_id,))
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if row is None:
            return None
        post = dict(row)
        post["comments"] = [
            dict(c)
            for c in conn.execute(
                "SELECT * FROM comments WHERE post_id = ? ORDER BY id", (post_id,)
            )
        ]
    return post


def create_post(title: str, content: str, author: str) -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO posts (title, content, author) VALUES (?, ?, ?)",
            (title, content, author or "익명"),
        )
        return cur.lastrowid


def update_post(post_id: int, title: str | None, content: str | None) -> bool:
    with connect() as conn:
        cur = conn.execute(
            """UPDATE posts SET title = COALESCE(?, title), content = COALESCE(?, content),
                   updated_at = datetime('now', 'localtime') WHERE id = ?""",
            (title, content, post_id),
        )
        return cur.rowcount > 0


def delete_post(post_id: int) -> bool:
    with connect() as conn:
        return conn.execute("DELETE FROM posts WHERE id = ?", (post_id,)).rowcount > 0


def add_comment(post_id: int, content: str, author: str) -> int | None:
    with connect() as conn:
        if conn.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone() is None:
            return None
        cur = conn.execute(
            "INSERT INTO comments (post_id, author, content) VALUES (?, ?, ?)",
            (post_id, author or "익명", content),
        )
        return cur.lastrowid
