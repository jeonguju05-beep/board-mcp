import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api, ApiError, type Demo } from "../api";
import { Failed, Loading, Md, NotFound, Tags, useMe, useTitle } from "../components";

const viewed = new Set<number>(); // 새로고침 전까지 글마다 한 번만 센다

function DemoVideo({ demo, title }: { demo: Demo; title: string }) {
  if (demo.kind === "iframe")
    return (
      <div className="video">
        <iframe src={demo.src} title={`${title} 데모 영상`} allow="encrypted-media; picture-in-picture; fullscreen" allowFullScreen loading="lazy" referrerPolicy="strict-origin-when-cross-origin" />
      </div>
    );
  if (demo.kind === "video") return <video className="video-file" src={demo.src} controls preload="metadata" />;
  return <a className="btn" href={demo.src} target="_blank" rel="noopener noreferrer">데모 영상 보기 ↗</a>;
}

export function PostPage() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const qc = useQueryClient();
  const admin = useMe().data?.admin ?? false;
  const post = useQuery({ queryKey: ["post", id], queryFn: () => api.post(id), enabled: Number.isInteger(id) });
  useTitle(post.data?.title);
  const loaded = post.isSuccess;
  useEffect(() => {
    if (!loaded || viewed.has(id)) return;
    viewed.add(id);
    api.view(id).catch(() => {});
  }, [id, loaded]);

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["post", id] });
    qc.invalidateQueries({ queryKey: ["posts"] });
  };
  const comment = useMutation({ mutationFn: (f: FormData) => api.comment(id, String(f.get("content")), String(f.get("author"))), onSuccess: refresh });
  const remove = useMutation({
    mutationFn: () => api.remove(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["posts"] });
      qc.invalidateQueries({ queryKey: ["skills"] });
      navigate("/");
    },
  });

  if (!Number.isInteger(id)) return <NotFound />;
  if (post.isPending) return <Loading />;
  if (post.isError)
    return post.error instanceof ApiError && post.error.status === 404 ? <NotFound /> : <Failed error={post.error} retry={post.refetch} />;
  const p = post.data;

  return (
    <>
      <article className="post">
        <h1>{p.title}</h1>
        <div className="meta muted">
          저자 <b>{p.author}</b> · {p.created_at}
          {p.updated_at !== p.created_at && <> · 수정 {p.updated_at}</>} · 조회 {p.views}
        </div>
        <div className="links">
          <a className="btn primary" href={p.deploy_url} target="_blank" rel="noopener noreferrer">배포 사이트 열기 ↗</a>
          <a className="btn" href={p.github_url} target="_blank" rel="noopener noreferrer">GitHub 저장소 ↗</a>
        </div>
        <section id="demo">
          <h2>데모 영상</h2>
          <DemoVideo demo={p.demo} title={p.title} />
        </section>
        <section>
          <h2>Skill Set</h2>
          <Tags skills={p.skills} />
        </section>
        <section>
          <h2>설명</h2>
          <Md>{p.description}</Md>
        </section>
        <div className="actions">
          <Link className="btn" to="/">목록</Link>
          {admin && (
            <>
              <Link className="btn" to={`/posts/${id}/edit`}>수정</Link>
              <button className="btn danger" disabled={remove.isPending} onClick={() => confirm("이 글을 삭제할까요?") && remove.mutate()}>삭제</button>
            </>
          )}
        </div>
        {remove.isError && <p className="error" role="alert">{remove.error.message}</p>}
      </article>

      <section id="comments" className="comments">
        <h2>댓글 {p.comments.length}</h2>
        {p.comments.map((c) => (
          <div className="comment" key={c.id}>
            <div><b>{c.author}</b> <span className="muted">{c.created_at}</span></div>
            <Md>{c.content}</Md>
          </div>
        ))}
        <form
          className="comment-form"
          onSubmit={(e) => {
            e.preventDefault();
            const form = e.currentTarget;
            comment.mutate(new FormData(form), { onSuccess: () => form.reset() });
          }}
        >
          <input name="author" maxLength={30} placeholder="이름 (비우면 익명)" aria-label="이름" />
          <textarea name="content" rows={3} required maxLength={2000} placeholder="댓글을 입력하세요" aria-label="댓글" />
          {comment.isError && <p className="error" role="alert">{Object.values((comment.error as ApiError).errors ?? {})[0] ?? comment.error.message}</p>}
          <button className="btn primary" disabled={comment.isPending}>댓글 등록</button>
        </form>
      </section>
    </>
  );
}
