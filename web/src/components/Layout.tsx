import { useEffect, useState, type ReactNode } from "react";
import { clearDataCache, useMeta, useNotices } from "../lib/data";
import { ago, cls, fmtDate } from "../lib/format";
import { useStore } from "../lib/store";
import { Icon } from "./ui";

const NAV = [
  { to: "/", label: "Tableau de bord", short: "Accueil", icon: "home" },
  { to: "/offres", label: "Catalogue", short: "Offres", icon: "list" },
  { to: "/nouveautes", label: "Nouveautés", short: "Nouveau", icon: "spark" },
  { to: "/carte", label: "Carte", short: "Carte", icon: "map" },
  { to: "/laboratoires", label: "Laboratoires", short: "Labos", icon: "flask" },
  { to: "/candidatures", label: "Mes candidatures", short: "Suivi", icon: "briefcase" },
  { to: "/sources", label: "Sources & collecte", short: "Sources", icon: "server" },
  { to: "/parametres", label: "Compte & alertes", short: "Compte", icon: "settings" },
  { to: "/methode", label: "Méthode & score", short: "Méthode", icon: "info" },
];
const MOBILE = ["/", "/offres", "/nouveautes", "/candidatures"];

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
      // en ligne : déclenche le workflow GitHub Actions via la fonction Supabase « refresh » (utilisateur connecté)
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
        setMsg("Collecte lancée sur GitHub Actions (≈ 5-10 min) ; le site se mettra à jour automatiquement.");
        set("done");
        window.setTimeout(onDone, 9 * 60 * 1000);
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
      // attend la fin (sondage du statut)
      for (let i = 0; i < 180; i++) {
        await new Promise((res) => setTimeout(res, 5000));
        const s = await fetch("/api/status").then((x) => x.json()).catch(() => ({ running: false }));
        if (!s.running) break;
      }
      clearDataCache();
      onDone();
      set("done");
      setMsg("Actualisation terminée.");
    } catch (e) {
      set("error");
      setMsg("Le serveur local de collecte ne répond pas (lancer « Lancer_PhD_Immuno.bat »).");
    }
  }
  return (
    <div className="flex items-center gap-2">
      <button className={cls("btn btn-primary", compact && "btn-sm")} onClick={run} disabled={state === "running"} title="Lancer une nouvelle recherche dans toutes les sources">
        <Icon name="refresh" size={16} className={state === "running" ? "animate-spin" : ""} />
        {!compact && (state === "running" ? "Actualisation…" : "Actualiser maintenant")}
      </button>
      {msg && !compact && <span className={cls("text-xs", state === "error" ? "text-[var(--color-warn)]" : "muted")}>{msg}</span>}
    </div>
  );
}

