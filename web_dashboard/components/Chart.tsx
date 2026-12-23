"use client";

import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import { num } from "@/lib/format";

/** Validated categorical palette, always assigned in this order. */
export const SERIES = ["#257de0", "#f47230", "#00b894"];
export const HOME_COLOR: Record<string, string> = { Apartment: SERIES[0], Villa: SERIES[1], All: SERIES[0] };

const AXIS = {
  axisLine: { lineStyle: { color: "#c2c2c2" } },
  axisLabel: { color: "#666666" },
  splitLine: { lineStyle: { color: "#e7e7e7" } },
  nameTextStyle: { color: "#666666" },
};

export function Chart({ option, height = 300, label }: { option: echarts.EChartsOption; height?: number; label: string }) {
  const host = useRef<HTMLDivElement>(null);
  const chart = useRef<echarts.ECharts | null>(null);
  useEffect(() => {
    const instance = echarts.init(host.current!);
    chart.current = instance;
    const observer = new ResizeObserver(() => instance.resize());
    observer.observe(host.current!);
    return () => { observer.disconnect(); instance.dispose(); };
  }, []);
  useEffect(() => { chart.current?.setOption({ color: SERIES, animationDuration: 250, ...option }, true); }, [option]);
  return <div ref={host} style={{ height }} role="img" aria-label={label} />;
}

export interface Line { name: string; color: string; data: (number | null)[]; dashed?: boolean }

export function lineOption(months: string[], lines: Line[], unit: string): echarts.EChartsOption {
  return {
    grid: { left: 8, right: 32, top: lines.length > 1 ? 64 : 32, bottom: 8, containLabel: true },
    legend: lines.length > 1 ? { top: 0, left: 0, textStyle: { color: "#666666" } } : undefined,
    tooltip: { trigger: "axis", valueFormatter: (v) => (v == null ? "too few records" : num(v as number)) },
    xAxis: { type: "category", data: months, boundaryGap: false, ...AXIS },
    yAxis: { type: "value", name: unit, scale: true, ...AXIS },
    series: lines.map((l) => ({
      type: "line", name: l.name, data: l.data, showSymbol: false, connectNulls: false,
      lineStyle: { width: 2, color: l.color, type: l.dashed ? "dashed" : "solid" }, itemStyle: { color: l.color },
    })),
  };
}

export function barOption(names: string[], values: number[], unit: string, color = SERIES[0]): echarts.EChartsOption {
  return {
    grid: { left: 8, right: 48, top: 8, bottom: 24, containLabel: true },
    tooltip: { trigger: "item", valueFormatter: (v) => `${num(v as number, 1)} ${unit}` },
    xAxis: { type: "value", name: unit, nameLocation: "middle", nameGap: 28, ...AXIS },
    yAxis: { type: "category", data: names, inverse: true, ...AXIS,
             axisLabel: { color: "#666666", width: 210, overflow: "break", lineHeight: 13 } },
    series: [{ type: "bar", data: values, barMaxWidth: 16, itemStyle: { color, borderRadius: [0, 4, 4, 0] } }],
  };
}

export { AXIS };
