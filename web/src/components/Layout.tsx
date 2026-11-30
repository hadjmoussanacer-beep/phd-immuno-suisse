import { Flag } from "./Flag";
import { useEffect, useState, type ReactNode } from "react";
import { clearDataCache, useMeta, useNotices } from "../lib/data";
import { ago, cls, fmtDate } from "../lib/format";
import { useStore } from "../lib/store";
import { COUNTRY, COUNTRIES, rememberCountry, type CC } from "../lib/country";
import { Icon } from "./ui";

/** Navigation identique dans les deux espaces pays (préfixe /ch ou /fr). */
const NAV = [
  { to: "", label: "Tableau de bord", short: "Accueil", icon: "home" },
  { to: "/offres", label: "Emplois postdoctoraux", short: "Emplois", icon: "list" },
  { to: "/nouveautes", label: "Nouveautés", short: "Nouveau", icon: "spark" },
  { to: "/laboratoires", label: "Laboratoires", short: "Labos", icon: "flask" },
  { to: "/carte", label: "Carte", short: "Carte", icon: "map" },
  { to: "/candidatures", label: "Mes candidatures", short: "Suivi", icon: "briefcase" },
  { to: "/statistiques", label: "Statistiques", short: "Stats", icon: "grid" },
  { to: "/sources", label: "Sources & collecte", short: "Sources", icon: "server" },
];
const GLOBAL_NAV = [
  { to: "/parametres", label: "Compte & alertes", icon: "settings" },
  { to: "/methode", label: "Méthode & score", icon: "info" },
];
const MOBILE = ["", "/offres", "/nouveautes", "/candidatures"];

export function useTheme() {
  const [theme, setTheme] = useState<string>(() => localStorage.getItem("phdimmuno.theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("phdimmuno.theme", theme);
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#0d1418" : "#0f3d4c");
  }, [theme]);
  return [theme, setTheme] as const;
}

