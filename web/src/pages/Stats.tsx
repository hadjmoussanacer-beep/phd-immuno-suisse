import { Flag } from "../components/Flag";
import { useMemo } from "react";
import { useLabs, useMeta, useOffers } from "../lib/data";
import { COUNTRY, type CC } from "../lib/country";
import { go } from "../lib/router";
import { BarList, Section } from "../components/ui";

function count<T>(arr: T[], key: (x: T) => string | string[] | null | undefined) {
  const m = new Map<string, number>();
  for (const x of arr) {
    const k = key(x);
    for (const v of Array.isArray(k) ? k : [k]) if (v) m.set(v, (m.get(v) || 0) + 1);
  }
  return [...m.entries()].map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value);
}

export default function Stats({ cc, version }: { cc: CC; version: number }) {
  const C = COUNTRY[cc];
  const { data: offers } = useOffers(cc, version);
  const { data: labs } = useLabs(cc, version);
  const { data: meta } = useMeta(cc, version);
  const live = useMemo(() => (offers || []).filter((o) => o.category !== "archivee"), [offers]);
  const geo = (x: { region?: string | null; canton_name?: string | null }) => (cc === "fr" ? x.region : x.canton_name) || null;
  if (!offers || !meta) return <p className="muted">Chargement…</p>;
  const filt = (k: string, v: string) => go(`/${cc}/offres?${k}=${encodeURIComponent(v)}`);
  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Statistiques – {C.name}</h1>
      <p className="text-sm muted">{live.length} opportunités actives · {meta.counts.labs} laboratoires · {meta.counts.contacts_verified_offers + meta.counts.contacts_verified_labs} adresses professionnelles vérifiées · {meta.counts.directors} responsables / directeurs identifiés.</p>
      <div className="grid lg:grid-cols-2 gap-4">
        <Section title={`Offres par ${C.geoLabel.toLowerCase()}`}><BarList items={count(live, geo)} onPick={(l) => filt("geo", l)} /></Section>
        <Section title="Offres par domaine scientifique"><BarList items={count(live, (o) => o.domains)} onPick={(l) => filt("domaine", l)} max={10} /></Section>
        <Section title="Offres par établissement"><BarList items={count(live, (o) => o.institution)} onPick={(l) => filt("etab", l)} max={12} /></Section>
        <Section title="Offres par laboratoire"><BarList items={count(live, (o) => o.lab)} max={12} /></Section>
        {cc === "fr" && <Section title="Offres par type de financement"><BarList items={count(live, (o) => (o.funding_types || []).length ? o.funding_types : ["Non précisé"])} /></Section>}
        {cc === "fr" && <Section title="Offres par département"><BarList items={count(live, (o) => o.department)} max={12} /></Section>}
        <Section title={`Laboratoires par ${C.geoLabel.toLowerCase()}`}><BarList items={count(labs || [], (l) => geo(l) || l.city)} /></Section>
        <Section title="Laboratoires par établissement"><BarList items={count(labs || [], (l) => l.institution)} max={12} /></Section>
      </div>
    </div>
  );
}
