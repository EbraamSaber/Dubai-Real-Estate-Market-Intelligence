"use client";

import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { EChartsOption } from "echarts";
import { SERIES } from "../design/theme";

export const reducedMotion = () => typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export function EChart({ option, height = 300, label }: { option: EChartsOption; height?: number | string; label: string }) {
  const host = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  useEffect(() => {
    const instance = echarts.init(host.current!);
    chart.current = instance;
    const observer = new ResizeObserver(() => instance.resize());
    observer.observe(host.current!);
    return () => { observer.disconnect(); instance.dispose(); chart.current = null; };
  }, []);
  useEffect(() => {
    chart.current?.setOption({ color: SERIES, animation: !reducedMotion(), animationDuration: 1100, animationEasing: "cubicOut", ...option }, true);
  }, [option]);
  return <div ref={host} style={{ height, width: "100%" }} role="img" aria-label={label} />;
}