export function RefreshButton({ onDone, compact }: { onDone: () => void; compact?: boolean }) {
  const { config, supabase, session } = useStore();
  const [state, set] = useState<"idle" | "running" | "done" | "error">("idle");
  const [msg, setMsg] = useState("");
  async function run() {
    setMsg("");
    if (!config) return;
    if (config.mode === "online") {
      if (!supabase || !session) {
        setMsg("Connectez-vous (Compte & alertes) pour lancer une collecte. La collecte automatique tourne de toute façon chaque heure.");
        set("error");
        return;
      }
      set("running");
      try {
        const { data, error } = await supabase.from("refresh_requests").insert({}).select("status").single();
        if (error) throw new Error(error.message);
        if (data?.status === "non configuré") throw new Error("jeton GitHub absent du Vault");
        if (data?.status !== "envoyée") {
          setMsg(`Demande ${data?.status || "non traitée"}. La collecte automatique horaire continue.`);
          set(data?.status?.startsWith("ignorée") ? "done" : "error");
          return;
        }
        setMsg("Collecte lancée (≈ 10 min) ; le site se mettra à jour automatiquement.");
        set("done");
        window.setTimeout(onDone, 10 * 60 * 1000);
      } catch {
        if (config.githubRepo) window.open(`https://github.com/${config.githubRepo}/actions/workflows/collecte.yml`, "_blank");
        setMsg("Déclenchement direct indisponible : la page GitHub Actions s'ouvre (bouton « Run workflow »).");
        set("error");
      }
      return;
    }
    set("running");
    try {
      const r = await fetch(config.refreshEndpoint || "/api/refresh", { method: "POST" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      for (let i = 0; i < 240; i++) {
        await new Promise((res) => setTimeout(res, 5000));
        const s = await fetch("/api/status").then((x) => x.json()).catch(() => ({ running: false }));
        if (!s.running) break;
      }
      clearDataCache();
      onDone();
      set("done");
      setMsg("Actualisation terminée.");
    } catch {
      set("error");
      setMsg("Le serveur local de collecte ne répond pas (lancer « Lancer_PhD_Immuno.bat »).");
    }
  }
  return (
    <div className="flex items-center gap-2">
      <button className={cls("btn btn-primary", compact && "btn-sm")} onClick={run} disabled={state === "running"} title="Lancer une nouvelle recherche dans toutes les sources">
        <Icon name="refresh" size={16} className={state === "running" ? "animate-spin" : ""} />
        {!compact && (state === "running" ? "Actualisation…" : "Actualiser")}
      </button>
      {msg && !compact && <span className={cls("text-xs max-w-[260px]", state === "error" ? "text-[var(--color-warn)]" : "muted")}>{msg}</span>}
    </div>
  );
}

export function CountrySwitch({ cc, path }: { cc: CC | null; path: string }) {
  // conserve la page en cours en changeant de pays (ex. /ch/offres -> /fr/offres)
  const rest = cc ? path.replace(/^\/(ch|fr)/, "").replace(/\/(offre|laboratoire)\/.*/, "") : "";
  return (
    <div className="inline-flex rounded-full border hair p-0.5 bg-[var(--card)] flex-none" role="tablist" aria-label="Choisir le pays">
      {COUNTRIES.map((c) => (
        <a key={c} href={`#/${c}${rest}`} role="tab" aria-selected={cc === c} onClick={() => rememberCountry(c)}
          className={cls("px-2.5 sm:px-3 py-1.5 rounded-full text-sm font-semibold no-underline flex items-center gap-1.5 min-h-[34px]", cc === c ? "text-white" : "muted")}
          style={cc === c ? { background: COUNTRY[c].accent } : undefined}>
          <span aria-hidden><Flag cc={c} /></span><span>{COUNTRY[c].name}</span>
        </a>
      ))}
    </div>
  );
}

export function Layout({ cc, path, children, onRefreshed, version }: { cc: CC | null; path: string; children: ReactNode; onRefreshed: () => void; version: number }) {
  const [theme, setTheme] = useTheme();
  const [menu, setMenu] = useState(false);
  const [bell, setBell] = useState(false);
  const { data: meta } = useMeta(cc || "ch", version);
  const { data: notices } = useNotices(cc, version);
  const { lastSeen, markSeen, session, syncState } = useStore();
  const unread = (notices || []).filter((n) => !lastSeen || n.ts > lastSeen).length;
  const base = cc ? `/${cc}` : "";
  const active = (to: string) => {
    const full = base + to;
    if (to === "") return path === full || path === full + "/";
    return path.startsWith(full) || (to === "/offres" && path.startsWith(base + "/offre/")) || (to === "/laboratoires" && path.startsWith(base + "/laboratoire/"));
  };
  useEffect(() => setMenu(false), [path]);
  const accent = cc ? COUNTRY[cc].accent : "#0f3d4c";
  const navLink = (on: boolean) => cls("flex items-center gap-3 px-3 py-2.5 rounded-lg text-[0.93rem] font-medium no-underline mb-0.5", on ? "text-white" : "muted hover:bg-black/5 dark:hover:bg-white/5");

  return (
    <div className="min-h-full lg:grid lg:grid-cols-[250px_1fr]" style={{ ["--accent" as string]: accent, ["--accent-soft" as string]: cc ? COUNTRY[cc].accentSoft : "#e2f5f1" }}>
      <aside className={cls("fixed inset-y-0 left-0 z-40 w-[270px] lg:w-auto lg:sticky lg:top-0 lg:h-screen bg-[var(--card)] border-r hair flex flex-col transition-transform", menu ? "translate-x-0 shadow-2xl" : "-translate-x-full lg:translate-x-0")}>
        <a href="#/" className="flex items-center gap-2.5 px-5 h-16 border-b hair no-underline text-inherit">
          <img src="./icons/icon.svg" alt="" className="w-8 h-8 rounded-lg" />
          <div className="leading-tight">
            <div className="font-bold tracking-tight">Postdoc Immuno Europe</div>
            <div className="text-[11px] subtle">Emplois postdoctoraux en immunologie</div>
          </div>
        </a>
        {cc && (
          <div className="px-4 pt-4 pb-1">
            <div className="rounded-xl px-3 py-2.5 text-sm font-semibold flex items-center gap-2" style={{ background: "var(--accent-soft)", color: accent }}>
              <span className="text-lg" aria-hidden><Flag cc={cc} /></span> Espace {COUNTRY[cc].name}
            </div>
          </div>
        )}
        <nav className="p-3 flex-1 overflow-y-auto" aria-label="Navigation principale">
          {!cc && <a href="#/" className={navLink(true)} style={{ background: accent }}><Icon name="home" size={18} /> Accueil</a>}
          {cc && NAV.map((n) => (
            <a key={n.to} href={`#${base}${n.to}`} className={navLink(active(n.to))} style={active(n.to) ? { background: accent } : undefined}>
              <Icon name={n.icon} size={18} /> {n.label}
            </a>
          ))}
          <div className="border-t hair my-3" />
          {cc && <a href="#/" className={navLink(false)}><Icon name="home" size={18} /> Choisir un pays</a>}
          {GLOBAL_NAV.map((n) => (
            <a key={n.to} href={`#${n.to}`} className={navLink(path.startsWith(n.to))} style={path.startsWith(n.to) ? { background: accent } : undefined}>
              <Icon name={n.icon} size={18} /> {n.label}
            </a>
          ))}
        </nav>
        <div className="p-4 border-t hair text-xs subtle space-y-1">
          {cc && <div>Dernière actualisation : <b className="muted">{meta?.last_run ? ago(meta.last_run.finished) : "—"}</b></div>}
          <div className="flex items-center gap-1.5"><Icon name="cloud" size={13} /> {session ? (syncState === "error" ? "Synchronisation en erreur" : "Synchronisé (compte)") : "Données sur cet appareil"}</div>
        </div>
      </aside>
      {menu && <div className="fixed inset-0 bg-black/40 z-30 lg:hidden" onClick={() => setMenu(false)} />}

      <div className="min-w-0 flex flex-col min-h-screen">
        <header className="sticky top-0 z-20 bg-[var(--surface)]/95 backdrop-blur border-b hair" style={{ borderTop: `3px solid ${accent}` }}>
          <div className="h-14 sm:h-16 px-2 sm:px-6 flex items-center gap-1.5 sm:gap-2">
            <button className="btn btn-ghost !px-2 lg:hidden" onClick={() => setMenu(true)} aria-label="Ouvrir le menu"><Icon name="menu" size={22} /></button>
            <CountrySwitch cc={cc} path={path} />
            <div className="hidden xl:block text-sm muted ml-3 truncate">{cc && meta?.last_run ? <>Mise à jour {fmtDate(meta.last_run.finished, true)}</> : null}</div>
            <div className="ml-auto flex items-center gap-1">
              <div className="hidden md:block"><RefreshButton onDone={onRefreshed} /></div>
              <div className="md:hidden"><RefreshButton onDone={onRefreshed} compact /></div>
              {cc && (
                <div className="relative">
                  <button className="btn btn-ghost !px-2 relative" onClick={() => setBell(!bell)} aria-label={`Notifications (${unread} non lues)`}>
                    <Icon name="bell" size={20} />
                    {unread > 0 && <span className="absolute top-1 right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[var(--color-bad)] text-white text-[11px] font-bold grid place-items-center">{unread > 99 ? "99+" : unread}</span>}
                  </button>
                  {bell && (
                    <div className="absolute right-0 mt-2 w-[min(92vw,380px)] card shadow-xl max-h-[70vh] overflow-y-auto z-50">
                      <div className="flex items-center justify-between px-4 py-3 border-b hair">
                        <b><Flag cc={cc} /> Notifications {COUNTRY[cc].name}</b>
                        <button className="text-xs underline muted" onClick={() => { markSeen(); setBell(false); }}>Tout marquer comme lu</button>
                      </div>
                      {(notices || []).length === 0 && <p className="p-4 text-sm nd">Aucune notification pour l'instant.</p>}
                      {(notices || []).slice(0, 40).map((n) => (
                        <a key={n.id} href={`#/${cc}/offre/${n.offer_id}`} onClick={() => setBell(false)} className={cls("block px-4 py-3 border-b hair no-underline text-inherit hover:bg-black/5 dark:hover:bg-white/5", (!lastSeen || n.ts > lastSeen) && "bg-[var(--accent-soft)]")}>
                          <div className="flex gap-2 items-start">
                            <Icon name={n.type === "deadline" ? "calendar" : "spark"} size={16} className="mt-0.5 subtle" />
                            <div className="min-w-0">
                              <div className="text-sm font-semibold leading-snug">{n.title}</div>
                              <div className="text-xs muted mt-0.5 line-clamp-2">{n.body}</div>
                              <div className="text-[11px] subtle mt-1">{ago(n.ts)}</div>
                            </div>
                          </div>
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              )}
              <button className="btn btn-ghost !px-2" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label="Changer de thème"><Icon name={theme === "dark" ? "sun" : "moon"} size={19} /></button>
            </div>
          </div>
        </header>
        <main className="flex-1 px-3 sm:px-6 py-4 sm:py-6 pb-24 lg:pb-8 max-w-[1400px] w-full mx-auto">{children}</main>
      </div>

      {cc && (
        <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-[var(--card)] border-t hair safe-bottom" aria-label="Navigation mobile">
          <div className="grid grid-cols-5">
            {NAV.filter((n) => MOBILE.includes(n.to)).map((n) => (
              <a key={n.to} href={`#${base}${n.to}`} className={cls("flex flex-col items-center gap-0.5 py-2 text-[11px] font-semibold no-underline", !active(n.to) && "subtle")}
                style={active(n.to) ? { color: accent } : undefined}>
                <Icon name={n.icon} size={21} /> {n.short}
              </a>
            ))}
            <button className="flex flex-col items-center gap-0.5 py-2 text-[11px] font-semibold subtle" onClick={() => setMenu(true)}>
              <Icon name="menu" size={21} /> Plus
            </button>
          </div>
        </nav>
      )}
    </div>
  );
}
