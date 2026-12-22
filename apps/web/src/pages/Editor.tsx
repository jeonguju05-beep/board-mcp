import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, Navigate, useLocation, useNavigate, useParams } from "react-router";
import { api, ApiError, type FieldErrors } from "../api";
import { Failed, Loading, PromptBox, useMe, usePrompts, useTitle } from "../components";

const FIELDS = [
  { name: "title", label: "서비스 이름", max: 100, placeholder: "예: 오늘의 식단" },
  { name: "author", label: "저자", max: 30, placeholder: "만든 사람 또는 팀 이름" },
  { name: "deploy_url", label: "배포 링크", hint: "실제로 접속할 수 있는 서비스 주소", type: "url", placeholder: "https://" },
  { name: "github_url", label: "GitHub 링크", hint: "github.com 저장소 주소", type: "url", placeholder: "https://github.com/사용자/저장소" },
  { name: "demo_url", label: "데모 영상", hint: "YouTube·Vimeo 주소나 mp4·webm 파일 주소는 화면에 바로 재생됩니다", type: "url", placeholder: "https://youtu.be/..." },
  { name: "skills", label: "Skill Set", hint: "사용한 기술을 쉼표로 구분 (최대 20개)", max: 700, placeholder: "React, TypeScript, FastAPI, PostgreSQL" },
];

export function Editor() {
  const params = useParams();
  const id = params.id ? Number(params.id) : null;
  const heading = id === null ? "서비스 등록" : "서비스 수정";
  useTitle(heading);
  const me = useMe();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const prompts = usePrompts();
  const post = useQuery({ queryKey: ["post", id], queryFn: () => api.post(id!), enabled: id !== null });
  const save = useMutation({
    mutationFn: (v: Record<string, string>) => api.save(id, v),
    onSuccess: (r) => {
      for (const key of ["posts", "post", "skills"]) qc.invalidateQueries({ queryKey: [key] });
      navigate(`/posts/${r.id}`);
    },
  });

  if (me.isPending || (id !== null && post.isPending)) return <Loading />;
  if (me.isError) return <Failed error={me.error} retry={me.refetch} />;
  if (!me.data.admin) return <Navigate to={`/login?next=${encodeURIComponent(pathname)}`} replace />;
  if (post.isError) return <Failed error={post.error} />;

  const initial: Record<string, string> = post.data ? { ...(post.data as unknown as Record<string, string>), skills: post.data.skills.join(", ") } : {};
  const errors: FieldErrors = save.error instanceof ApiError ? save.error.errors : {};

  return (
    <>
      <h1>{heading}</h1>
      <p className="muted">모든 항목이 필수입니다.</p>
      {save.isError && <p className="error banner" role="alert">{save.error.message}</p>}
      <PromptBox
        title="데모 영상이 없나요?"
        hint="프롬프트를 복사해 코딩 에이전트에 붙여 넣으면 배포된 서비스를 녹화해 줍니다. 받은 주소를 아래에 넣으세요."
        text={prompts.data?.record_demo}
        button="녹화 프롬프트 복사"
      />
      <form
        className="editor"
        noValidate
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate(Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>);
        }}
      >
        {FIELDS.map((f) => (
          <label className={errors[f.name] ? "field has-error" : "field"} key={f.name}>
            <span className="label">{f.label} <em>*</em></span>
            <input name={f.name} type={f.type ?? "text"} maxLength={f.max ?? 500} defaultValue={initial[f.name]} placeholder={f.placeholder} />
            {errors[f.name] ? <span className="error">{errors[f.name]}</span> : f.hint && <span className="hint">{f.hint}</span>}
          </label>
        ))}
        <label className={errors.description ? "field has-error" : "field"}>
          <span className="label">설명 <em>*</em></span>
          <textarea name="description" rows={14} maxLength={50000} defaultValue={initial.description} placeholder="어떤 서비스인지, 주요 기능, 사용 방법 등 (마크다운 지원, 10자 이상)" />
          {errors.description && <span className="error">{errors.description}</span>}
        </label>
        <div className="actions">
          <Link className="btn" to={id === null ? "/" : `/posts/${id}`}>취소</Link>
          <button className="btn primary" disabled={save.isPending}>{id === null ? "등록" : "저장"}</button>
        </div>
      </form>
    </>
  );
}
