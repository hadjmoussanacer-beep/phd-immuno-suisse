import { Flag } from "../components/Flag";
import { useMemo, useState } from "react";
import { useLabs, useOffers } from "../lib/data";
import { cls, fmtShort, norm } from "../lib/format";
import { useStore } from "../lib/store";
import type { Contact } from "../lib/types";
import { ContactCard, Empty, FavButton, Icon, Section } from "../components/ui";
import { EmailComposer } from "../components/EmailComposer";
import { TrackPanel } from "../components/TrackPanel";
import { OfferCard } from "../components/OfferCard";
import { COUNTRY, type CC } from "../lib/country";

export function LabsPage({ cc, version }: { cc: CC; version: number }) {
  const { data: labs } = useLabs(cc, version);
  const [q, setQ] = useState("");
  const [inst, setInst] = useState("");
  const [onlyMail, setOnlyMail] = useState(false);
  const insts = useMemo(() => [...new Set((labs || []).map((l) => l.institution))].sort(), [labs]);
  const list = useMemo(() => {
    const qq = norm(q);
    return (labs || []).filter((l) =>
      (!qq || norm([l.name, l.pi, l.institution, l.department, l.themes.join(" ")].join(" ")).includes(qq)) &&
      (!inst || l.institution === inst) && (!onlyMail || l.contacts.some((c) => c.email)));
  }, [labs, q, inst, onlyMail]);
  return (
    <div className="grid gap-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Laboratoires d'immunologie – {COUNTRY[cc].name}</h1>
        <p className="text-sm muted">Laboratoires relevés sur les pages officielles des départements, qu'ils aient ou non une offre ouverte — idéal pour une candidature spontanée. Chaque page est re-vérifiée automatiquement.</p>
      </div>
      <div className="card p-3 sm:p-4 flex flex-wrap gap-2 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Icon name="search" size={17} className="absolute left-3 top-1/2 -translate-y-1/2 subtle" />
          <input className="field !pl-9" placeholder="Thématique, responsable, établissement…" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <select className="field !w-auto" value={inst} onChange={(e) => setInst(e.target.value)}>
          <option value="">Tous les établissements</option>
          {insts.map((i) => <option key={i}>{i}</option>)}
        </select>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" className="w-4 h-4" checked={onlyMail} onChange={(e) => setOnlyMail(e.target.checked)} /> Avec e-mail publié</label>
        <span className="text-sm muted ml-auto">{list.length} laboratoire(s)</span>
      </div>
      {labs && list.length === 0 && <Empty title="Aucun laboratoire ne correspond" />}
      <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">
        {list.map((l) => {
          const pi = l.contacts.find((c) => c.role.startsWith("Responsable"));
          return (
            <a key={l.id} href={`#/${cc}/laboratoire/${l.id}`} className="card p-4 no-underline text-inherit hover:border-[var(--ink-3)] flex flex-col gap-2">
              <div className="flex justify-between gap-2 items-start">
                <div className="min-w-0">
                  <h3 className="font-semibold leading-snug">{l.name}</h3>
                  <div className="text-sm muted">{l.pi || <span className="nd">Responsable non indiqué</span>}</div>
                </div>
                <FavButton id={`lab:${l.id}`} title={l.name} kind="lab" country={cc} />
              </div>
              <div className="text-sm muted">{l.institution}{l.department ? ` · ${l.department}` : ""}</div>
              <div className="flex flex-wrap gap-1.5">{l.themes.slice(0, 3).map((t) => <span key={t} className="chip">{t}</span>)}</div>
              <div className="flex flex-wrap gap-1.5 mt-auto pt-1 items-center">
                <span className={cls("chip", l.status === "vérifié" ? "chip-ok" : l.status === "incertain" ? "chip-warn" : "chip-bad")}>{l.status === "vérifié" ? "Page vérifiée" : l.status === "incertain" ? "À confirmer" : "Page injoignable"}</span>
                {pi?.email ? <span className="chip"><Icon name="mail" size={12} /> e-mail du responsable</span> : l.contacts.some((c) => c.email) ? <span className="chip"><Icon name="mail" size={12} /> e-mail(s) du labo</span> : null}
              </div>
            </a>
          );
        })}
      </div>
    </div>
  );
}

