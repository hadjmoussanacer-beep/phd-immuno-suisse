import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { Layout } from "./components/Layout";
import { clearDataCache, fetchJson } from "./lib/data";
import { localNotify } from "./lib/push";
import { useRoute } from "./lib/router";
import type { Meta, Offer } from "./lib/types";
import Dashboard from "./pages/Dashboard";
import Catalogue from "./pages/Catalogue";
import OfferPage from "./pages/OfferPage";
import News from "./pages/News";
import { LabPage, LabsPage } from "./pages/Labs";
import Applications from "./pages/Applications";
import Sources from "./pages/Sources";
import Settings from "./pages/Settings";
import Method from "./pages/Method";

const MapPage = lazy(() => import("./pages/MapPage"));
const SEEN_IDS = "phdimmuno.knownIds.v1";

export default function App() {
  const route = useRoute();
  const [version, setVersion] = useState(0);
  const refreshed = useCallback(() => { clearDataCache(); setVersion((v) => v + 1); }, []);

  // Rafraîchit les données toutes les 10 minutes si l'onglet est visible ; notifie les nouvelles offres.
  useEffect(() => {
    let lastGen = "";
    const tick = async () => {
      if (document.visibilityState !== "visible") return;
      try {
        const m = await fetchJson<Meta>("data/meta.json", true);
        if (lastGen && m.generated !== lastGen) refreshed();
        lastGen = m.generated;
        const offers = await fetchJson<Offer[]>("data/offers.json", true);
        const known = new Set<string>(JSON.parse(localStorage.getItem(SEEN_IDS) || "[]"));
        const fresh = offers.filter((o) => !known.has(o.id) && o.status === "active");
        if (known.size && fresh.length) localNotify(fresh.length === 1 ? `Nouvelle offre : ${fresh[0].title}` : `${fresh.length} nouvelles offres de doctorat`, fresh.map((o) => o.institution).slice(0, 3).join(" · "), fresh.length === 1 ? `#/offre/${fresh[0].id}` : "#/nouveautes");
        localStorage.setItem(SEEN_IDS, JSON.stringify(offers.map((o) => o.id)));
      } catch { /* hors ligne */ }
    };
    tick();
    const t = window.setInterval(tick, 10 * 60 * 1000);
    document.addEventListener("visibilitychange", tick);
    return () => { window.clearInterval(t); document.removeEventListener("visibilitychange", tick); };
  }, [refreshed]);

  useEffect(() => { window.scrollTo(0, 0); }, [route.path]);

  const [p0, p1] = route.parts;
  let page;
  if (!p0) page = <Dashboard version={version} />;
  else if (p0 === "offres") page = <Catalogue key={route.query.toString()} route={route} version={version} />;
  else if (p0 === "offre" && p1) page = <OfferPage id={p1} version={version} />;
  else if (p0 === "nouveautes") page = <News version={version} />;
  else if (p0 === "carte") page = <Suspense fallback={<p className="muted">Chargement de la carte…</p>}><MapPage version={version} /></Suspense>;
  else if (p0 === "laboratoires") page = <LabsPage version={version} />;
  else if (p0 === "laboratoire" && p1) page = <LabPage id={p1} version={version} />;
  else if (p0 === "candidatures") page = <Applications version={version} />;
  else if (p0 === "sources") page = <Sources version={version} onRefreshed={refreshed} />;
  else if (p0 === "parametres") page = <Settings />;
  else if (p0 === "methode") page = <Method />;
  else page = <div className="card p-6">Page introuvable. <a className="underline" href="#/">Accueil</a></div>;

  return <Layout path={route.path} onRefreshed={refreshed} version={version}>{page}</Layout>;
}
