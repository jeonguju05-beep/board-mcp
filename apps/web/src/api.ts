export type Demo = { kind: "iframe" | "video" | "link"; src: string };
export type Comment = { id: number; post_id: number; author: string; content: string; created_at: string };
export type Post = {
  id: number;
  title: string;
  author: string;
  description: string;
  github_url: string;
  demo_url: string;
  deploy_url: string;
  skills: string[];
  views: number;
  created_at: string;
  updated_at: string;
};
export type PostSummary = Post & { comment_count: number };
export type PostDetail = Post & { demo: Demo; comments: Comment[] };
export type PostList = { total: number; page: number; per_page: number; posts: PostSummary[] };
export type SkillCount = { skill: string; count: number };
export type Prompts = { register_service: string; record_demo: string };
export type FieldErrors = Record<string, string>;

export const PER_PAGE = 12;

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public errors: FieldErrors = {},
  ) {
    super(message);
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let r: Response;
  try {
    r = await fetch(path, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "서버에 연결할 수 없습니다. 잠시 뒤 다시 시도하세요.");
  }
  const data = await r.json().catch(() => null);
  if (!r.ok) {
    const d = data?.detail;
    throw new ApiError(r.status, typeof d === "string" ? d : (d?.message ?? `오류 ${r.status}`), d?.errors);
  }
  return data as T;
}

export const api = {
  posts: (page: number, q: string, skill: string) => {
    const p = new URLSearchParams({ page: String(page), per_page: String(PER_PAGE) });
    if (q) p.set("q", q);
    if (skill) p.set("skill", skill);
    return call<PostList>("GET", `/api/posts?${p}`);
  },
  post: (id: number) => call<PostDetail>("GET", `/api/posts/${id}`),
  view: (id: number) => call<{ views: number }>("POST", `/api/posts/${id}/view`),
  save: (id: number | null, values: Record<string, string>) =>
    id === null
      ? call<{ id: number }>("POST", "/api/posts", values)
      : call<{ id: number }>("PATCH", `/api/posts/${id}`, values),
  remove: (id: number) => call("DELETE", `/api/posts/${id}`),
  comment: (id: number, content: string, author: string) =>
    call("POST", `/api/posts/${id}/comments`, { content, author }),
  skills: () => call<SkillCount[]>("GET", "/api/skills"),
  prompts: () => call<Prompts>("GET", "/api/prompts"),
  me: () => call<{ admin: boolean }>("GET", "/api/auth/me"),
  login: (password: string) => call("POST", "/api/auth/login", { password }),
  logout: () => call("POST", "/api/auth/logout"),
};
