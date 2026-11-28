import type { Offer } from "../lib/types";
import { ago, fmtShort } from "../lib/format";
import { useStore } from "../lib/store";
import { DeadlineChip, FavButton, Icon, ScoreBadge, StatusChip } from "./ui";

export function OfferCard({ o }: { o: Offer }) {
  const { get } = useStore();
  const t = get(o.id);
  const contacts = o.contacts.filter((c) => c.email).length;
  return (
    <a href={`#/offre/${o.id}`} className="card p-4 flex flex-col gap-3 hover:shadow-md hover:border-[var(--ink-3)] transition no-underline text-inherit">
      <div className="flex gap-3 items-start">
        <ScoreBadge score={o.score.total} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap gap-1.5 mb-1.5">
            {o.is_new && <span className="chip chip-new">Nouvelle offre</span>}
            {o.kind === "programme" && <span className="chip chip-info">Programme doctoral</span>}
            <StatusChip o={o} />
          </div>
          <h3 className="font-semibold leading-snug line-clamp-3">{o.title_fr && o.lang !== "fr" ? o.title_fr : o.title}</h3>
          {o.title_fr && o.lang !== "fr" && o.title_fr !== o.title && <p className="text-xs subtle mt-0.5 line-clamp-1" lang={o.lang}>{o.title}</p>}
        </div>
        <FavButton id={o.id} title={o.title} />
      </div>
      <div className="text-sm muted flex flex-col gap-1">
        <span className="flex gap-1.5 items-start"><Icon name="flask" size={15} className="mt-0.5" /> <span className="line-clamp-2">{o.institution}{o.lab ? ` — ${o.lab}` : ""}</span></span>
        <span className="flex gap-1.5 items-center"><Icon name="pin" size={15} /> {o.city || "Lieu non précisé"}{o.canton ? ` (${o.canton})` : ""}</span>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {o.domains.slice(0, 3).map((d) => <span key={d} className="chip">{d}</span>)}
      </div>
      <div className="flex flex-wrap gap-1.5 items-center mt-auto pt-1">
        <DeadlineChip o={o} />
        {o.funded && <span className="chip chip-ok">Financé</span>}
        {contacts > 0 && <span className="chip"><Icon name="mail" size={12} /> {contacts} contact{contacts > 1 ? "s" : ""}</span>}
        {t.status && t.status !== "aucun" && <span className="chip chip-info">{t.status}</span>}
        <span className="text-xs subtle ml-auto" title={`Publiée : ${fmtShort(o.date_published)} · détectée : ${fmtShort(o.first_seen)}`}>
          {o.date_published ? `publiée ${fmtShort(o.date_published)}` : `détectée ${ago(o.first_seen)}`}
        </span>
      </div>
    </a>
  );
}
