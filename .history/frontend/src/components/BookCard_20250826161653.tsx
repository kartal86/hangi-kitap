import type { RecommendItem } from "../app/lib/api";
import IconBook from "./IconBook";

export default function BookCard({ it }: { it: RecommendItem }) {
  return (
    <article className="paper book">
      <div className="title">
        <IconBook />
        <span>{it.title}</span>
      </div>
      <p className="meta">
        <strong>Yazar:</strong> {it.author || "-"} &nbsp;|&nbsp;
        <strong>Dil:</strong> {it.language || "-"} &nbsp;|&nbsp;
        <strong>Çeviri:</strong> {String(it.is_translation ?? "-")}
      </p>
      {it.reason && <p className="reason">{it.reason}</p>}
      {it.sources?.length ? (
        <p className="sources">
          {it.sources.map((s, i) => (
            <a key={i} href={s.url} target="_blank" rel="noreferrer">{s.type}</a>
          ))}
        </p>
      ) : null}
    </article>
  );
}
