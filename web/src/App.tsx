import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { Layout } from "./components/Layout";
import { clearDataCache, fetchJson } from "./lib/data";
import { localNotify } from "./lib/push";
import { go, useRoute } from "./lib/router";
import { COUNTRIES, COUNTRY, isCC, rememberCountry, type CC } from "./lib/country";
import type { Meta, Offer } from "./lib/types";
import Home from "./pages/Home";
import Dashboard from "./pages/Dashboard";
import Catalogue from "./pages/Catalogue";
import OfferPage from "./pages/OfferPage";
import News from "./pages/News";
import { LabPage, LabsPage } from "./pages/Labs";
import Applications from "./pages/Applications";
import Sources from "./pages/Sources";
import Settings from "./pages/Settings";
import Method from "./pages/Method";
import Stats from "./pages/Stats";

const MapPage = lazy(() => import("./pages/MapPage"));
const SEEN_IDS = "phdimmuno.knownIds.v2";
// anciens liens (première version, espace unique) -> espace Suisse
const LEGACY = ["offres", "offre", "nouveautes", "carte", "laboratoires", "laboratoire", "candidatures", "sources"];

export default function App() {
  const route = useRoute();
  const [version, setVersion] = useState(0);
  const refreshed = useCallback(() => { clearDataCache(); setVersion((v) => v + 1); }, []);
  const [p0, p1, p2] = route.parts;

  useEffect(() => {
    if (p0 && LEGACY.includes(p0)) go(`/ch${route.path}${route.query.toString() ? "?" + route.query.toString() : ""}`);
  }, [p0, route.path, route.query]);
  const cc: CC | null = isCC(p0) ? p0 : null;
  if (cc) rememberCountry(cc); // mémorisation immédiate du dernier espace consulté (idempotente)
  useEffect(() => { if (cc) rememberCountry(cc); }, [cc]);
  useEffect(() => { window.scrollTo(0, 0); }, [route.path]);
  useEffect(() => { document.title = cc ? `${COUNTRY[cc].flag} ${COUNTRY[cc].long} – Postdoc Immuno Europe` : "Postdoc Immuno Europe – emplois postdoctoraux en immunologie"; }, [cc]);

  // Rafraîchit les données toutes les 10 min (onglet visible) ; notification locale des nouvelles offres, par pays.
  useEffect(() => {
    const last: Record<string, string> = {};
    const tick = async () => {
      if (document.visibilityState !== "visible") return;
      for (const c of COUNTRIES) {
        try {
          const m = await fetchJson<Meta>(`data/${c}/meta.json`, true);
          if (last[c] && m.generated !== last[c]) refreshed();
          last[c] = m.generated;
          const offers = await fetchJson<Offer[]>(`data/${c}/offers.json`, true);
          const key = `${SEEN_IDS}.${c}`;
          const known = new Set<string>(JSON.parse(localStorage.getItem(key) || "[]"));
          const fresh = offers.filter((o) => !known.has(o.id) && (o.category === "ouverte" || o.category === "scientifique"));
          if (known.size && fresh.length)
            localNotify(`${COUNTRY[c].flag} ${fresh.length === 1 ? `Nouvelle offre : ${fresh[0].title}` : `${fresh.length} nouvelles offres (${COUNTRY[c].name})`}`,
              fresh.map((o) => o.institution).slice(0, 3).join(" · "), fresh.length === 1 ? `#/${c}/offre/${fresh[0].id}` : `#/${c}/nouveautes`);
          localStorage.setItem(key, JSON.stringify(offers.map((o) => o.id)));
        } catch { /* hors ligne */ }
      }
    };
    tick();
    const t = window.setInterval(tick, 10 * 60 * 1000);
    document.addEventListener("visibilitychange", tick);
    return () => { window.clearInterval(t); document.removeEventListener("visibilitychange", tick); };
  }, [refreshed]);

  let page;
  if (!p0) page = <Home version={version} />;
  else if (p0 === "parametres") page = <Settings />;
  else if (p0 === "methode") page = <Method />;
  else if (cc) {
    if (!p1) page = <Dashboard cc={cc} version={version} />;
    else if (p1 === "offres") page = <Catalogue key={cc + route.query.toString()} cc={cc} route={route} version={version} />;
    else if (p1 === "offre" && p2) page = <OfferPage key={cc + p2} cc={cc} id={p2} version={version} />;
    else if (p1 === "nouveautes") page = <News cc={cc} version={version} />;
    else if (p1 === "carte") page = <Suspense fallback={<p className="muted">Chargement de la carte…</p>}><MapPage key={cc} cc={cc} version={version} /></Suspense>;
    else if (p1 === "laboratoires") page = <LabsPage key={cc} cc={cc} version={version} />;
    else if (p1 === "laboratoire" && p2) page = <LabPage cc={cc} id={p2} version={version} />;
    else if (p1 === "candidatures") page = <Applications cc={cc} version={version} />;
    else if (p1 === "statistiques") page = <Stats cc={cc} version={version} />;
    else if (p1 === "sources") page = <Sources cc={cc} version={version} onRefreshed={refreshed} />;
  } else if (LEGACY.includes(p0)) page = <p className="muted">Redirection…</p>;
  if (!page) page = <div className="card p-6">Page introuvable. <a className="underline" href="#/">Accueil</a></div>;

  return <Layout cc={cc} path={route.path} onRefreshed={refreshed} version={version}>{page}</Layout>;
}
