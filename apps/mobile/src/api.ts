import * as SecureStore from 'expo-secure-store';

// 타입은 웹과 같은 정의를 쓴다 (type-only import라 앱에는 웹 코드가 들어가지 않는다)
import type { FieldErrors, PostDetail, PostList, SkillCount } from '../../web/src/api';

export type { Comment, Demo, FieldErrors, PostDetail, PostSummary } from '../../web/src/api';

export const API_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'https://board-mcp-sand.vercel.app').replace(/\/$/, '');
const PER_PAGE = 12;
const TOKEN_KEY = 'board_session';

let token: string | null = null;

export class ApiError extends Error {
  status: number;
  errors: FieldErrors;
  constructor(status: number, message: string, errors: FieldErrors = {}) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  let r: Response;
  try {
    // 앱은 쿠키 대신 토큰만 쓴다
    r = await fetch(API_URL + path, { method, headers, credentials: 'omit', body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, '서버에 연결할 수 없습니다. 네트워크를 확인하세요.');
  }
  const data = await r.json().catch(() => null);
  if (!r.ok) {
    const d = data?.detail;
    throw new ApiError(r.status, typeof d === 'string' ? d : (d?.message ?? `오류 ${r.status}`), d?.errors);
  }
  return data as T;
}

export const api = {
  posts: (page: number, q: string, skill: string) =>
    call<PostList>('GET', `/api/posts?page=${page}&per_page=${PER_PAGE}&q=${encodeURIComponent(q)}&skill=${encodeURIComponent(skill)}`),
  post: (id: number) => call<PostDetail>('GET', `/api/posts/${id}`),
  view: (id: number) => call('POST', `/api/posts/${id}/view`),
  save: (id: number | null, values: Record<string, string>) =>
    call<{ id: number }>(id === null ? 'POST' : 'PATCH', id === null ? '/api/posts' : `/api/posts/${id}`, values),
  remove: (id: number) => call('DELETE', `/api/posts/${id}`),
  comment: (id: number, content: string, author: string) => call('POST', `/api/posts/${id}/comments`, { content, author }),
  skills: () => call<SkillCount[]>('GET', '/api/skills'),
};

/** 저장된 로그인 토큰을 불러와 아직 유효한지 서버에 묻는다. */
export async function restoreSession(): Promise<boolean> {
  token ??= await SecureStore.getItemAsync(TOKEN_KEY);
  return (await call<{ admin: boolean }>('GET', '/api/auth/me')).admin;
}

export async function login(password: string) {
  const s = await call<{ token: string }>('POST', '/api/auth/login', { password });
  token = s.token;
  await SecureStore.setItemAsync(TOKEN_KEY, s.token);
}

export async function logout() {
  token = null;
  await SecureStore.deleteItemAsync(TOKEN_KEY);
}
