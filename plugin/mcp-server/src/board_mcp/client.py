"""서비스 쇼케이스 게시판 API 클라이언트. MCP 서버와 CLI가 함께 쓴다."""

import httpx

FIELDS = ("title", "author", "description", "github_url", "demo_url", "deploy_url", "skills")


class BoardError(Exception):
    """게시판 API 호출 실패. 메시지는 사람이 읽을 한국어."""


class BoardClient:
    def __init__(self, url: str, token: str | None = None, timeout: float = 15):
        self.url = url.rstrip("/")
        self.token = token or None
        self.timeout = timeout

    def _call(self, method: str, path: str, **kwargs):
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            with httpx.Client(base_url=self.url, headers=headers, timeout=self.timeout) as c:
                r = c.request(method, path, **kwargs)
        except httpx.HTTPError as e:
            raise BoardError(f"게시판 서버({self.url})에 연결할 수 없습니다: {e}") from e
        if r.status_code >= 400:
            try:
                detail = r.json().get("detail")
            except ValueError:
                detail = r.text
            if isinstance(detail, dict) and "errors" in detail:
                detail = "; ".join(f"{k}: {v}" for k, v in detail["errors"].items())
            raise BoardError(f"게시판 API 오류 {r.status_code}: {detail}")
        return r.json()

    # 조회
    def list_posts(self, page: int = 1, per_page: int = 12, query: str | None = None, skill: str | None = None):
        params = {"page": page, "per_page": per_page}
        if query:
            params["q"] = query
        if skill:
            params["skill"] = skill
        return self._call("GET", "/api/posts", params=params)

    def get_post(self, post_id: int):
        return self._call("GET", f"/api/posts/{post_id}")

    def list_skills(self):
        return self._call("GET", "/api/skills")

    # 쓰기 (토큰 필요)
    def create_post(self, **fields):
        return self._call("POST", "/api/posts", json={k: fields[k] for k in FIELDS})

    def update_post(self, post_id: int, **fields):
        body = {k: v for k, v in fields.items() if k in FIELDS and v is not None}
        if not body:
            raise BoardError("바꿀 항목을 하나 이상 넘기세요")
        return self._call("PATCH", f"/api/posts/{post_id}", json=body)

    def delete_post(self, post_id: int):
        return self._call("DELETE", f"/api/posts/{post_id}")

    def add_comment(self, post_id: int, content: str, author: str = "Claude"):
        return self._call("POST", f"/api/posts/{post_id}/comments", json={"content": content, "author": author})
