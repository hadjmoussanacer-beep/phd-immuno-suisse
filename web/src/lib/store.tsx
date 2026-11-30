import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { SupabaseClient, Session } from "@supabase/supabase-js";
import { fetchJson, getConfig, type SiteConfig } from "./data";
import type { Tracking } from "./types";

/**
 * État personnel (favoris, statuts, notes, candidatures, entretiens, relances).
 * - toujours enregistré localement (localStorage) : fonctionne hors connexion et sans compte ;
 * - si un compte Supabase est connecté : synchronisé entre appareils (table user_tracking, protégée par RLS).
 */
const LS_KEY = "phdimmuno.tracking.v1";
const LS_SEEN = "phdimmuno.seen.v1";

type Ctx = {
  tracking: Record<string, Tracking>;
  get: (id: string) => Tracking;
  update: (id: string, patch: Partial<Tracking>) => void;
  replaceAll: (data: Record<string, Tracking>) => void;
  config: SiteConfig | null;
  supabase: SupabaseClient | null;
  session: Session | null;
  syncState: "local" | "syncing" | "synced" | "error";
  syncError: string | null;
  syncNow: () => Promise<void>;
  lastSeen: string | null;
  markSeen: () => void;
};

const StoreCtx = createContext<Ctx | null>(null);

function loadLocal(): Record<string, Tracking> {
  try {
    return JSON.parse(localStorage.getItem(LS_KEY) || "{}");
  } catch {
    return {};
  }
}

