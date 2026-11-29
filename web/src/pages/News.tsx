import { Flag } from "../components/Flag";
import { useMemo, useState } from "react";
import { useOffers } from "../lib/data";
import { OfferCard } from "../components/OfferCard";
import { Empty, Tabs } from "../components/ui";
import { COUNTRY, type CC } from "../lib/country";

export default function News({ cc, version }: { cc: CC; version: number }) {
  const { data: offers } = useOffers(cc, version);
  const [win, setWin] = useState<"1" | "7" | "30">("7");
  const by = useMemo(() => {
    const now = Date.now();
    const within = (d: number) => (offers || []).filter((o) => (now - new Date(o.first_seen).getTime()) / 86400000 <= d);
    return { "1": within(1), "7": within(7), "30": within(30) };
  }, [offers]);
  const list = [...by[win]].sort((a, b) => b.first_seen.localeCompare(a.first_seen) || b.score.total - a.score.total);
  return (
    <div className="grid gap-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Nouveautés – {COUNTRY[cc].name}</h1>
        <p className="text-sm muted">Offres détectées par la veille automatique (date de première détection). Le badge « Nouvelle offre » reste affiché 7 jours.</p>
      </div>
      <Tabs value={win} onChange={setWin} items={[{ v: "1", label: "24 heures", count: by["1"].length }, { v: "7", label: "7 jours", count: by["7"].length }, { v: "30", label: "30 jours", count: by["30"].length }]} />
      {offers && list.length === 0 && <Empty title="Aucune nouvelle offre sur cette période">La collecte tourne toutes les heures ; vous serez notifié dès qu'une offre apparaît.</Empty>}
      <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">{list.map((o) => <OfferCard key={o.id} o={o} />)}</div>
    </div>
  );
}
