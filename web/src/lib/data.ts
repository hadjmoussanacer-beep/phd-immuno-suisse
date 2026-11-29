import { useEffect, useState } from "react";
import type { Lab, Meta, Notice, Offer, SourceInfo } from "./types";
import type { CC } from "./country";

export type SiteConfig = {
  mode: "local" | "online";
  supabaseUrl: string;
  supabaseAnonKey: string;
  vapidPublicKey: string;
  refreshEndpoint: string;
  githubRepo: string;
};

const cache = new Map<string, Promise<unknown>>();

export function fetchJson<T>(path: string, fresh = false): Promise<T> {
  if (!fresh && cache.has(path)) return cache.get(path) as Promise<T>;
  const p = fetch(`./${path}${fresh ? `?t=${Date.now()}` : ""}`, { cache: fresh ? "no-store" : "default" }).then((r) => {
    if (!r.ok) throw new Error(`${path} : HTTP ${r.status}`);
    return r.json() as Promise<T>;
  });
  cache.set(path, p);
  p.catch(() => cache.delete(path));
  return p;
}

export function clearDataCache() {
  cache.clear();
}

export function useJson<T>(path: string | null, version = 0): { data: T | null; error: string | null; loading: boolean } {
  const [state, set] = useState<{ data: T | null; error: string | null; loading: boolean }>({ data: null, error: null, loading: !!path });
  useEffect(() => {
    if (!path) return;
    let alive = true;
    set((s) => ({ ...s, loading: true }));
    fetchJson<T>(path, version > 0)
      .then((d) => alive && set({ data: d, error: null, loading: false }))
      .catch((e) => alive && set({ data: null, error: String(e.message || e), loading: false }));
    return () => {
      alive = false;
    };
  }, [path, version]);
  return state;
}

export type FX = { eur_chf: number; date: string | null; source: string; fetched: string };
const P = (cc: CC, f: string) => `data/${cc}/${f}`;
export const useOffers = (cc: CC, v = 0) => useJson<Offer[]>(P(cc, "offers.json"), v);
export const useArchive = (cc: CC, v = 0) => useJson<Offer[]>(P(cc, "archive.json"), v);
export const useLabs = (cc: CC, v = 0) => useJson<Lab[]>(P(cc, "labs.json"), v);
export const useMeta = (cc: CC, v = 0) => useJson<Meta>(P(cc, "meta.json"), v);
export const useSources = (cc: CC, v = 0) => useJson<SourceInfo>(P(cc, "sources.json"), v);
export const useNotices = (cc: CC | null, v = 0) => useJson<Notice[]>(cc ? P(cc, "notifications.json") : null, v);
export const useOfferDetail = (cc: CC, id: string | null, v = 0) => useJson<Offer>(id ? P(cc, `offers/${id}.json`) : null, v);
export const useFx = () => useJson<FX>("data/fx.json", 0);

let cfgPromise: Promise<SiteConfig> | null = null;
export function getConfig(): Promise<SiteConfig> {
  if (!cfgPromise)
    cfgPromise = fetch("./config.json", { cache: "no-store" })
      .then((r) => r.json())
      .catch(() => ({ mode: "local", supabaseUrl: "", supabaseAnonKey: "", vapidPublicKey: "", refreshEndpoint: "/api/refresh", githubRepo: "" }));
  return cfgPromise;
}
