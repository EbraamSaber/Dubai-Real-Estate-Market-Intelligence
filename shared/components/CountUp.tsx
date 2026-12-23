"use client";

import { useEffect, useRef, useState } from "react";
import { reducedMotion } from "./EChart";

/** Counts from zero to `value` once it scrolls into view; shows the exact value at the end. */
export function CountUp({ value, format, duration = 1400 }: { value: number; format: (n: number) => string; duration?: number }) {
  const host = useRef<HTMLSpanElement>(null);
  const [shown, setShown] = useState(value);
  useEffect(() => {
    if (reducedMotion()) { setShown(value); return; }
    let frame = 0;
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      const start = performance.now();
      const step = (now: number) => {
        const t = Math.min(1, (now - start) / duration);
        setShown(t === 1 ? value : value * (1 - Math.pow(1 - t, 3)));
        if (t < 1) frame = requestAnimationFrame(step);
      };
      setShown(0);
      frame = requestAnimationFrame(step);
    });
    observer.observe(host.current!);
    return () => { observer.disconnect(); cancelAnimationFrame(frame); setShown(value); };
  }, [value, duration]);
  return <span ref={host} aria-label={format(value)}>{format(shown)}</span>;
}
