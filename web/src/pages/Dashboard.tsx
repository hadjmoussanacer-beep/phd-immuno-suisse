import { useMemo } from "react";
import { useLabs, useMeta, useOffers } from "../lib/data";
import { ago, daysUntil, fmtDate, fmtShort } from "../lib/format";
import { needsFollowup, useStore } from "../lib/store";
import { BarList, DeadlineChip, Icon, ScoreBadge, Section } from "../components/ui";
import { OfferCard } from "../components/OfferCard";
import { go } from "../lib/router";

function count<T>(arr: T[], key: (x: T) => string | string[] | null | undefined) {
  const m = new Map<string, number>();
  for (const x of arr) {
    const k = key(x);
    for (const v of Array.isArray(k) ? k : [k]) if (v) m.set(v, (m.get(v) || 0) + 1);
  }
  return [...m.entries()].map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value);
}

function Stat({ label, value, hint, href }: { label: string; value: number | string; hint?: string; href?: string }) {
  const inner = (
    <>
      <div className="text-xs font-semibold uppercase tracking-wide subtle">{label}</div>
      <div className="text-3xl font-bold tabular-nums mt-1">{value}</div>
      {hint && <div className="text-xs muted mt-1">{hint}</div>}
    </>
  );
  return href ? <a href={href} className="card p-4 no-underline text-inherit hover:border-[var(--ink-3)]">{inner}</a> : <div className="card p-4">{inner}</div>;
}

export default function Dashboard({ version }: { version: number }) {
  const { data: offers, error } = useOffers(version);
  const { data: meta } = useMeta(version);
  const { data: labs } = useLabs(version);
  const { tracking } = useStore();
  const active = useMemo(() => (offers || []).filter((o) => o.status === "active" || o.status === "uncertain"), [offers]);
  const soon = useMemo(
    () => active.filter((o) => { const d = daysUntil(o.deadline); return d !== null && d >= 0 && d <= 45; }).sort((a, b) => (a.deadline || "").localeCompare(b.deadline || "")),
    [active],
  );
  const followups = Object.entries(tracking).filter(([, t]) => needsFollowup(t)).length;
  const favs = Object.values(tracking).filter((t) => t.favorite).length;

  if (error) return <div className="card p-6">Impossible de charger les données : {error}</div>;
  if (!offers || !meta) return <div className="muted p-6">Chargement…</div>;

  const withContacts = active.filter((o) => o.contacts.some((c) => c.verified && c.email)).length;
  const top = [...active].sort((a, b) => b.score.total - a.score.total).slice(0, 4);
  const filt = (k: string, v: string) => go(`/offres?${k}=${encodeURIComponent(v)}`);

  return (
    <div className="grid gap-4 sm:gap-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-[1.7rem] font-bold tracking-tight">Doctorats en immunologie en Suisse</h1>
          <p className="muted text-sm mt-1">
            Offres collectées automatiquement sur {meta.counts.sources_monitored} sources officielles, vérifiées toutes les heures. Dernière actualisation : {fmtDate(meta.last_run?.finished, true)} ({ago(meta.last_run?.finished)}).
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
        <Stat label="Offres actives" value={active.length} hint={`${active.filter((o) => o.kind === "offre").length} postes · ${active.filter((o) => o.kind === "programme").length} programmes`} href="#/offres" />
        <Stat label="Nouvelles (7 j)" value={active.filter((o) => o.is_new).length} hint="badge « Nouvelle offre »" href="#/nouveautes" />
        <Stat label="Avec contact vérifié" value={withContacts} hint="e-mail relevé sur la source" href="#/offres?contacts=1" />
        <Stat label="Clôture < 45 j" value={soon.length} hint="dates limites proches" />
        <Stat label="Laboratoires" value={labs?.length ?? meta.counts.labs} hint="annuaire (candidatures spontanées)" href="#/laboratoires" />
        <Stat label="Relances à faire" value={followups} hint={`${favs} favori(s)`} href="#/candidatures" />
      </div>

      {active.length < 15 && (
        <div className="card p-4 text-sm flex gap-3 items-start border-l-4 !border-l-[var(--color-gold)]">
          <Icon name="info" className="mt-0.5 text-[var(--color-gold)]" />
          <p className="muted">
            <b className="text-[var(--ink)]">Peu d'offres ouvertes en ce moment : c'est la réalité du marché, pas une limite de l'outil.</b> Les doctorats en immunologie sont souvent pourvus via les programmes doctoraux (appels 2 fois par an) ou par contact direct avec les laboratoires. Les annonces fermées ou retirées sont automatiquement écartées. Pensez à l'<a className="underline" href="#/laboratoires">annuaire des laboratoires</a> pour les candidatures spontanées.
          </p>
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-4 sm:gap-5">
        <Section title="Dates limites proches" right={<a className="text-sm underline muted" href="#/offres?sort=deadline">Tout voir</a>}>
          {soon.length === 0 && <p className="text-sm nd">Aucune date limite dans les 45 prochains jours.</p>}
          <ul className="grid gap-2">
            {soon.slice(0, 6).map((o) => (
              <li key={o.id}>
                <a href={`#/offre/${o.id}`} className="flex gap-3 items-center p-2 -mx-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 no-underline text-inherit">
                  <ScoreBadge score={o.score.total} size="sm" />
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-semibold line-clamp-1">{o.title_fr || o.title}</div>
                    <div className="text-xs muted line-clamp-1">{o.institution}</div>
                  </div>
                  <DeadlineChip o={o} />
                </a>
              </li>
            ))}
          </ul>
        </Section>
        <Section title="Offres par domaine scientifique">
          <BarList items={count(active, (o) => o.domains)} onPick={(l) => filt("domaine", l)} max={8} />
        </Section>
        <Section title="Offres par canton">
          <BarList items={count(active, (o) => o.canton_name)} onPick={(l) => filt("canton", l)} />
        </Section>
      </div>

      <div className="grid lg:grid-cols-3 gap-4 sm:gap-5">
        <Section title="Offres par établissement">
          <BarList items={count(active, (o) => o.institution)} onPick={(l) => filt("etab", l)} max={10} />
        </Section>
        <div className="lg:col-span-2 grid gap-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold">Meilleurs scores de pertinence</h2>
            <a className="text-sm underline muted" href="#/offres">Catalogue complet</a>
          </div>
          <div className="grid md:grid-cols-2 gap-3">{top.map((o) => <OfferCard key={o.id} o={o} />)}</div>
        </div>
      </div>
      <p className="text-xs subtle">Données générées le {fmtShort(meta.generated)} · {meta.counts.archived} annonce(s) archivée(s) · {meta.counts.sources_not_collected} source(s) documentée(s) comme non collectables (<a className="underline" href="#/sources">détails</a>).</p>
    </div>
  );
}
