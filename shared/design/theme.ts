/** Colours and chart styles shared by the dashboard and the presentation. Mirrors tokens.css. */
import type { EChartsOption } from "echarts";
import { num } from "../lib/format";

export const C = {
  navy: "#0f2438", navyDeep: "#0b1622", navySoft: "#1d3147", cream: "#f8f7f3", line: "#e3e0d8",
  gold: "#c9a45c", goldInk: "#8a6a2b", muted: "#5d6670", mist: "#c8d1db",
  blue: "#257de0", orange: "#f47230", aqua: "#00b894", grid: "#e4e4e4", noData: "#e4e1d8",
};
/** Categorical series, always assigned in this order (colour-vision validated). */
export const SERIES = [C.blue, C.orange, C.aqua];
export const HOME_COLOR: Record<string, string> = { Apartment: C.blue, Villa: C.orange, All: C.blue };
/** One hue, light to dark, ending in the brand navy. */
export const RAMP = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"];

export const AXIS = {
  axisLine: { lineStyle: { color: "#c9c6bd" } },
  axisTick: { show: false },
  axisLabel: { color: C.muted },
  splitLine: { lineStyle: { color: C.grid } },
  nameTextStyle: { color: C.muted },
};
export const TOOLTIP = {
  backgroundColor: "#fff", borderColor: C.gold, borderWidth: 1,
  textStyle: { color: C.navy, fontSize: 12 },
};
export const TEXT = { fontFamily: '"Segoe UI", system-ui, sans-serif' };

export interface Line { name: string; color: string; data: (number | null)[]; area?: boolean }

export function lineOption(months: string[], lines: Line[], unit: string): EChartsOption {
  return {
    textStyle: TEXT,
    grid: { left: 8, right: 32, top: lines.length > 1 ? 64 : 34, bottom: 8, containLabel: true },
    legend: lines.length > 1 ? { top: 0, left: 0, textStyle: { color: C.muted }, icon: "roundRect", itemHeight: 4 } : undefined,
    tooltip: { trigger: "axis", ...TOOLTIP, valueFormatter: (v) => (v == null ? "too few records" : num(v as number)) },
    xAxis: { type: "category", data: months, boundaryGap: false, ...AXIS },
    yAxis: { type: "value", name: unit, scale: true, ...AXIS },
    series: lines.map((l) => ({
      type: "line", name: l.name, data: l.data, showSymbol: false, connectNulls: false, smooth: false,
      lineStyle: { width: 2, color: l.color }, itemStyle: { color: l.color },
      areaStyle: l.area ? { color: l.color, opacity: 0.08 } : undefined,
    })),
  };
}

export function barOption(names: string[], values: number[], unit: string, color = C.blue, digits = 0): EChartsOption {
  return {
    textStyle: TEXT,
    grid: { left: 8, right: 64, top: 4, bottom: 4, containLabel: true },
    tooltip: { trigger: "item", ...TOOLTIP, valueFormatter: (v) => `${num(v as number, digits)} ${unit}` },
    xAxis: { type: "value", show: false },
    yAxis: { type: "category", data: names, inverse: true, ...AXIS, axisLine: { show: false },
             axisLabel: { color: C.navy, width: 200, overflow: "break", lineHeight: 13 } },
    series: [{
      type: "bar", data: values, barMaxWidth: 16, itemStyle: { color, borderRadius: [0, 4, 4, 0] },
      label: { show: true, position: "right", color: C.navy, formatter: (p) => num(p.value as number, digits) + (unit === "%" ? "%" : "") },
    }],
  };
}

export interface ScatterPoint { x: number; y: number; name: string; group: string }

export function scatterOption(points: ScatterPoint[], groups: string[], xName: string, yName: string, legend = true): EChartsOption {
  const safe = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  return {
    textStyle: TEXT,
    grid: { left: 8, right: 24, top: legend ? 70 : 34, bottom: 34, containLabel: true },
    legend: legend ? { type: "scroll", top: 0, left: 0, right: 0, textStyle: { color: C.muted } } : undefined,
    tooltip: {
      ...TOOLTIP,
      formatter: (p: unknown) => {
        const [x, y, name] = (p as { data: [number, number, string] }).data;
        return `<b>${safe(name)}</b><br/>${safe(xName)}: ${num(x, 1)}<br/>${safe(yName)}: ${num(y, 2)}`;
      },
    },
    xAxis: { type: "value", name: xName, nameLocation: "middle", nameGap: 28, scale: true, ...AXIS },
    yAxis: { type: "value", name: yName, scale: true, ...AXIS, nameTextStyle: { color: C.muted, align: "left" } },
    series: groups.map((g, i) => ({
      type: "scatter" as const, name: g, symbolSize: 11,
      itemStyle: { color: SERIES[i % SERIES.length], borderColor: "#fff", borderWidth: 1.5 },
      data: points.filter((p) => p.group === g).map((p) => [p.x, p.y, p.name]),
    })),
  };
}
