import { Flag } from "../components/Flag";
import { useEffect, useState } from "react";
import { useStore } from "../lib/store";
import { currentPush, pushSupport, subscribePush, unsubscribePush } from "../lib/push";
import { Icon, Section } from "../components/ui";
import { COUNTRY, COUNTRIES, GEO_LIST, type CC } from "../lib/country";

type BIPEvent = Event & { prompt: () => Promise<void> };
let deferred: BIPEvent | null = null;
window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferred = e as BIPEvent; });

export default function Settings() {
  const { supabase, session, config, syncState, syncError, syncNow, get, update } = useStore();
  const prefs = get("__prefs__");
  const countries = prefs.countries || ["ch", "fr"];
  const setPrefs = (p: Parameters<typeof update>[1]) => update("__prefs__", { ...p, kind: "prefs" });
  const toggleRegion = (cc: CC, r: string) => { const cur = prefs.regions?.[cc] || []; setPrefs({ regions: { ...(prefs.regions || {}), [cc]: cur.includes(r) ? cur.filter((x) => x !== r) : [...cur, r] } }); };
  const [email, setEmail] = useState("");
  const [pwd, setPwd] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [pushOn, setPushOn] = useState(false);
  const [minScore, setMinScore] = useState(50);
  const sup = pushSupport();
  useEffect(() => { currentPush().then(setPushOn); }, []);

  async function auth(kind: "in" | "up" | "magic") {
    if (!supabase) return;
    setBusy(true); setMsg(null);
    try {
      if (kind === "magic") {
        const { error } = await supabase.auth.signInWithOtp({ email, options: { emailRedirectTo: window.location.origin + window.location.pathname } });
        if (error) throw error;
        setMsg({ ok: true, t: "Lien de connexion envoyé : ouvrez l'e-mail sur cet appareil." });
      } else if (kind === "up") {
        const { error } = await supabase.auth.signUp({ email, password: pwd, options: { emailRedirectTo: window.location.origin + window.location.pathname } });
        if (error) throw error;
        setMsg({ ok: true, t: "Compte créé. Confirmez l'adresse via l'e-mail reçu, puis connectez-vous." });
      } else {
        const { error } = await supabase.auth.signInWithPassword({ email, password: pwd });
        if (error) throw error;
        setMsg({ ok: true, t: "Connecté : vos favoris et candidatures sont synchronisés." });
      }
    } catch (e) {
      setMsg({ ok: false, t: (e as Error).message });
    } finally { setBusy(false); }
  }

  async function togglePush() {
    setMsg(null);
    try {
      if (pushOn) { await unsubscribePush(supabase); setPushOn(false); return; }
      if (!supabase || !session || !config?.vapidPublicKey) throw new Error("Connectez-vous d'abord (les abonnements push sont liés à votre compte).");
      await subscribePush(supabase, session, config.vapidPublicKey, minScore);
      setPrefs({ min_score: minScore });
      setPushOn(true);
      setMsg({ ok: true, t: "Notifications push activées sur cet appareil." });
    } catch (e) { setMsg({ ok: false, t: (e as Error).message }); }
  }

  return (
    <div className="grid gap-4 max-w-3xl">
      <h1 className="text-2xl font-bold tracking-tight">Compte, synchronisation & alertes</h1>
      {msg && <div className={"card p-3 text-sm " + (msg.ok ? "!border-[var(--color-good)]" : "!border-[var(--color-bad)]")}>{msg.t}</div>}

      <Section title="Compte et synchronisation entre appareils">
        {!supabase ? (
          <p className="text-sm muted">La synchronisation en ligne n'est pas configurée sur cette installation (mode local) : vos données restent sur cet appareil. Utilisez « Sauvegarde / Importer » dans <a className="underline" href="#/candidatures">Mes candidatures</a> pour les transférer, ou configurez Supabase (voir la documentation).</p>
        ) : session ? (
          <div className="grid gap-3 text-sm">
            <p>Connecté en tant que <b>{session.user.email}</b>. État : <b>{syncState === "synced" ? "synchronisé" : syncState === "syncing" ? "synchronisation…" : syncState === "error" ? `erreur (${syncError})` : "local"}</b></p>
            <div className="flex gap-2"><button className="btn btn-sm" onClick={syncNow}><Icon name="refresh" size={15} /> Synchroniser maintenant</button><button className="btn btn-sm" onClick={() => supabase.auth.signOut()}>Se déconnecter</button></div>
            <p className="text-xs subtle">Vos données (favoris, notes, candidatures) sont stockées dans une base protégée : chaque utilisateur n'accède qu'à ses propres lignes (Row Level Security). Connexion chiffrée HTTPS.</p>
          </div>
        ) : (
          <form className="grid gap-3" onSubmit={(e) => { e.preventDefault(); auth("in"); }}>
            <input className="field" type="email" autoComplete="email" required placeholder="Adresse e-mail" value={email} onChange={(e) => setEmail(e.target.value)} />
            <input className="field" type="password" autoComplete="current-password" placeholder="Mot de passe (8 caractères min.)" value={pwd} onChange={(e) => setPwd(e.target.value)} />
            <div className="flex flex-wrap gap-2">
              <button className="btn btn-primary" disabled={busy || !email || pwd.length < 8} type="submit">Se connecter</button>
              <button className="btn" type="button" disabled={busy || !email || pwd.length < 8} onClick={() => auth("up")}>Créer mon compte</button>
              <button className="btn" type="button" disabled={busy || !email} onClick={() => auth("magic")}>Recevoir un lien de connexion</button>
            </div>
          </form>
        )}
      </Section>

      <Section title="Alertes par pays">
        <div className="grid gap-4 text-sm">
          <p className="muted">Choisissez les pays et, si vous le souhaitez, les régions (France) ou cantons (Suisse) pour lesquels vous voulez être alerté. Sans sélection de région, tout le pays est suivi.</p>
          {COUNTRIES.map((cc) => (
            <div key={cc} className="rounded-xl border hair p-3 grid gap-2" style={{ borderLeft: `4px solid ${COUNTRY[cc].accent}` }}>
              <label className="flex items-center gap-2 font-semibold"><input type="checkbox" className="w-4 h-4" checked={countries.includes(cc)} onChange={(e) => setPrefs({ countries: e.target.checked ? [...new Set([...countries, cc])] : countries.filter((x) => x !== cc) })} /> <Flag cc={cc} /> Alertes {COUNTRY[cc].name}</label>
              {countries.includes(cc) && (
                <details>
                  <summary className="cursor-pointer muted">{cc === "fr" ? "Régions" : "Cantons"} favoris ({(prefs.regions?.[cc] || []).length || "tout le pays"})</summary>
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {GEO_LIST[cc].map((r) => { const on = (prefs.regions?.[cc] || []).includes(r); return (
                      <button key={r} className="chip !py-1" style={on ? { background: COUNTRY[cc].accent, color: "#fff", borderColor: "transparent" } : undefined} onClick={() => toggleRegion(cc, r)} aria-pressed={on}>{r}</button>
                    ); })}
                  </div>
                </details>
              )}
            </div>
          ))}
          <p className="text-xs subtle">{session ? "Préférences synchronisées avec votre compte et appliquées aux notifications push." : "Connectez-vous pour appliquer ces préférences aux notifications push sur tous vos appareils."}</p>
        </div>
      </Section>

      <Section title="Notifications push (nouvelles offres pertinentes, dates limites proches)">
        <div className="grid gap-3 text-sm">
          {!sup.ok ? <p className="text-[var(--color-warn)]">{sup.reason}</p> : !config?.vapidPublicKey ? (
            <p className="muted">Les notifications push nécessitent la version en ligne (serveur d'envoi GitHub Actions + clés VAPID). En local, une notification Windows s'affiche à chaque nouvelle offre détectée.</p>
          ) : (
            <>
              <label className="flex items-center gap-3">Score minimal pour être alerté :
                <input type="range" min={0} max={90} step={5} value={minScore} onChange={(e) => setMinScore(+e.target.value)} /> <b className="tabular-nums">{minScore}</b>
              </label>
              <div><button className={"btn " + (pushOn ? "" : "btn-primary")} onClick={togglePush}><Icon name="bell" size={16} /> {pushOn ? "Désactiver sur cet appareil" : "Activer sur cet appareil"}</button></div>
            </>
          )}
          <p className="text-xs subtle">Les alertes de dates limites (J-7 et J-2) sont toujours envoyées. Une alerte e-mail quotidienne peut aussi être configurée côté serveur (voir la documentation, section « Alertes e-mail »).</p>
        </div>
      </Section>

      <Section title="Installer l'application (PWA)">
        <div className="grid gap-2 text-sm">
          {deferred ? <div><button className="btn btn-primary" onClick={() => deferred?.prompt()}><Icon name="download" size={16} /> Installer sur cet appareil</button></div> : null}
          <ul className="list-disc pl-5 muted grid gap-1">
            <li><b>Android / Chrome / Edge</b> : menu ⋮ → « Installer l'application » (ou bouton ci-dessus).</li>
            <li><b>iPhone / iPad (Safari)</b> : bouton Partager → « Sur l'écran d'accueil ». Les notifications push fonctionnent ensuite depuis l'icône (iOS 16.4+).</li>
            <li><b>Ordinateur</b> : icône d'installation dans la barre d'adresse de Chrome / Edge.</li>
          </ul>
          <p className="text-xs subtle">Hors connexion, les dernières annonces consultées et la liste des offres restent disponibles.</p>
        </div>
      </Section>
    </div>
  );
}
