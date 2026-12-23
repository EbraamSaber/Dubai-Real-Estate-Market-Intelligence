"use client";

import { useEffect, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import type { FeatureCollection } from "geojson";
import { num } from "@/lib/format";

const RAMP = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]; // one hue, light to dark
const NO_DATA = "#e4e1d8";
if (typeof window !== "undefined") maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");

/** Choropleth of matched areas over a plain background (no third-party map tiles). */
export default function AreaMap({ shapes, values, title, digits = 0 }: {
  shapes: FeatureCollection; values: Map<string, number>; title: string; digits?: number;
}) {
  const host = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const current = useRef({ values, title, digits });
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  current.current = { values, title, digits };

  const sorted = [...values.values()].sort((a, b) => a - b);
  const breaks = [0.2, 0.4, 0.6, 0.8].map((q) => sorted[Math.floor(q * (sorted.length - 1))]);

  useEffect(() => {
    let instance: maplibregl.Map;
    try {
      instance = new maplibregl.Map({
        container: host.current!,
        style: { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#eef3f7" } }] },
        center: [55.27, 25.1], zoom: 9.6,
        attributionControl: { customAttribution: "Boundaries © OpenStreetMap contributors (ODbL)" },
      });
    } catch {
      setFailed(true); // no WebGL
      return;
    }
    map.current = instance;
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false });
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }));
    instance.on("load", () => {
      instance.addSource("areas", { type: "geojson", data: shapes });
      instance.addLayer({ id: "fill", type: "fill", source: "areas", paint: { "fill-color": NO_DATA } });
      instance.addLayer({ id: "edge", type: "line", source: "areas", paint: { "line-color": "#ffffff", "line-width": 1 } });
      instance.on("mousemove", "fill", (e) => {
        const properties = e.features![0].properties as { area_key: string; label: string };
        const { values: v, title: t, digits: d } = current.current;
        const value = v.get(properties.area_key);
        const text = document.createElement("div");
        text.textContent = `${properties.label}: ${value === undefined ? "too few records" : `${num(value, d)} ${t}`}`;
        popup.setLngLat(e.lngLat).setDOMContent(text).addTo(instance);
      });
      instance.on("mouseleave", "fill", () => popup.remove());
      const bounds = new maplibregl.LngLatBounds();
      const extend = (c: unknown): void => {
        if (!Array.isArray(c)) return;
        if (typeof c[0] === "number") bounds.extend(c as [number, number]);
        else c.forEach(extend);
      };
      shapes.features.forEach((f) => extend((f.geometry as { coordinates?: unknown }).coordinates));
      if (!bounds.isEmpty()) instance.fitBounds(bounds, { padding: 16, animate: false });
      setReady(true);
    });
    return () => { instance.remove(); setReady(false); };
  }, [shapes]);

  useEffect(() => {
    if (!ready || !map.current) return;
    const step: unknown[] = ["step", ["get", "v"], RAMP[0]];
    let last = -Infinity;
    breaks.forEach((b, i) => { if (b > last) { step.push(b, RAMP[i + 1]); last = b; } });
    const data: FeatureCollection = {
      ...shapes,
      features: shapes.features.map((f) => {
        const v = values.get(f.properties!.area_key);
        return { ...f, properties: { ...f.properties, v: v ?? null } };
      }),
    };
    (map.current.getSource("areas") as maplibregl.GeoJSONSource).setData(data);
    const colour = step.length > 3 ? ["case", ["==", ["get", "v"], null], NO_DATA, step] : NO_DATA;
    map.current.setPaintProperty("fill", "fill-color", colour as maplibregl.ExpressionSpecification);
  }, [ready, shapes, values]); // eslint-disable-line react-hooks/exhaustive-deps

  if (failed) return <p className="text-sm text-muted py-8 text-center">This browser cannot draw the map (WebGL is unavailable). The table below holds the same figures.</p>;
  return (
    <div>
      <div ref={host} style={{ height: 460, borderRadius: 8 }} role="region" aria-label={`Map of ${title} by area`} />
      {sorted.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 mt-2 text-xs text-muted">
          <span>{title}:</span>
          {[sorted[0], ...breaks].map((from, i) => (
            <span key={i} className="inline-flex items-center gap-1">
              <span style={{ background: RAMP[i], width: 14, height: 10, borderRadius: 2 }} />from {num(from, digits)}
            </span>
          ))}
          <span className="inline-flex items-center gap-1"><span style={{ background: NO_DATA, width: 14, height: 10, borderRadius: 2 }} />too few records</span>
        </div>
      )}
    </div>
  );
}
