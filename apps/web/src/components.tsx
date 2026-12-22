import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { Link, Outlet } from "react-router";
import remarkBreaks from "remark-breaks";
import remarkGfm from "remark-gfm";
import { api } from "./api";

export const SITE_NAME = "서비스 쇼케이스";

export function useTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} - ${SITE_NAME}` : SITE_NAME;
  }, [title]);
}

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: api.me });

export function Layout() {
  const admin = useMe().data?.admin ?? false;
  const qc = useQueryClient();
  const logout = useMutation({ mutationFn: api.logout, onSuccess: () => qc.invalidateQueries({ queryKey: ["me"] }) });
  return (
    <>
      <header className="top">
        <div className="wrap">
          <Link className="logo" to="/">{SITE_NAME}</Link>
          <nav className="nav">
            <Link className="navlink" to="/">서비스</Link>
            <Link className="navlink" to="/skills">Skill Set</Link>
            {admin ? (
              <>
                <Link className="btn primary" to="/posts/new">서비스 등록</Link>
                <button className="btn" onClick={() => logout.mutate()}>로그아웃</button>
              </>
            ) : (
              <Link className="btn" to="/login">관리자</Link>
            )}
          </nav>
        </div>
      </header>
      <main className="wrap"><Outlet /></main>
    </>
  );
}

export const skillLink = (s: string) => `/?skill=${encodeURIComponent(s)}`;

export function Tags({ skills, active = "" }: { skills: string[]; active?: string }) {
  return (
    <ul className="tags">
      {skills.map((s) => (
        <li key={s}>
          <Link className={s.toLowerCase() === active.toLowerCase() ? "tag on" : "tag"} to={skillLink(s)}>{s}</Link>
        </li>
      ))}
    </ul>
  );
}

/** 사용자 입력 마크다운. raw HTML은 렌더링하지 않는다 (react-markdown 기본값, XSS 방지). */
export function Md({ children }: { children: string }) {
  return (
    <div className="md">
      <Markdown remarkPlugins={[remarkGfm, remarkBreaks]}>{children}</Markdown>
    </div>
  );
}

export function PromptBox({ title, hint, text, button = "프롬프트 복사" }: { title: string; hint: string; text?: string; button?: string }) {
  const pre = useRef<HTMLPreElement>(null);
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<"idle" | "done" | "manual">("idle");
  useEffect(() => {
    if (state === "idle") return;
    // 클립보드를 못 쓰면 글자를 선택해 두고 직접 복사하게 한다
    if (state === "manual" && pre.current) getSelection()?.selectAllChildren(pre.current);
    const t = setTimeout(() => setState("idle"), 2500);
    return () => clearTimeout(t);
  }, [state]);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text!);
      setState("done");
    } catch {
      setOpen(true);
      setState("manual");
    }
  };
  return (
    <section className="agent">
      <div className="agent-head">
        <div>
          <h2>{title}</h2>
          <p className="muted">{hint}</p>
        </div>
        <button type="button" className="btn primary" aria-live="polite" disabled={!text} onClick={copy}>
          {state === "done" ? "복사했습니다" : state === "manual" ? "Ctrl+C로 복사하세요" : button}
        </button>
      </div>
      <details open={open} onToggle={(e) => setOpen(e.currentTarget.open)}>
        <summary>프롬프트 보기</summary>
        <pre ref={pre}>{text}</pre>
      </details>
    </section>
  );
}

export const usePrompts = () => useQuery({ queryKey: ["prompts"], queryFn: api.prompts, staleTime: Infinity });

export const Loading = () => <p className="muted" role="status">불러오는 중…</p>;

export function Failed({ error, retry }: { error: Error; retry?: () => void }) {
  return (
    <div className="empty" role="alert">
      <p>{error.message}</p>
      {retry && <button className="btn" onClick={retry}>다시 시도</button>}
    </div>
  );
}

export function NotFound() {
  useTitle("찾을 수 없음");
  return <p className="empty">페이지를 찾을 수 없습니다. <Link className="link" to="/">홈으로</Link></p>;
}
