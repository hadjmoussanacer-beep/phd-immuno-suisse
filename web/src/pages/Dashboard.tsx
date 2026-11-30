import { Flag } from "../components/Flag";
import { useMemo } from "react";
import { useMeta, useOffers } from "../lib/data";
import { ago, daysUntil } from "../lib/format";
import { CATEGORY_HELP, CATEGORY_LABEL, CATEGORY_ORDER, COUNTRY, type CC } from "../lib/country";
import { DeadlineChip, Icon, ScoreBadge, Section } from "../components/ui";
import { OfferCard } from "../components/OfferCard";

export default function Dashboard({ cc, version }: { cc: CC; version: number }) {
  const { data: offers, error } = useOffers(cc, version);
  const { data: meta } = useMeta(cc, version);
  const C = COUNTRY[cc];
  const live = useMemo(() => (offers || []).filter((o) => o.category !== "archivee"), [offers]);
  const soon = useMemo(
    () => live.filter((o) => { const d = daysUntil(o.deadline); return d !== null && d >= 0 && d <= 45; }).sort((a, b) => (a.deadline || "").localeCompare(b.deadline || "")),
    [live],
  );
  const fresh = useMemo(() => live.filter((o) => o.is_new).sort((a, b) => b.first_seen.localeCompare(a.first_seen)).slice(0, 3), [live]);

  if (error) return <div className="card p-6">Impossible de charger les données : {error}</div>;
  if (!offers || !meta) return <div className="muted p-6">Chargement…</div>;
  const cats = meta.categories || {};
  const tile = (label: string, value: number | string, href: string) => (
    <a href={href} className="card p-4 no-underline text-inherit hover:border-[var(--ink-3)]">
      <div className="text-3xl font-bold tabular-nums" style={{ color: C.accent }}>{value}</div>
      <div className="text-sm muted mt-0.5">{label}</div>
    </a>
  );

  return (
    <div className="grid gap-5">
      <div>
        <h1 className="text-2xl sm:text-[1.7rem] font-bold tracking-tight flex items-center gap-2"><span aria-hidden><Flag cc={cc} /></span> {C.long}</h1>
        <p className="muted text-sm mt-1">Mise à jour automatique toutes les heures · dernière actualisation {ago(meta.last_run?.finished)}.</p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {tile("emplois postdoctoraux vérifiés", cats.ouverte ?? 0, `#/${cc}/offres`)}
        {tile("emplois scientifiques (hors postdoc)", cats.scientifique ?? 0, `#/${cc}/offres?cat=scientifique`)}
        {tile("nouvelles cette semaine", meta.counts.new7, `#/${cc}/nouveautes`)}
        {tile("laboratoires", meta.counts.labs, `#/${cc}/laboratoires`)}
      </div>

      <Section title="Parcourir les emplois postdoctoraux">
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {CATEGORY_ORDER.map((k) => (
            <a key={k} href={`#/${cc}/offres?cat=${k}`} className="rounded-xl border hair p-3 no-underline text-inherit hover:bg-black/5 dark:hover:bg-white/5 flex gap-3 items-start">
              <span className="text-xl font-bold tabular-nums min-w-[2ch]" style={{ color: C.accent }}>{cats[k] ?? 0}</span>
              <span><b className="text-sm">{CATEGORY_LABEL[k]}</b><span className="block text-xs muted mt-0.5">{CATEGORY_HELP[k]}</span></span>
            </a>
          ))}
          <a href={`#/${cc}/laboratoires`} className="rounded-xl border hair p-3 no-underline text-inherit hover:bg-black/5 dark:hover:bg-white/5 flex gap-3 items-start">
            <span className="text-xl" style={{ color: C.accent }}><Icon name="mail" /></span>
            <span><b className="text-sm">Candidatures spontanées</b><span className="block text-xs muted mt-0.5">Proposer sa candidature de postdoc directement aux laboratoires de l'annuaire (modèle d'e-mail fourni).</span></span>
          </a>
        </div>
      </Section>

      <div className="grid lg:grid-cols-2 gap-5">
        <Section title="Dates limites proches" right={<a className="text-sm underline muted" href={`#/${cc}/offres?sort=deadline`}>Tout voir</a>}>
          {soon.length === 0 && <p className="text-sm nd">Aucune date limite dans les 45 prochains jours.</p>}
          <ul className="grid gap-2">
            {soon.slice(0, 6).map((o) => (
              <li key={o.id}>
                <a href={`#/${cc}/offre/${o.id}`} className="flex gap-3 items-center p-2 -mx-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 no-underline text-inherit">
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
        <Section title="Nouveautés" right={<a className="text-sm underline muted" href={`#/${cc}/nouveautes`}>Tout voir</a>}>
          {fresh.length === 0 ? <p className="text-sm nd">Pas de nouvel emploi postdoctoral cette semaine.</p> : <div className="grid gap-3">{fresh.map((o) => <OfferCard key={o.id} o={o} />)}</div>}
        </Section>
      </div>
    </div>
  );
}
