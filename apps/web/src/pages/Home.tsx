import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router";
import { api, PER_PAGE } from "../api";
import { Failed, Loading, PromptBox, skillLink, Tags, usePrompts, useTitle } from "../components";

export function Home() {
  useTitle();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const skill = params.get("skill") ?? "";
  const page = Math.max(Number(params.get("page")) || 1, 1);
  const list = useQuery({ queryKey: ["posts", page, q, skill], queryFn: () => api.posts(page, q, skill), placeholderData: keepPreviousData });
  const skills = useQuery({ queryKey: ["skills"], queryFn: api.skills });
  const prompts = usePrompts();
  const total = list.data?.total ?? 0;
  const pages = Math.max(Math.ceil(total / PER_PAGE), 1);

  const pageLink = (n: number) => {
    const p = new URLSearchParams(params);
    p.set("page", String(n));
    return `/?${p}`;
  };
  const search = (form: FormData) => {
    const p = new URLSearchParams();
    if (skill) p.set("skill", skill);
    const v = String(form.get("q") ?? "").trim();
    if (v) p.set("q", v);
    setParams(p);
  };

  return (
    <>
      <section className="hero">
        <h1>웹 서비스 소개</h1>
        <p className="muted">직접 만든 웹 서비스를 GitHub 저장소, 데모 영상, 배포 링크와 함께 소개합니다.</p>
      </section>

      {!q && !skill && page === 1 && (
        <PromptBox
          title="AI 에이전트로 등록하기"
          hint="프롬프트를 복사해 Claude Code 같은 코딩 에이전트에 붙여 넣으세요. 데모 영상이 없으면 에이전트가 녹화까지 도와줍니다."
          text={prompts.data?.register_service}
        />
      )}

      <div className="toolbar">
        <span className="muted">
          {skill ? <><b>{skill}</b>를 쓴 서비스 {total}개 · <Link className="link" to="/">전체 보기</Link></> : <>서비스 {total}개</>}
        </span>
        <form className="search" key={q} onSubmit={(e) => { e.preventDefault(); search(new FormData(e.currentTarget)); }}>
          <input name="q" defaultValue={q} placeholder="이름·설명·기술·저자 검색" aria-label="검색" />
          <button className="btn">검색</button>
        </form>
      </div>

      {!skill && !!skills.data?.length && (
        <ul className="tags filter">
          {skills.data.slice(0, 12).map((s) => (
            <li key={s.skill}><Link className="tag" to={skillLink(s.skill)}>{s.skill} <span className="n">{s.count}</span></Link></li>
          ))}
          <li><Link className="tag more" to="/skills">전체 기술 →</Link></li>
        </ul>
      )}

      {list.isPending ? <Loading /> : list.isError ? <Failed error={list.error} retry={list.refetch} /> : list.data.posts.length ? (
        <div className="grid">
          {list.data.posts.map((p) => (
            <article className="card" key={p.id}>
              <Link className="card-main" to={`/posts/${p.id}`}>
                <h2>{p.title}</h2>
                <p className="by muted">by {p.author}</p>
                <p className="desc">{p.description}</p>
              </Link>
              <Tags skills={p.skills.slice(0, 6)} active={skill} />
              <div className="card-links">
                <a href={p.deploy_url} target="_blank" rel="noopener noreferrer">배포 사이트 ↗</a>
                <a href={p.github_url} target="_blank" rel="noopener noreferrer">GitHub ↗</a>
                <span className="muted stat">조회 {p.views} · 댓글 {p.comment_count}</span>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className="empty">{q || skill ? "조건에 맞는 서비스가 없습니다." : "아직 소개된 서비스가 없습니다."}</p>
      )}

      {pages > 1 && (
        <nav className="pager" aria-label="페이지">
          {Array.from({ length: pages }, (_, i) => i + 1).map((n) => (
            <Link key={n} to={pageLink(n)} className={n === page ? "on" : ""} aria-current={n === page ? "page" : undefined}>{n}</Link>
          ))}
        </nav>
      )}
    </>
  );
}
