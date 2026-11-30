import type { Offer } from "../lib/types";
import { money, CATEGORY_LABEL } from "../lib/country";
import { useStore } from "../lib/store";
import { DeadlineChip, FavButton, Icon, ScoreBadge, StatusChip } from "./ui";

/** Personne responsable à mettre en avant : PI / responsable d'équipe, sinon premier contact nommé. */
export function mainContact(o: Offer) {
  const cs = o.contacts || [];
  return cs.find((c) => /directeur|PI|Responsable/i.test(c.role) && c.email) || cs.find((c) => c.email && c.name) || cs.find((c) => /directeur|PI|Responsable/i.test(c.role)) || cs.find((c) => c.email) || null;
}

export function OfferCard({ o }: { o: Offer }) {
  const { get } = useStore();
  const t = get(o.id);
  const cc = o.country || "ch";
  const href = `#/${cc}/offre/${o.id}`;
  const c = mainContact(o);
  const where = [o.city, cc === "fr" ? o.region : o.canton].filter(Boolean).join(" · ");
  const sal = o.salary;
  const showTitle = o.title_fr && o.lang !== "fr" ? o.title_fr : o.title;
  return (
    <article className="card p-4 flex flex-col gap-3 hover:shadow-md hover:border-[var(--ink-3)] transition cursor-pointer"
      onClick={(e) => { if (!(e.target as HTMLElement).closest("a,button")) window.location.hash = href.slice(1); }}>
      <div className="flex gap-3 items-start">
        <ScoreBadge score={o.score.total} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap gap-1.5 mb-1.5">
            {o.is_new && <span className="chip chip-new">Nouvelle offre</span>}
            {o.category === "a_verifier" ? <span className="chip chip-warn" title={(o.review_reasons || []).join(" ; ")}>{CATEGORY_LABEL[o.category]}</span> : o.category === "ouverte" ? <span className="chip chip-ok">Postdoc vérifié</span> : o.category === "scientifique" ? <span className="chip chip-ok">Emploi scientifique vérifié</span> : o.category && <span className="chip chip-info">{CATEGORY_LABEL[o.category]}</span>}
            <StatusChip o={o} />
          </div>
          <h3 className="font-semibold leading-snug line-clamp-3"><a href={href} className="no-underline text-inherit hover:underline">{showTitle}</a></h3>
        </div>
        <FavButton id={o.id} title={o.title} country={cc} />
      </div>
      <dl className="text-sm grid gap-1.5">
        <div className="flex gap-2"><Icon name="flask" size={15} className="mt-0.5 subtle" /><span className="line-clamp-2">{o.institution}{o.lab ? ` — ${o.lab}` : ""}</span></div>
        <div className="flex gap-2"><Icon name="pin" size={15} className="mt-0.5 subtle" /><span>{where || <span className="nd">Lieu non précisé</span>}</span></div>
        {sal && <div className="flex gap-2"><span className="subtle w-[15px] text-center font-bold">{o.currency === "EUR" ? "€" : "₣"}</span><span>{money(sal.monthly_min, o.currency || "CHF")} / mois brut</span></div>}
        {c && (
          <div className="flex gap-2 min-w-0"><Icon name="user" size={15} className="mt-0.5 subtle" />
            <span className="min-w-0 truncate">{c.name || "Contact"}{c.email && <> · <a href={`mailto:${c.email}`} className="underline break-all">{c.email}</a></>}</span>
          </div>
        )}
      </dl>
      <div className="flex flex-wrap gap-1.5 items-center mt-auto pt-1">
        <DeadlineChip o={o} />
        {o.contract_type && <span className="chip">{o.contract_type.split(",")[0]}</span>}
        {o.duration && <span className="chip">{o.duration}</span>}
        {t.status && t.status !== "aucun" && <span className="chip chip-info">{t.status}</span>}
        <span className="ml-auto flex gap-1.5">
          <a className="btn btn-sm" href={href}>Fiche</a>
          <a className="btn btn-sm btn-primary" href={o.apply_url || o.url} target="_blank" rel="noreferrer">Candidater</a>
        </span>
      </div>
    </article>
  );
}
