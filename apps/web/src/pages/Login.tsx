import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useSearchParams } from "react-router";
import { api } from "../api";
import { useTitle } from "../components";

/** 로그인 뒤 돌아갈 곳은 이 사이트 안의 경로만 허용한다. */
function safeNext(next: string | null) {
  return next && next.startsWith("/") && !next.startsWith("//") && !next.includes("\\") ? next : "/";
}

export function Login() {
  useTitle("관리자 로그인");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const login = useMutation({
    mutationFn: api.login,
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["me"] });
      navigate(safeNext(params.get("next")), { replace: true });
    },
  });
  return (
    <>
      <h1>관리자 로그인</h1>
      <form className="editor login" onSubmit={(e) => { e.preventDefault(); login.mutate(String(new FormData(e.currentTarget).get("password"))); }}>
        <input type="password" name="password" required autoFocus autoComplete="current-password" placeholder="관리자 비밀번호" aria-label="관리자 비밀번호" />
        {login.isError && <p className="error" role="alert">{login.error.message}</p>}
        <button className="btn primary" disabled={login.isPending}>로그인</button>
      </form>
    </>
  );
}
