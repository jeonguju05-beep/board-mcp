import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { api } from "../api";
import { Failed, Loading, skillLink, useTitle } from "../components";

export function Skills() {
  useTitle("Skill Set");
  const skills = useQuery({ queryKey: ["skills"], queryFn: api.skills });
  return (
    <>
      <h1>Skill Set</h1>
      <p className="muted">등록된 서비스에 쓰인 기술입니다. 누르면 그 기술을 쓴 서비스만 모아 봅니다.</p>
      {skills.isPending ? <Loading /> : skills.isError ? <Failed error={skills.error} retry={skills.refetch} /> : skills.data.length ? (
        <ul className="tags big">
          {skills.data.map((s) => (
            <li key={s.skill}><Link className="tag" to={skillLink(s.skill)}>{s.skill} <span className="n">{s.count}</span></Link></li>
          ))}
        </ul>
      ) : <p className="empty">아직 등록된 기술이 없습니다.</p>}
    </>
  );
}
