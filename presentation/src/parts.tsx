import type { CSSProperties, ReactNode } from "react";
import { photo, photoSrc } from "./data";

export const delay = (i: number): CSSProperties => ({ animationDelay: `${0.12 + i * 0.09}s` });

export function Credit({ id }: { id: string }) {
  const p = photo(id);
  return p ? <span className="credit">{p.subject} · Photo: {p.artist}, {p.licence}</span> : null;
}

/** Standard slide: kicker, serif title, gold rule, one-line takeaway, then the content. */
export function Slide({ kicker, title, takeaway, children }: { kicker: string; title: string; takeaway?: string; children: ReactNode }) {
  return (
    <div className="page">
      <header className="reveal">
        <div className="lux-kicker">{kicker}</div>
        <h2>{title}</h2>
        {takeaway && <p>{takeaway}</p>}
      </header>
      <div className="content">{children}</div>
    </div>
  );
}

/** Full-bleed photograph with a navy gradient; used for the cover and section openers. */
export function Cinematic({ id, children }: { id: string; children: ReactNode }) {
  const p = photo(id);
  return (
    <div className="cinematic">
      {p && <img className="backdrop" src={photoSrc(p)} alt={p.subject} />}
      <div className="shade" />
      <div className="cine-body">{children}</div>
      <Credit id={id} />
    </div>
  );
}