export function LabPage({ cc, id, version }: { cc: CC; id: string; version: number }) {
  const { data: labs } = useLabs(cc, version);
  const { data: offers } = useOffers(cc, version);
  const [mail, setMail] = useState<Contact | null | undefined>(undefined);
  const { update, get } = useStore();
  const l = (labs || []).find((x) => x.id === id);
  if (!labs) return <p className="muted">Chargement…</p>;
  if (!l) return <div className="card p-6">Laboratoire introuvable. <a className="underline" href={`#/${cc}/laboratoires`}>Retour</a></div>;
  const rel = (offers || []).filter((o) => o.lab_ids?.includes(l.id));
  const tid = `lab:${l.id}`;
  return (
    <div className="grid gap-4">
      <a href={`#/${cc}/laboratoires`} className="text-sm muted no-underline hover:underline">← Annuaire</a>
      <div className="card p-4 sm:p-6">
        <div className="flex justify-between gap-3 items-start">
          <div>
            <h1 className="text-2xl font-bold">{l.name}</h1>
            <p className="muted mt-1">{l.pi || "Responsable non indiqué"} · {l.institution}{l.department ? ` · ${l.department}` : ""} · {l.city}{cc === "fr" && l.region ? ` (${l.region})` : ""}</p>
          </div>
          <FavButton id={tid} title={l.name} kind="lab" country={cc} />
        </div>
        <div className="flex flex-wrap gap-1.5 mt-3">{l.themes.map((t) => <span key={t} className="chip">{t}</span>)}</div>
        <div className="flex flex-wrap gap-2 mt-4">
          <a className="btn btn-primary" href={l.url} target="_blank" rel="noreferrer"><Icon name="ext" size={16} /> Site officiel du laboratoire</a>
          {l.contacts.some((c) => c.email) && <button className="btn" onClick={() => setMail(null)}><Icon name="mail" size={16} /> Candidature spontanée</button>}
          <a className="btn" href={l.found_on} target="_blank" rel="noreferrer"><Icon name="link" size={16} /> Liste officielle des groupes</a>
        </div>
        <p className="text-xs subtle mt-3">{l.verification} · vérification du {fmtShort(l.last_verified)}</p>
      </div>
      <div className="grid lg:grid-cols-[1fr_380px] gap-4 items-start">
        <div className="grid gap-4">
          <Section title="Contacts professionnels publiés">
            {l.contacts.length === 0 ? <p className="text-sm nd">Aucune adresse publiée sur la page officielle. Utilisez le site du laboratoire ou l'annuaire de l'établissement.</p> :
              <div className="grid sm:grid-cols-2 gap-3">{l.contacts.map((c, i) => <ContactCard key={i} c={c} onEmail={(c) => setMail(c)} />)}</div>}
          </Section>
          {rel.length > 0 && <Section title="Offres liées à ce laboratoire"><div className="grid sm:grid-cols-2 gap-3">{rel.map((o) => <OfferCard key={o.id} o={o} />)}</div></Section>}
        </div>
        <Section title="Suivi de ma candidature spontanée"><TrackPanel id={tid} title={l.name} kind="lab" country={cc} /></Section>
      </div>
      {mail !== undefined && (
        <EmailComposer lab={l} contacts={l.contacts} initial={mail} onClose={() => setMail(undefined)}
          onMarkContacted={() => update(tid, { status: "contact sollicité", contacted_at: get(tid).contacted_at || new Date().toISOString().slice(0, 10), title: l.name, kind: "lab", country: cc })} />
      )}
    </div>
  );
}