export function StoreProvider({ children }: { children: ReactNode }) {
  const [tracking, setTracking] = useState<Record<string, Tracking>>(loadLocal);
  const [config, setConfig] = useState<SiteConfig | null>(null);
  const [supabase, setSupabase] = useState<SupabaseClient | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [syncState, setSyncState] = useState<Ctx["syncState"]>("local");
  const [syncError, setSyncError] = useState<string | null>(null);
  const [lastSeen, setLastSeen] = useState<string | null>(() => localStorage.getItem(LS_SEEN));
  const dirty = useRef<Set<string>>(new Set());
  const timer = useRef<number | null>(null);

  useEffect(() => {
    getConfig().then(async (c) => {
      setConfig(c);
      if (c.supabaseUrl && c.supabaseAnonKey) {
        const { createClient } = await import("@supabase/supabase-js");
        const sb = createClient(c.supabaseUrl, c.supabaseAnonKey, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } });
        setSupabase(sb);
        sb.auth.getSession().then(({ data }) => setSession(data.session));
        sb.auth.onAuthStateChange((_e, s) => setSession(s));
      }
    });
  }, []);

  useEffect(() => {
    localStorage.setItem(LS_KEY, JSON.stringify(tracking));
  }, [tracking]);

  const pull = useCallback(async () => {
    if (!supabase || !session) return;
    setSyncState("syncing");
    const { data, error } = await supabase.from("user_tracking").select("item_id,data,updated_at");
    if (error) {
      setSyncState("error");
      setSyncError(error.message);
      return;
    }
    setTracking((local) => {
      const merged = { ...local };
      const toPush: string[] = [];
      const remoteIds = new Set<string>();
      for (const row of data || []) {
        remoteIds.add(row.item_id);
        const l = local[row.item_id];
        if (!l || (l.updated_at || "") < (row.updated_at || "")) merged[row.item_id] = { ...(row.data as Tracking), updated_at: row.updated_at };
        else if ((l.updated_at || "") > (row.updated_at || "")) toPush.push(row.item_id);
      }
      for (const id of Object.keys(local)) if (!remoteIds.has(id)) toPush.push(id);
      toPush.forEach((id) => dirty.current.add(id));
      return merged;
    });
    setSyncState("synced");
    setSyncError(null);
  }, [supabase, session]);

  const push = useCallback(async () => {
    if (!supabase || !session || dirty.current.size === 0) return;
    const ids = [...dirty.current];
    dirty.current.clear();
    const rows = ids.map((id) => ({
      user_id: session.user.id,
      item_id: id,
      data: tracking[id] || {},
      updated_at: tracking[id]?.updated_at || new Date().toISOString(),
    }));
    setSyncState("syncing");
    const { error } = await supabase.from("user_tracking").upsert(rows, { onConflict: "user_id,item_id" });
    if (error) {
      ids.forEach((i) => dirty.current.add(i));
      setSyncState("error");
      setSyncError(error.message);
    } else {
      setSyncState("synced");
      setSyncError(null);
    }
  }, [supabase, session, tracking]);

  useEffect(() => {
    if (session) pull();
    else setSyncState("local");
  }, [session, pull]);

  useEffect(() => {
    if (!session) return;
    const onFocus = () => pull();
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [session, pull]);

  useEffect(() => {
    if (!session || dirty.current.size === 0) return;
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => push(), 800);
  }, [tracking, session, push]);

  // Offres de doctorat supprimées lors du passage au périmètre « emplois postdoctoraux » : leurs suivis/favoris
  // sont effacés (localement et dans le compte). Les autres données personnelles ne sont jamais touchées.
  const [purged, setPurged] = useState<Set<string> | null>(null);
  useEffect(() => {
    Promise.all(["ch", "fr"].map((cc) => fetchJson<string[]>(`data/${cc}/purged.json`).catch(() => [] as string[])))
      .then((lists) => setPurged(new Set(lists.flat())));
  }, []);
  useEffect(() => {
    if (!purged || purged.size === 0) return;
    if (!Object.keys(tracking).some((id) => purged.has(id))) return;
    setTracking((t) => {
      const n = { ...t };
      for (const id of Object.keys(n)) if (purged.has(id)) { delete n[id]; dirty.current.delete(id); }
      return n;
    });
  }, [purged, tracking]);
  const purgedRemote = useRef<string | null>(null);
  useEffect(() => {
    if (!purged || purged.size === 0 || !supabase || !session || purgedRemote.current === session.user.id) return;
    purgedRemote.current = session.user.id;
    supabase.from("user_tracking").delete().in("item_id", [...purged]).then(() => undefined);
  }, [purged, supabase, session]);

  const update = useCallback((id: string, patch: Partial<Tracking>) => {
    setTracking((t) => {
      const next = { ...(t[id] || {}), ...patch, updated_at: new Date().toISOString() };
      dirty.current.add(id);
      return { ...t, [id]: next };
    });
  }, []);

  const replaceAll = useCallback((data: Record<string, Tracking>) => {
    Object.keys(data).forEach((k) => dirty.current.add(k));
    setTracking(data);
  }, []);

  const value = useMemo<Ctx>(
    () => ({
      tracking,
      get: (id) => tracking[id] || {},
      update,
      replaceAll,
      config,
      supabase,
      session,
      syncState,
      syncError,
      syncNow: async () => {
        await pull();
        await push();
      },
      lastSeen,
      markSeen: () => {
        const n = new Date().toISOString();
        localStorage.setItem(LS_SEEN, n);
        setLastSeen(n);
      },
    }),
    [tracking, update, replaceAll, config, supabase, session, syncState, syncError, pull, push, lastSeen],
  );
  return <StoreCtx.Provider value={value}>{children}</StoreCtx.Provider>;
}

export function useStore() {
  const c = useContext(StoreCtx);
  if (!c) throw new Error("StoreProvider manquant");
  return c;
}

export const APP_STATUSES = [
  "aucun",
  "intéressante",
  "à préparer",
  "contact sollicité",
  "candidature envoyée",
  "entretien",
  "réponse positive",
  "refus",
  "abandon",
] as const;

/** Une candidature nécessite une relance si envoyée / contact sollicité depuis ≥ 14 j sans réponse, ou date de relance atteinte. */
export function needsFollowup(t: Tracking): boolean {
  const today = new Date().toISOString().slice(0, 10);
  if (t.followup_at && t.followup_at <= today && !t.response) return true;
  const ref = t.applied_at || t.contacted_at;
  if (!ref || t.response) return false;
  if (!["candidature envoyée", "contact sollicité"].includes(t.status || "")) return false;
  return (Date.now() - new Date(ref).getTime()) / 86400000 >= 14;
}