export function Layout({ path, children, onRefreshed, version }: { path: string; children: ReactNode; onRefreshed: () => void; version: number }) {
  const [theme, setTheme] = useTheme();
  const [menu, setMenu] = useState(false);
  const [bell, setBell] = useState(false);
  const { data: meta } = useMeta(version);
  const { data: notices } = useNotices(version);
  const { lastSeen, markSeen, session, syncState } = useStore();
  const unread = (notices || []).filter((n) => !lastSeen || n.ts > lastSeen).length;
  const active = (to: string) => (to === "/" ? path === "/" : path.startsWith(to) || (to === "/offres" && path.startsWith("/offre")) || (to === "/laboratoires" && path.startsWith("/laboratoire")));
  useEffect(() => setMenu(false), [path]);

  return (
    <div className="min-h-full lg:grid lg:grid-cols-[250px_1fr]">
      {/* barre latérale */}
      <aside className={cls("fixed inset-y-0 left-0 z-40 w-[270px] lg:w-auto lg:sticky lg:top-0 lg:h-screen bg-[var(--card)] border-r hair flex flex-col transition-transform", menu ? "translate-x-0 shadow-2xl" : "-translate-x-full lg:translate-x-0")}>
        <a href="#/" className="flex items-center gap-2.5 px-5 h-16 border-b hair no-underline text-inherit">
          <img src="./icons/icon.svg" alt="" className="w-8 h-8 rounded-lg" />
          <div className="leading-tight">
            <div className="font-bold tracking-tight">PhD Immuno Suisse</div>
            <div className="text-[11px] subtle">Veille des doctorats en immunologie</div>
          </div>
        </a>
        <nav className="p-3 flex-1 overflow-y-auto" aria-label="Navigation principale">
          {NAV.map((n) => (
            <a key={n.to} href={`#${n.to}`} className={cls("flex items-center gap-3 px-3 py-2.5 rounded-lg text-[0.93rem] font-medium no-underline mb-0.5", active(n.to) ? "bg-[var(--color-brand)] text-white" : "muted hover:bg-black/5 dark:hover:bg-white/5")}>
              <Icon name={n.icon} size={18} /> {n.label}
            </a>
          ))}
        </nav>
        <div className="p-4 border-t hair text-xs subtle space-y-1">
          <div>Dernière actualisation : <b className="muted">{meta?.last_run ? ago(meta.last_run.finished) : "—"}</b></div>
          <div>{meta ? `${meta.counts.active} offres actives · ${meta.counts.labs} labos` : ""}</div>
          <div className="flex items-center gap-1.5"><Icon name="cloud" size={13} /> {session ? (syncState === "error" ? "Synchronisation en erreur" : "Synchronisé (compte)") : "Données sur cet appareil"}</div>
        </div>
      </aside>
      {menu && <div className="fixed inset-0 bg-black/40 z-30 lg:hidden" onClick={() => setMenu(false)} />}

      <div className="min-w-0 flex flex-col min-h-screen">
        <header className="sticky top-0 z-20 bg-[var(--surface)]/90 backdrop-blur border-b hair">
          <div className="h-14 sm:h-16 px-3 sm:px-6 flex items-center gap-2">
            <button className="btn btn-ghost !px-2 lg:hidden" onClick={() => setMenu(true)} aria-label="Ouvrir le menu"><Icon name="menu" size={22} /></button>
            <div className="font-semibold truncate lg:hidden">PhD Immuno Suisse</div>
            <div className="hidden lg:block text-sm muted">
              {meta?.last_run ? <>Mise à jour {fmtDate(meta.last_run.finished, true)} · actualisation automatique toutes les heures</> : "Chargement…"}
            </div>
            <div className="ml-auto flex items-center gap-1.5">
              <div className="hidden sm:block"><RefreshButton onDone={onRefreshed} /></div>
              <div className="sm:hidden"><RefreshButton onDone={onRefreshed} compact /></div>
              <div className="relative">
                <button className="btn btn-ghost !px-2 relative" onClick={() => setBell(!bell)} aria-label={`Notifications (${unread} non lues)`}>
                  <Icon name="bell" size={20} />
                  {unread > 0 && <span className="absolute top-1 right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[var(--color-bad)] text-white text-[11px] font-bold grid place-items-center">{unread > 99 ? "99+" : unread}</span>}
                </button>
                {bell && (
                  <div className="absolute right-0 mt-2 w-[min(92vw,380px)] card shadow-xl max-h-[70vh] overflow-y-auto z-50">
                    <div className="flex items-center justify-between px-4 py-3 border-b hair">
                      <b>Notifications</b>
                      <button className="text-xs underline muted" onClick={() => { markSeen(); setBell(false); }}>Tout marquer comme lu</button>
                    </div>
                    {(notices || []).length === 0 && <p className="p-4 text-sm nd">Aucune notification pour l'instant.</p>}
                    {(notices || []).slice(0, 40).map((n) => (
                      <a key={n.id} href={`#/offre/${n.offer_id}`} onClick={() => setBell(false)} className={cls("block px-4 py-3 border-b hair no-underline text-inherit hover:bg-black/5 dark:hover:bg-white/5", (!lastSeen || n.ts > lastSeen) && "bg-[var(--color-accent-soft)]/50")}>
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
              <button className="btn btn-ghost !px-2" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label="Changer de thème"><Icon name={theme === "dark" ? "sun" : "moon"} size={19} /></button>
            </div>
          </div>
        </header>
        <main className="flex-1 px-3 sm:px-6 py-4 sm:py-6 pb-24 lg:pb-8 max-w-[1400px] w-full mx-auto">{children}</main>
      </div>

      {/* navigation mobile */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-[var(--card)] border-t hair safe-bottom" aria-label="Navigation mobile">
        <div className="grid grid-cols-5">
          {NAV.filter((n) => MOBILE.includes(n.to)).map((n) => (
            <a key={n.to} href={`#${n.to}`} className={cls("flex flex-col items-center gap-0.5 py-2 text-[11px] font-semibold no-underline", active(n.to) ? "text-[var(--color-brand-2)] dark:text-sky-300" : "subtle")}>
              <Icon name={n.icon} size={21} /> {n.short}
            </a>
          ))}
          <button className="flex flex-col items-center gap-0.5 py-2 text-[11px] font-semibold subtle" onClick={() => setMenu(true)}>
            <Icon name="menu" size={21} /> Plus
          </button>
        </div>
      </nav>
    </div>
  );
}
