"use client";

import { useEffect, useState } from "react";

export * from "../../shared/lib/types";

export type Load<T> = { data?: T; error?: string };

const cache = new Map<string, Promise<unknown>>();

function fetchJson(file: string): Promise<unknown> {
  if (!cache.has(file)) {
    const request = fetch(`/data/${file}`).then((r) => {
      if (!r.ok) throw new Error(`${file}: HTTP ${r.status}`);
      return r.json();
    });
    request.catch(() => cache.delete(file)); // allow a retry after a failure
    cache.set(file, request);
  }
  return cache.get(file)!;
}

export function useData<T>(file: string): Load<T> {
  const [state, setState] = useState<Load<T>>({});
  useEffect(() => {
    let live = true;
    fetchJson(file)
      .then((data) => live && setState({ data: data as T }))
      .catch((error: Error) => live && setState({ error: error.message }));
    return () => { live = false; };
  }, [file]);
  return state;
}
