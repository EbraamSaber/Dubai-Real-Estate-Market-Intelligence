import { useCallback, useEffect, useRef, useState } from "react";
import { SLIDES } from "./slides";

const fromHash = () => Math.max(0, Math.min(SLIDES.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1));
const typing = (target: EventTarget | null) => target instanceof HTMLElement && !!target.closest("input, select, textarea, .maplibregl-map");

export function Deck() {
  const [at, setAt] = useState(fromHash);
  const [printing, setPrinting] = useState(false);
  const [menu, setMenu] = useState(false);
  const touch = useRef<number | null>(null);
  const go = useCallback((i: number) => { setAt(Math.max(0, Math.min(SLIDES.length - 1, i))); setMenu(false); }, []);

  useEffect(() => { history.replaceState(null, "", `#${at + 1}`); }, [at]);
  useEffect(() => {
    const fit = () => document.documentElement.style.setProperty("--s", String(Math.min(innerWidth / 1280, innerHeight / 720)));
    const keys = (e: KeyboardEvent) => {
      if (typing(e.target) || e.ctrlKey || e.metaKey || e.altKey) return;
      const onButton = e.target instanceof HTMLElement && !!e.target.closest("button, a");
      if (["ArrowRight", "ArrowDown", "PageDown"].includes(e.key) || (e.key === " " && !onButton)) { e.preventDefault(); setAt((i) => Math.min(SLIDES.length - 1, i + 1)); }
      else if (["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key)) { e.preventDefault(); setAt((i) => Math.max(0, i - 1)); }
      else if (e.key === "Home") go(0);
      else if (e.key === "End") go(SLIDES.length - 1);
      else if (e.key.toLowerCase() === "f") toggleFullscreen();
      else if (e.key === "Escape") setMenu(false);
    };
    const hash = () => setAt(fromHash());
    const before = () => setPrinting(true), after = () => setPrinting(false);
    fit();
    addEventListener("resize", fit); addEventListener("keydown", keys); addEventListener("hashchange", hash);
    addEventListener("beforeprint", before); addEventListener("afterprint", after);
    return () => {
      removeEventListener("resize", fit); removeEventListener("keydown", keys); removeEventListener("hashchange", hash);
      removeEventListener("beforeprint", before); removeEventListener("afterprint", after);
    };
  }, [go]);

  const current = SLIDES[at];
  return (
    <div
      onTouchStart={(e) => { touch.current = typing(e.target) ? null : e.touches[0].clientX; }}
      onTouchEnd={(e) => {
        if (touch.current === null) return;
        const moved = e.changedTouches[0].clientX - touch.current;
        if (Math.abs(moved) > 60) go(at + (moved < 0 ? 1 : -1));
      }}
    >
      <div id="bar" style={{ width: `${((at + 1) / SLIDES.length) * 100}%` }} />
      {(printing ? SLIDES : [current]).map((s, i) => (
        <section key={s.id} className={`slide ${s.tone ?? ""}`} aria-label={`Slide ${(printing ? i : at) + 1}: ${s.title}`}>
          <s.body />
        </section>
      ))}
      {menu && (
        <ol className="menu" aria-label="Slides">
          {SLIDES.map((s, i) => (
            <li key={s.id}><button aria-current={i === at} onClick={() => go(i)}><span>{i + 1}</span>{s.title}</button></li>
          ))}
        </ol>
      )}
      <nav className="dock" aria-label="Presentation controls">
        <button onClick={() => go(at - 1)} disabled={at === 0} aria-label="Previous slide">←</button>
        <button onClick={() => setMenu((m) => !m)} aria-expanded={menu}>{at + 1} / {SLIDES.length}</button>
        <button onClick={() => go(at + 1)} disabled={at === SLIDES.length - 1} aria-label="Next slide">→</button>
        <button onClick={toggleFullscreen} aria-label="Full screen">⛶</button>
      </nav>
    </div>
  );
}

function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen?.();
}
