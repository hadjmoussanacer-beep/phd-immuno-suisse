import { useState } from "react";
import { useFx, useLabs, useOfferDetail } from "../lib/data";
import { money, type CC } from "../lib/country";
import { cls, fmtDate, fmtShort, ND, STATUS_LABEL } from "../lib/format";
import { useStore } from "../lib/store";
import type { Contact } from "../lib/types";
import { ContactCard, DeadlineChip, FavButton, Icon, ScoreBadge, Section, StatusChip, Val } from "../components/ui";
import { EmailComposer } from "../components/EmailComposer";
import { TrackPanel } from "../components/TrackPanel";

export default function OfferPage({ cc, id, version }: { cc: CC; id: string; version: number }) {
  const { data: o, error, loading } = useOfferDetail(cc, id, version);
  const { data: fx } = useFx();
  const { data: labs } = useLabs(cc, version);
  const { update, get } = useStore();
  const [lang, setLang] = useState<"fr" | "orig">("fr");
  const [mail, setMail] = useState<Contact | null | undefined>(undefined);
  if (loading) return <p className="muted p-4">Chargement…</p>;
  if (error || !o) return <div className="card p-6">Offre introuvable ({error}). Elle a peut-être été archivée. <a className="underline" href={`#/${cc}/offres`}>Retour au catalogue</a></div>;
  const linkedLabs = (labs || []).filter((l) => o.lab_ids?.includes(l.id));
  const text = lang === "fr" && o.text_fr ? o.text_fr : o.text_original;
  const showTitle = o.title_fr && o.lang !== "fr" ? o.title_fr : o.title;
  const markContacted = () => update(o.id, { status: "contact sollicité", contacted_at: get(o.id).contacted_at || new Date().toISOString().slice(0, 10), title: o.title, kind: "offer", country: cc });
  const fact = (label: string, v: unknown, node?: React.ReactNode) => (<><dt>{label}</dt><dd><Val v={v}>{node}</Val></dd></>);
  const sal = o.salary;
  const cur = o.currency || (cc === "fr" ? "EUR" : "CHF");

  return (
    <div className="grid gap-4">
      <a href={`#/${cc}/offres`} className="text-sm muted no-underline hover:underline">← Catalogue</a>
      <div className="card p-4 sm:p-6">
        <div className="flex gap-4 items-start">
          <ScoreBadge score={o.score.total} />
          <div className="flex-1 min-w-0">
            <div className="flex flex-wrap gap-1.5 mb-2">
              {o.is_new && <span className="chip chip-new">Nouvelle offre</span>}
              {o.category === "a_verifier" ? <span className="chip chip-warn">À vérifier</span> : o.category === "ouverte" ? <span className="chip chip-ok">Emploi postdoctoral vérifié</span> : o.category === "scientifique" && <span className="chip chip-ok">Emploi scientifique vérifié (doctorat exigé)</span>}
              <StatusChip o={o} />
              <DeadlineChip o={o} />
            </div>
            <h1 className="text-xl sm:text-2xl font-bold leading-tight">{showTitle}</h1>
            {showTitle !== o.title && <p className="text-sm subtle mt-1" lang={o.lang}>Intitulé original : {o.title}</p>}
            <p className="muted mt-2">{o.institution}{o.lab ? ` — ${o.lab}` : ""} · {o.city || ND}{o.canton_name ? `, ${o.canton_name}` : ""}</p>
          </div>
          <FavButton id={o.id} title={o.title} country={cc} />
        </div>
        {(o.status !== "active" || o.status_reason) && (
          <div className={cls("mt-4 text-sm rounded-lg p-3", o.status === "active" ? "bg-[var(--color-warn-soft)]" : "bg-[var(--color-bad-soft)]")}>
            <b>{STATUS_LABEL[o.status]}</b>{o.status_reason ? ` — ${o.status_reason}` : ""}
          </div>
        )}
        {(o.review_reasons || []).length > 0 && (
          <div className="mt-3 text-sm rounded-lg p-3 bg-[var(--color-warn-soft)]">
            <b>Pourquoi cette offre est « À vérifier » :</b>
            <ul className="list-disc ml-5 mt-1">{o.review_reasons!.map((r, i) => <li key={i}>{r}</li>)}</ul>
          </div>
        )}
        {o.manual_note &&<p className="mt-3 text-sm muted flex gap-2"><Icon name="info" size={15} className="mt-0.5" /> {o.manual_note}</p>}
        <div className="flex flex-wrap gap-2 mt-4">
          <a className="btn btn-primary" href={o.apply_url || o.url} target="_blank" rel="noreferrer"><Icon name="ext" size={16} /> {o.apply_url ? "Candidater" : "Voir l'annonce officielle"}</a>
          {o.apply_url && <a className="btn" href={o.url} target="_blank" rel="noreferrer"><Icon name="link" size={16} /> Annonce officielle</a>}
          {o.contacts.some((c) => c.email) && <button className="btn" onClick={() => setMail(null)}><Icon name="mail" size={16} /> Préparer un e-mail</button>}
          <button className="btn" onClick={() => navigator.share ? navigator.share({ title: o.title, url: o.url }) : navigator.clipboard.writeText(o.url)}><Icon name="copy" size={16} /> Partager</button>
        </div>
      </div>

      <div className="grid lg:grid-cols-[1fr_380px] gap-4 items-start">
        <div className="grid gap-4 min-w-0">
          <Section title="Informations clés">
            <dl className="kv grid sm:grid-cols-2 gap-x-6">
              {fact("Intitulé exact", o.title)}
              {fact("Établissement", o.institution)}
              {fact("Laboratoire / groupe", o.lab)}
              {cc === "fr"
                ? fact("Ville, département, région", o.city, `${o.city}${o.department ? `, ${o.department}${o.dept_code ? ` (${o.dept_code})` : ""}` : ""}${o.region ? ` — ${o.region}` : ""}`)
                : fact("Ville et canton", o.city, `${o.city}${o.canton_name ? ` (${o.canton_name})` : ""}`)}
              {cc === "fr" && fact("Unité de recherche (UMR…)", o.unit_code)}
              {fact("Pays", cc === "fr" ? "France" : "Suisse")}
              {fact("Domaine scientifique", o.domains, o.domains.join(" · "))}
              {fact("Niveau du poste", o.job_level, <>{o.job_level === "postdoc" ? "Postdoctoral (doctorat exigé)" : o.job_level === "scientifique" ? "Emploi scientifique hors postdoc (doctorat exigé)" : "À vérifier"}{o.level_reason && <div className="text-xs subtle mt-0.5">{o.level_reason}</div>}</>)}
              {fact("Type de contrat", o.contract_type)}
              {fact("Durée du contrat", o.duration)}
              {fact("Rémunération brute", sal, sal && <>
                {money(sal.annual_min, cur)}{sal.annual_max && sal.annual_max !== sal.annual_min ? ` – ${money(sal.annual_max, cur)}` : ""} / an{sal.annual_computed ? " (calculé ×12)" : ""}<br />
                {money(sal.monthly_min, cur)}{sal.monthly_max && sal.monthly_max !== sal.monthly_min ? ` – ${money(sal.monthly_max, cur)}` : ""} / mois{sal.monthly_computed ? " (calculé ÷12)" : ""}
                {fx?.eur_chf && sal.monthly_min && <div className="text-xs subtle mt-0.5">≈ {cur === "EUR" ? money(sal.monthly_min * fx.eur_chf, "CHF") : money(sal.monthly_min / fx.eur_chf, "EUR")} / mois (taux BCE 1 € = {fx.eur_chf} CHF du {fmtShort(fx.date)}, indicatif ; coût de la vie non comparable)</div>}
                <div className="text-xs subtle mt-0.5">Extrait : « {sal.text} »</div></>)}
              {cc === "fr" && fact("Documents à fournir", o.documents)}
              {fact("Langues requises", o.languages, o.languages.join(", "))}
              {fact("Diplôme exigé", o.degree)}
              {fact("Qualifications requises", o.requirements, <div className="whitespace-pre-line text-sm">{o.requirements}</div>)}
              {fact("Missions", o.missions, <div className="whitespace-pre-line text-sm">{o.missions}</div>)}
              {fact("Expérience demandée", o.experience || o.experience_level, <>{o.experience_level}{o.experience && <div className="text-xs subtle mt-0.5">« {o.experience} »</div>}</>)}
              {fact("Date de publication", o.date_published, fmtDate(o.date_published))}
              {fact("Date limite de candidature", o.deadline || o.deadline_note, <>{o.deadline ? fmtDate(o.deadline) : ""}{o.deadline_note && <div className="text-xs subtle mt-0.5">{o.deadline_note}</div>}</>)}
              {fact("Prise de poste", o.start_date, /^\d{4}/.test(o.start_date || "") ? fmtDate(o.start_date) : o.start_date)}
              {fact("Lien officiel", o.url, <a className="underline break-all" href={o.url} target="_blank" rel="noreferrer">{o.url}</a>)}
              {fact("Lien pour candidater", o.apply_url, <><a className="underline break-all" href={o.apply_url!} target="_blank" rel="noreferrer">{o.apply_url}</a>{o.apply_check && <div className="text-xs subtle mt-0.5">{o.apply_check.ok === true ? "✓ Lien fonctionnel" : o.apply_check.ok === false ? "✗ Lien en échec" : "Lien non testable automatiquement"}{o.apply_check.code ? ` (HTTP ${o.apply_check.code})` : ""} — {o.apply_check.how}, {fmtDate(o.apply_check.checked_at, true)}</div>}</>)}
              {fact("Trouvée via", o.found_via)}
              {fact("Dernière vérification", o.last_verified, `${fmtDate(o.last_verified, true)} (${o.verification_status})`)}
            </dl>
          </Section>

          <Section title="Description du poste"right={o.lang !== "fr" && o.text_fr ? (
            <div className="inline-flex rounded-lg border hair p-0.5 text-xs font-semibold">
              <button className={cls("px-2.5 py-1 rounded-md", lang === "fr" && "bg-[var(--color-brand)] text-white")} onClick={() => setLang("fr")}>Français</button>
              <button className={cls("px-2.5 py-1 rounded-md", lang === "orig" && "bg-[var(--color-brand)] text-white")} onClick={() => setLang("orig")}>Original ({o.lang.toUpperCase()})</button>
            </div>) : null}>
            {lang === "fr" && o.text_fr && o.lang !== "fr" && <p className="text-xs subtle mb-3 flex gap-1.5"><Icon name="info" size={14} /> {o.translation}</p>}
            {lang === "fr" && !o.text_fr && o.lang !== "fr" && <p className="text-xs subtle mb-3">Traduction en cours de génération (prochaine collecte) — texte original affiché.</p>}
            <div className="prose-pre" lang={lang === "orig" || !o.text_fr ? o.lang : "fr"}>{text || <span className="nd">{ND}</span>}</div>
          </Section>

          <Section title={`Score de pertinence : ${o.score.total}/100`}>
            <div className="grid gap-4">
              {o.score.criteria.map((c) => (
                <div key={c.key}>
                  <div className="flex justify-between text-sm font-semibold mb-1"><span>{c.label}</span><span className="tabular-nums">{c.points}/{c.max}</span></div>
                  <div className="bar-track mb-2"><div className="bar-fill" style={{ width: `${(100 * c.points) / c.max}%` }} /></div>
                  <ul className="grid gap-1 text-sm">
                    {c.details.map((d, i) => (
                      <li key={i} className="flex gap-2 items-start">
                        <span className={cls("mt-0.5", d.kind === "ok" ? "text-[var(--color-good)]" : d.kind === "missing" ? "subtle" : "text-[var(--color-bad)]")}>
                          <Icon name={d.kind === "ok" ? "check" : d.kind === "missing" ? "info" : "alert"} size={15} />
                        </span>
                        <span className={d.kind === "missing" ? "muted" : ""}>{d.kind === "missing" && <b className="font-semibold">Information manquante : </b>}{d.kind === "unfavorable" && <b className="font-semibold">Défavorable : </b>}{d.text}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
              <p className="text-xs subtle">Les informations <b>manquantes</b> (non publiées par la source) sont distinguées des critères réellement <b>défavorables</b>. <a className="underline" href="#/methode">Méthode de calcul</a></p>
            </div>
          </Section>

          <Section title="Sources et historique">
            <ul className="grid gap-2 text-sm">
              {o.source_links.map((s) => (
                <li key={s.url} className="flex flex-wrap gap-x-2"><b>{s.name}</b><a className="underline break-all" href={s.url.split("#")[0]} target="_blank" rel="noreferrer">{s.url.replace(/^https?:\/\//, "").slice(0, 80)}</a><span className="subtle">vue du {fmtShort(s.first_seen)} au {fmtShort(s.last_seen)}</span></li>
              ))}
            </ul>
            <div className="mt-3 grid gap-1.5 text-sm">
              {(o.history || []).map((h, i) => (
                <div key={i} className="flex gap-2"><span className="subtle whitespace-nowrap">{fmtShort(h.ts)}</span><span className="font-semibold">{h.change}</span><span className="muted truncate">{Object.entries(h.details).map(([k, v]) => `${k} : ${typeof v === "object" ? JSON.stringify(v) : v}`).join(" · ").slice(0, 160)}</span></div>
              ))}
            </div>
          </Section>
        </div>

        <div className="grid gap-4 lg:sticky lg:top-20">
          <Section title="Contacts professionnels">
            <div className="grid gap-3">
              {o.contacts.length === 0 && <p className="text-sm nd">Aucun contact publié dans l'annonce : candidature via le lien officiel. Consultez aussi l'annuaire des laboratoires.</p>}
              {o.contacts.map((c, i) => <ContactCard key={i} c={c} onEmail={(c) => setMail(c)} />)}
              {linkedLabs.map((l) => <a key={l.id} href={`#/${cc}/laboratoire/${l.id}`} className="text-sm underline">Fiche laboratoire : {l.name} ({l.pi})</a>)}
            </div>
          </Section>
          <Section title="Ma candidature"><TrackPanel id={o.id} title={o.title} country={cc} /></Section>
        </div>
      </div>
      {mail !== undefined && <EmailComposer offer={o} contacts={o.contacts} initial={mail} onClose={() => setMail(undefined)} onMarkContacted={markContacted} />}
    </div>
  );
}
