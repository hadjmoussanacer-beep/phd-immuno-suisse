import { useEffect, useMemo, useState } from "react";
import type { Contact, Lab, Offer } from "../lib/types";
import { buildLabEmail, buildOfferEmail, loadProfile, mailto, saveProfile, type Lang, type Profile } from "../lib/email";
import { Icon } from "./ui";

export function EmailComposer({ offer, lab, contacts, initial, onClose, onMarkContacted }: {
  offer?: Offer; lab?: Lab; contacts: Contact[]; initial?: Contact | null; onClose: () => void; onMarkContacted?: () => void;
}) {
  const withMail = contacts.filter((c) => c.email);
  const [to, setTo] = useState<Contact | null>(initial || withMail[0] || null);
  const [lang, setLang] = useState<Lang>(offer?.lang === "de" ? "de" : offer?.lang === "fr" ? "fr" : "en");
  const [p, setP] = useState<Profile>(loadProfile);
  const draft = useMemo(() => (offer ? buildOfferEmail(offer, to, p, lang) : buildLabEmail(lab!, to, p, lang)), [offer, lab, to, p, lang]);
  const [subject, setSubject] = useState(draft.subject);
  const [body, setBody] = useState(draft.body);
  const [copied, setCopied] = useState(false);
  useEffect(() => { setSubject(draft.subject); setBody(draft.body); }, [draft]);
  useEffect(() => saveProfile(p), [p]);
  const field = (k: keyof Profile, label: string, ph: string, area = false) => (
    <label className="grid gap-1 text-sm">
      <span className="text-xs font-semibold subtle">{label}</span>
      {area ? <textarea className="field min-h-[64px]" value={p[k]} placeholder={ph} onChange={(e) => setP({ ...p, [k]: e.target.value })} /> :
        <input className="field" value={p[k]} placeholder={ph} onChange={(e) => setP({ ...p, [k]: e.target.value })} />}
    </label>
  );
  return (
    <div className="fixed inset-0 z-50 bg-black/45 grid place-items-center p-0 sm:p-4" role="dialog" aria-modal="true" aria-label="Assistant d'e-mail">
      <div className="card w-full sm:max-w-3xl h-full sm:h-auto sm:max-h-[92vh] overflow-y-auto !rounded-none sm:!rounded-2xl">
        <div className="sticky top-0 bg-[var(--card)] flex items-center justify-between px-4 sm:px-5 py-3 border-b hair z-10">
          <h2 className="font-semibold">Préparer un e-mail {lab ? "(candidature spontanée)" : ""}</h2>
          <button className="btn btn-ghost !px-2" onClick={onClose} aria-label="Fermer"><Icon name="x" /></button>
        </div>
        <div className="p-4 sm:p-5 grid gap-4">
          <p className="text-xs muted flex gap-2"><Icon name="info" size={15} /> Aucun e-mail n'est envoyé automatiquement : relisez, personnalisez, puis ouvrez-le dans votre messagerie ou copiez-le.</p>
          <div className="grid sm:grid-cols-[1fr_auto] gap-3">
            <label className="grid gap-1 text-sm">
              <span className="text-xs font-semibold subtle">Destinataire (contacts vérifiés)</span>
              <select className="field" value={to?.email || ""} onChange={(e) => setTo(withMail.find((c) => c.email === e.target.value) || null)}>
                {withMail.length === 0 && <option value="">Aucune adresse publiée</option>}
                {withMail.map((c) => <option key={c.email!} value={c.email!}>{(c.name || c.email) + " — " + c.role.slice(0, 50)}</option>)}
              </select>
            </label>
            <div className="grid gap-1 text-sm" role="group" aria-label="Langue">
              <span className="text-xs font-semibold subtle">Langue</span>
              <div className="inline-flex rounded-xl border hair p-1 gap-1">
                {(["fr", "en", "de"] as Lang[]).map((l) => (
                  <button key={l} className={"px-3 py-1.5 rounded-lg text-sm font-semibold " + (lang === l ? "bg-[var(--color-brand)] text-white" : "muted")} onClick={() => setLang(l)}>{l.toUpperCase()}</button>
                ))}
              </div>
            </div>
          </div>
          <details className="rounded-xl border hair p-3" open={!p.name}>
            <summary className="cursor-pointer font-semibold text-sm">Mon profil (enregistré sur cet appareil, réutilisé pour chaque e-mail)</summary>
            <div className="grid sm:grid-cols-2 gap-3 mt-3">
              {field("name", "Prénom Nom", "Ex. Camille Martin")}
              {field("degree", "Diplôme", "Ex. Master en sciences biomédicales")}
              {field("university", "Université", "Ex. Université de Lyon")}
              {field("availability", "Disponibilité", "Ex. à partir de mars 2027")}
              {field("expertise", "Compétences / techniques", "Ex. cytométrie en flux, culture de lymphocytes T, scRNA-seq", true)}
              {field("motivation", "Motivation (lien avec le projet)", "Ex. la régulation des lymphocytes T dans l'auto-immunité", true)}
            </div>
          </details>
          <label className="grid gap-1 text-sm">
            <span className="text-xs font-semibold subtle">Objet</span>
            <input className="field" value={subject} onChange={(e) => setSubject(e.target.value)} />
          </label>
          <label className="grid gap-1 text-sm">
            <span className="text-xs font-semibold subtle">Message (modifiable)</span>
            <textarea className="field min-h-[320px] font-[inherit] leading-relaxed" value={body} onChange={(e) => setBody(e.target.value)} />
          </label>
          <div className="flex flex-wrap gap-2">
            <a className="btn btn-primary" href={mailto(to?.email, subject, body)} onClick={() => onMarkContacted?.()}><Icon name="mail" size={16} /> Ouvrir dans ma messagerie</a>
            <button className="btn" onClick={async () => { await navigator.clipboard.writeText(`${subject}\n\n${body}`); setCopied(true); setTimeout(() => setCopied(false), 1800); }}>
              <Icon name="copy" size={16} /> {copied ? "Copié !" : "Copier le texte"}
            </button>
            {onMarkContacted && <button className="btn" onClick={onMarkContacted}><Icon name="check" size={16} /> Marquer « contact sollicité »</button>}
          </div>
        </div>
      </div>
    </div>
  );
}
