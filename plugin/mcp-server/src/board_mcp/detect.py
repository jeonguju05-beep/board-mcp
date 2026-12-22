"""저장소에서 서비스 소개 글의 필수 항목 후보를 찾는다 (register-service 스킬의 CLI판).

찾지 못한 값은 None으로 두고, 지어내지 않는다. 데모 영상은 찾지 않는다(사용자에게 묻는다).
"""

import json
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

# 의존성 이름 → 게시판에 쓸 기술 이름. 여기 없는 패키지는 Skill Set에 넣지 않는다.
SKILL_NAMES = {
    # JavaScript / TypeScript
    "react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt", "svelte": "Svelte",
    "@sveltejs/kit": "SvelteKit", "astro": "Astro", "solid-js": "SolidJS", "@angular/core": "Angular",
    "typescript": "TypeScript", "tailwindcss": "Tailwind CSS", "express": "Express", "hono": "Hono",
    "@nestjs/core": "NestJS", "fastify": "Fastify", "prisma": "Prisma", "@prisma/client": "Prisma",
    "drizzle-orm": "Drizzle", "@supabase/supabase-js": "Supabase", "firebase": "Firebase",
    "mongoose": "MongoDB", "mongodb": "MongoDB", "pg": "PostgreSQL", "mysql2": "MySQL",
    "redis": "Redis", "ioredis": "Redis", "socket.io": "Socket.IO", "three": "Three.js",
    "ai": "AI SDK", "@anthropic-ai/sdk": "Claude API", "openai": "OpenAI API",
    "@modelcontextprotocol/sdk": "MCP", "vite": "Vite", "electron": "Electron",
    "react-native": "React Native", "expo": "Expo",
    # Python
    "fastapi": "FastAPI", "flask": "Flask", "django": "Django", "starlette": "Starlette",
    "jinja2": "Jinja2", "sqlalchemy": "SQLAlchemy", "psycopg": "PostgreSQL", "psycopg2": "PostgreSQL",
    "psycopg2-binary": "PostgreSQL", "asyncpg": "PostgreSQL", "pymongo": "MongoDB",
    "pydantic": "Pydantic", "streamlit": "Streamlit", "gradio": "Gradio", "anthropic": "Claude API",
    "langchain": "LangChain", "torch": "PyTorch", "tensorflow": "TensorFlow", "pandas": "pandas",
    "mcp": "MCP", "httpx": None, "uvicorn": None,
}


def _run(args: list[str], cwd: Path) -> str | None:
    if not shutil.which(args[0]):
        return None
    try:
        out = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None


def github_url(remote: str | None) -> str | None:
    """git 원격 주소를 https://github.com/owner/repo 형태로."""
    if not remote:
        return None
    m = re.match(r"^(?:git@github\.com:|https?://(?:[^@/]+@)?(?:www\.)?github\.com/)([^/]+)/([^/]+?)(?:\.git)?/?$", remote)
    return f"https://github.com/{m[1]}/{m[2]}" if m else None


def _deps(root: Path) -> tuple[list[str], set[str]]:
    """(의존성 이름 목록, 쓰인 언어) — 저장소 루트와 한 단계 아래 폴더까지."""
    names, langs = [], set()
    skip = (".", "node_modules", "dist", "build", "venv", "__pycache__")
    sub = lambda base: [d for d in sorted(base.iterdir()) if d.is_dir() and not d.name.startswith(skip)]
    level1 = sub(root)
    dirs = [root] + level1 + [d for x in level1 for d in sub(x)]
    for d in dirs:
        pkg = d / "package.json"
        if pkg.is_file():
            try:
                data = json.loads(pkg.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                data = {}
            langs.add("JavaScript")
            for key in ("dependencies", "devDependencies"):
                names += list((data.get(key) or {}).keys())
        py = d / "pyproject.toml"
        if py.is_file():
            try:
                data = tomllib.loads(py.read_text(encoding="utf-8"))
            except (tomllib.TOMLDecodeError, OSError):
                data = {}
            langs.add("Python")
            for spec in data.get("project", {}).get("dependencies", []):
                names.append(re.split(r"[\s\[<>=!~;]", spec, 1)[0])
        req = d / "requirements.txt"
        if req.is_file():
            langs.add("Python")
            for line in req.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "-")):
                    names.append(re.split(r"[\s\[<>=!~;]", line, 1)[0])
        if (d / "go.mod").is_file():
            langs.add("Go")
        if (d / "Cargo.toml").is_file():
            langs.add("Rust")
    return names, langs


def skills(root: Path) -> list[str]:
    names, langs = _deps(root)
    out: list[str] = []
    found = [SKILL_NAMES.get(n.lower()) for n in names]
    if "TypeScript" in found:
        langs.discard("JavaScript")
    for s in sorted(langs) + [f for f in found if f]:
        if s not in out:
            out.append(s)
    if (root / "vercel.json").is_file() or (root / "vercel.ts").is_file() or any(root.glob("*/.vercel")) or (root / ".vercel").is_dir():
        out.append("Vercel")
    if (root / "Dockerfile").is_file():
        out.append("Docker")
    return out[:20]


def readme_summary(root: Path) -> str | None:
    """README에서 제목 다음 첫 문단."""
    for name in ("README.md", "readme.md", "README.MD", "README"):
        f = root / name
        if f.is_file():
            text = f.read_text(encoding="utf-8", errors="ignore")
            for para in re.split(r"\n\s*\n", text):
                p = para.strip()
                if p and not p.startswith(("#", "!", "[!", "<", "|", "```", "-", "*")):
                    return " ".join(p.split())
    return None


def detect(root: Path) -> dict:
    """찾은 값만 채운 dict. 키: title, author, description, github_url, deploy_url, skills."""
    root = root.resolve()
    remote = _run(["git", "remote", "get-url", "origin"], root)
    gh = _run(["gh", "repo", "view", "--json", "name,description,homepageUrl"], root)
    gh = json.loads(gh) if gh else {}
    summary = gh.get("description") or readme_summary(root)
    return {
        "title": gh.get("name") or root.name,
        "author": _run(["git", "config", "user.name"], root),
        "description": summary,
        "github_url": github_url(remote),
        "deploy_url": gh.get("homepageUrl") or None,
        "skills": skills(root),
    }
