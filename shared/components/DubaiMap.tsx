"use client";

/** Choropleth of Dubai areas on an OpenStreetMap-based basemap, with search and an area panel. */
import { useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import type { FeatureCollection, Feature } from "geojson";
import { C, RAMP } from "../design/theme";
import { num, shortName } from "../lib/format";
import type { Area, HomeType, Photo, Unmapped } from "../lib/types";
import { AreaPanel, KIND_LABEL } from "./AreaPanel";
import { reducedMotion } from "./EChart";

export const MAP_METRICS = {
  median_psf: { label: "Median price per sq ft", unit: "AED per sq ft", digits: 0 },
  median_price: { label: "Median sale price", unit: "AED", digits: 0 },
  median_rent: { label: "Median annual rent", unit: "AED per year", digits: 0 },
  gross_yield_pct: { label: "Gross rental yield", unit: "% gross yield", digits: 2 },
  price_growth_pct: { label: "Price change, year on year", unit: "% change", digits: 1 },
  score: { label: "Opportunity Score", unit: "score (0-100)", digits: 1 },
  sales: { label: "Sales activity", unit: "sales", digits: 0 },
} as const;
export type MapMetric = keyof typeof MAP_METRICS;

/** Keyless vector basemap (OpenFreeMap, OpenStreetMap data). Attribution comes with the style. */
const STYLE_URL = "https://tiles.openfreemap.org/styles/positron";
const PLAIN: maplibregl.StyleSpecification = {
  version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#eef1f4" } }],
};

async function loadStyle(): Promise<{ style: maplibregl.StyleSpecification; online: boolean }> {
  try {
    const response = await fetch(STYLE_URL, { signal: AbortSignal.timeout(7000) });
    if (!response.ok) throw new Error(String(response.status));
    const style = (await response.json()) as maplibregl.StyleSpecification;
    for (const layer of style.layers) { // tint the basemap towards the brand palette
      if (layer.type === "background") layer.paint = { ...layer.paint, "background-color": C.cream };
      if (layer.type === "fill" && /water/i.test(layer.id)) layer.paint = { ...layer.paint, "fill-color": "#cbd8e4" };
    }
    return { style, online: true };
  } catch {
    return { style: PLAIN, online: false };
  }
}

function boundsOf(features: Feature[]): maplibregl.LngLatBounds {
  const bounds = new maplibregl.LngLatBounds();
  const walk = (c: unknown): void => {
    if (!Array.isArray(c)) return;
    if (typeof c[0] === "number") bounds.extend(c as [number, number]);
    else c.forEach(walk);
  };
  features.forEach((f) => walk((f.geometry as { coordinates?: unknown }).coordinates));
  return bounds;
}

export function DubaiMap({ shapes, areas, unmapped, home, metric, height = 520, photos = [], photoSrc,
  showPanel = true, cooperative = false, selected, onSelect }: {
  shapes: FeatureCollection; areas: Area[]; unmapped: Unmapped[]; home: HomeType; metric: MapMetric; height?: number | string;
  photos?: Photo[]; photoSrc?: (photo: Photo) => string; showPanel?: boolean; cooperative?: boolean;
  selected?: string | null; onSelect?: (key: string | null) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const [own, setOwn] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [state, setState] = useState<"loading" | "online" | "offline" | "unsupported">("loading");
  const [query, setQuery] = useState("");
  const key = selected === undefined ? own : selected;
  const choose = useRef((_: string | null) => {});
  choose.current = (k) => { setOwn(k); onSelect?.(k); };

  const meta = MAP_METRICS[metric];
  const values = useMemo(() => new Map(areas.filter((a) => a.home_type === home && a[metric] != null)
    .map((a) => [a.area_key, a[metric] as number])), [areas, home, metric]);
  const current = useRef({ values, meta });
  current.current = { values, meta };
  const names = useMemo(() => {
    const all = new Map<string, string>();
    areas.forEach((a) => all.set(a.label, a.area_key));
    unmapped.forEach((u) => all.set(u.label, u.area_key));
    return all;
  }, [areas, unmapped]);

  const onShapes = shapes.features.map((f) => values.get(f.properties!.area_key)).filter((v): v is number => v !== undefined).sort((a, b) => a - b);
  const breaks = [0.2, 0.4, 0.6, 0.8].map((q) => onShapes[Math.floor(q * (onShapes.length - 1))]);

  useEffect(() => {
    let live = true;
    let instance: maplibregl.Map | null = null;
    loadStyle().then(({ style, online }) => {
      if (!live) return;
      try {
        instance = new maplibregl.Map({ container: host.current!, style, center: [55.23, 25.11], zoom: 10,
          cooperativeGestures: cooperative, attributionControl: false });
      } catch {
        setState("unsupported");
        return;
      }
      map.current = instance;
      instance.addControl(new maplibregl.AttributionControl({ compact: true,
        customAttribution: "Area shapes © OpenStreetMap contributors (ODbL)" }));
      instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
      const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, maxWidth: "260px" });
      instance.on("load", () => {
        const m = instance!;
        const geometry = (kind: string) => ["==", ["get", "kind"], kind] as maplibregl.FilterSpecification;
        m.addSource("areas", { type: "geojson", data: shapes });
        m.addLayer({ id: "fill", type: "fill", source: "areas", filter: ["!=", ["get", "kind"], "point"], paint: { "fill-color": C.noData, "fill-opacity": 0.8 } });
        m.addLayer({ id: "edge", type: "line", source: "areas", filter: geometry("boundary"), paint: { "line-color": "#ffffff", "line-width": 1.2 } });
        m.addLayer({ id: "outline", type: "line", source: "areas", filter: geometry("outline"), paint: { "line-color": C.navy, "line-width": 1.4, "line-dasharray": [2, 1.5] } });
        m.addLayer({ id: "point", type: "circle", source: "areas", filter: geometry("point"), paint: { "circle-color": "#ffffff", "circle-radius": 6, "circle-stroke-width": 3.5, "circle-stroke-color": C.noData } });
        m.addLayer({ id: "picked", type: "line", source: "areas", filter: ["==", ["get", "area_key"], ""], paint: { "line-color": C.gold, "line-width": 4 } });
        m.addLayer({ id: "picked-point", type: "circle", source: "areas", filter: ["==", ["get", "area_key"], ""], paint: { "circle-color": "rgba(0,0,0,0)", "circle-radius": 13, "circle-stroke-width": 3, "circle-stroke-color": C.gold } });
        for (const layer of ["fill", "point"]) {
          m.on("mousemove", layer, (e) => {
            const p = e.features![0].properties as { area_key: string; label: string; kind: keyof typeof KIND_LABEL };
            const value = current.current.values.get(p.area_key);
            const box = document.createElement("div");
            box.className = "dmap-popup";
            const title = document.createElement("b");
            title.textContent = p.label;
            const line = document.createElement("div");
            line.textContent = value === undefined ? "Too few records" : `${num(value, current.current.meta.digits)} ${current.current.meta.unit}`;
            const note = document.createElement("div");
            note.textContent = KIND_LABEL[p.kind];
            note.style.color = C.muted;
            box.append(title, line, note);
            popup.setLngLat(e.lngLat).setDOMContent(box).addTo(m);
            m.getCanvas().style.cursor = "pointer";
          });
          m.on("mouseleave", layer, () => { popup.remove(); m.getCanvas().style.cursor = ""; });
          m.on("click", layer, (e) => choose.current((e.features![0].properties as { area_key: string }).area_key));
        }
        const withData = shapes.features.filter((f) => current.current.values.has(f.properties!.area_key) && f.properties!.kind !== "point");
        if (withData.length) m.fitBounds(boundsOf(withData), { padding: 24, animate: false });
        setState(online ? "online" : "offline");
        setReady(true);
      });
    });
    return () => { live = false; setReady(false); map.current = null; instance?.remove(); };
  }, [shapes, cooperative]);

  useEffect(() => {
    const m = map.current;
    if (!ready || !m) return;
    const data: FeatureCollection = { ...shapes, features: shapes.features.map((f) => ({
      ...f, properties: { ...f.properties, v: values.get(f.properties!.area_key) ?? null } })) };
    (m.getSource("areas") as maplibregl.GeoJSONSource).setData(data);
    const step: unknown[] = ["step", ["get", "v"], RAMP[0]];
    let last = -Infinity;
    breaks.forEach((b, i) => { if (b !== undefined && b > last) { step.push(b, RAMP[i + 1]); last = b; } });
    const colour = (step.length > 3 ? ["case", ["==", ["typeof", ["get", "v"]], "number"], step, C.noData] : C.noData) as unknown as maplibregl.ExpressionSpecification;
    m.setPaintProperty("fill", "fill-color", colour);
    m.setPaintProperty("point", "circle-stroke-color", colour);
  }, [ready, shapes, values]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const m = map.current;
    if (!ready || !m) return;
    m.setFilter("picked", ["all", ["!=", ["get", "kind"], "point"], ["==", ["get", "area_key"], key ?? ""]]);
    m.setFilter("picked-point", ["all", ["==", ["get", "kind"], "point"], ["==", ["get", "area_key"], key ?? ""]]);
    const feature = shapes.features.find((f) => f.properties!.area_key === key);
    if (feature) m.fitBounds(boundsOf([feature]), { padding: 120, maxZoom: 12.5, duration: reducedMotion() ? 0 : 900 });
  }, [ready, key, shapes]);

  const search = (text: string) => {
    setQuery(text);
    const typed = text.trim().toLowerCase();
    if (!typed) return;
    const exact = [...names.keys()].find((n) => n.toLowerCase() === typed);
    if (exact) choose.current(names.get(exact)!);
  };
  const submit = () => {
    const typed = query.trim().toLowerCase();
    const list = [...names.keys()];
    const found = list.find((n) => shortName(n).toLowerCase() === typed) ?? list.find((n) => n.toLowerCase().includes(typed));
    if (typed && found) choose.current(names.get(found)!);
  };
  const listId = `areas-${metric}-${home}`;
  const photo = key ? photos.find((p) => p.areaKeys.includes(key)) : undefined;

  return (
    <div>
      <div className={showPanel ? "dmap" : "dmap no-panel"} style={{ height: undefined }}>
        <div className="dmap-stage" style={{ height }}>
          <div className="dmap-tools">
            <input className="control" list={listId} value={query} placeholder="Search an area, e.g. Dubai Marina" aria-label="Search an area"
              onChange={(e) => search(e.target.value)} onKeyDown={(e) => { e.stopPropagation(); if (e.key === "Enter") submit(); }} />
            <datalist id={listId}>{[...names.keys()].sort().map((n) => <option key={n} value={n} />)}</datalist>
            {key && <button className="btn btn-ghost" style={{ background: "#fff" }} onClick={() => { setQuery(""); choose.current(null); }}>Clear</button>}
          </div>
          <div ref={host} className="dmap-canvas" role="region" aria-label={`Map of ${meta.label} by area`} />
          {state !== "online" && (
            <div className="dmap-status">
              {state === "loading" ? "Loading map…" : state === "offline" ? "Basemap unavailable offline; area shapes only" : "This browser cannot draw the map (WebGL unavailable)"}
            </div>
          )}
        </div>
        {showPanel && (
          <div style={{ height, display: "flex", flexDirection: "column" }}>
            <AreaPanel areaKey={key} home={home} areas={areas} unmapped={unmapped} photo={photo} photoSrc={photo && photoSrc?.(photo)} />
          </div>
        )}
      </div>
      <div className="dmap-legend">
        <span>{meta.unit}:</span>
        {onShapes.length > 0 && [onShapes[0], ...breaks].map((from, i) => (
          <span key={i}><i style={{ background: RAMP[i] }} />from {num(from, meta.digits)}</span>
        ))}
        <span><i style={{ background: C.noData }} />too few records</span>
        <span><i style={{ background: "#fff", border: `1.5px dashed ${C.navy}` }} />community outline</span>
        <span><i style={{ background: "#fff", border: `3px solid ${RAMP[2]}`, borderRadius: 99, width: 11, height: 11 }} />location point only</span>
      </div>
    </div>
  );
}
