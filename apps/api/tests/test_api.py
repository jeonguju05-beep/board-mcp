import importlib
import json
import sys

import pytest
from fastapi.testclient import TestClient

GOOD = dict(
    title="테스트", author="나", description="열 글자가 넘는 **설명**입니다", github_url="https://github.com/a/b",
    demo_url="https://youtu.be/abcdefghijk", deploy_url="https://example.org", skills="React, react, FastAPI",
)
TOKEN = {"Authorization": "Bearer tok"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    for k in ("DATABASE_URL", "POSTGRES_URL", "VERCEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("BOARD_DB", str(tmp_path / "t.db"))
    monkeypatch.setenv("BOARD_ADMIN_PASSWORD", "pw")
    monkeypatch.setenv("BOARD_API_TOKEN", "tok")
    for name in [n for n in sys.modules if n.split(".")[0] == "board"]:
        del sys.modules[name]
    with TestClient(importlib.import_module("board.app").app, base_url="http://127.0.0.1:8000") as c:
        yield c


def test_post_lifecycle(client):
    assert client.post("/api/posts", json=GOOD).status_code == 401
    r = client.post("/api/posts", json=GOOD, headers=TOKEN)
    assert r.status_code == 201 and r.json()["url"].endswith("/posts/1")
    p = client.get("/api/posts/1").json()
    assert p["skills"] == ["React", "FastAPI"] and p["demo"]["kind"] == "iframe" and p["views"] == 0
    assert client.post("/api/posts/1/view").json() == {"views": 1}
    lst = client.get("/api/posts", params={"skill": "fastapi"}).json()
    assert lst["total"] == 1 and lst["posts"][0]["description"] == "열 글자가 넘는 설명 입니다"
    assert client.patch("/api/posts/1", json={"title": "새 이름"}, headers=TOKEN).status_code == 200
    assert client.get("/api/posts/1").json()["title"] == "새 이름"
    assert client.delete("/api/posts/1").status_code == 401
    assert client.delete("/api/posts/1", headers=TOKEN).json() == {"deleted": 1}
    assert client.get("/api/posts/1").status_code == 404


def test_validation_messages(client):
    r = client.post("/api/posts", json={**GOOD, "github_url": "https://gitlab.com/a", "author": " "}, headers=TOKEN)
    errors = r.json()["detail"]["errors"]
    assert r.status_code == 422 and set(errors) == {"github_url", "author"}
    assert errors["author"] == "저자: 필수 항목입니다"
    assert client.patch("/api/posts/1", json={}, headers=TOKEN).status_code == 422


def test_public_comment(client):
    client.post("/api/posts", json=GOOD, headers=TOKEN)
    assert client.post("/api/posts/1/comments", json={"content": " 좋아요 "}).status_code == 201
    assert client.post("/api/posts/1/comments", json={"content": "  "}).status_code == 422
    assert client.post("/api/posts/9/comments", json={"content": "x"}).status_code == 404
    c = client.get("/api/posts/1").json()["comments"]
    assert [(x["author"], x["content"]) for x in c] == [("익명", "좋아요")]


def test_login_cookie_and_bearer(client):
    assert client.get("/api/auth/me").json() == {"admin": False}
    assert client.post("/api/auth/login", json={"password": "no"}).status_code == 401
    token = client.post("/api/auth/login", json={"password": "pw"}).json()["token"]
    assert client.get("/api/auth/me").json() == {"admin": True}  # 쿠키
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").json() == {"admin": False}
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json() == {"admin": True}  # 앱
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}x"}).json() == {"admin": False}


def test_agent_texts(client):
    client.post("/api/posts", json=GOOD, headers=TOKEN)
    base = "http://127.0.0.1:8000"
    llms = client.get("/llms.txt").text
    assert f"{base}/posts/1.md" in llms and f"{base}/mcp" in llms and "/record-demo.md" in llms
    assert "{base}" not in client.get("/record-demo.md").text
    assert client.get("/posts/1.md").text.startswith("# 테스트")
    assert "llms.txt" in client.get("/api/prompts").json()["register_service"]


def rpc(client, method, params, headers=None):
    r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                    headers={"Accept": "application/json, text/event-stream", **(headers or {})})
    assert r.status_code == 200, r.text
    return r.json()["result"]


def test_mcp(client):
    init = rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
    assert init["serverInfo"]["name"] == "service-showcase"
    assert len(rpc(client, "tools/list", {})["tools"]) == 7
    call = lambda name, args, h=None: rpc(client, "tools/call", {"name": name, "arguments": args}, h)
    args = {**GOOD, "skills": ["React"]}
    denied = call("create_post", args)
    assert denied["isError"] and "권한" in denied["content"][0]["text"]
    assert json.loads(call("create_post", args, TOKEN)["content"][0]["text"])["id"] == 1
    assert call("update_post", {"post_id": 1, "github_url": "x"}, TOKEN)["isError"]
    assert not call("add_comment", {"post_id": 1, "content": "hi"})["isError"]
    assert call("delete_post", {"post_id": 1})["isError"]
    assert json.loads(call("get_post", {"post_id": 1})["content"][0]["text"])["comments"][0]["author"] == "AI 에이전트"
