import { useState } from "react";
import { APP_STATUSES, needsFollowup, useStore } from "../lib/store";
import type { AppStatus } from "../lib/types";
import { Icon } from "./ui";

export function TrackPanel({ id, title, kind = "offer", country }: { id: string; title: string; kind?: "offer" | "lab"; country?: "ch" | "fr" }) {
  const { get, update, session } = useStore();
  const t = get(id);
  const [iv, setIv] = useState({ date: "", note: "" });
  const u = (p: Parameters<typeof update>[1]) => update(id, { ...p, title, kind, ...(country ? { country } : {}) });
  const today = new Date().toISOString().slice(0, 10);
  const date = (label: string, key: "contacted_at" | "applied_at" | "response_at" | "followup_at") => (
    <label className="grid gap-1 text-sm">
      <span className="text-xs font-semibold subtle">{label}</span>
      <input type="date" className="field" value={t[key] || ""} onChange={(e) => u({ [key]: e.target.value || null })} />
    </label>
  );
  return (
    <div className="grid gap-3">
      {needsFollowup(t) && (
        <div className="chip chip-warn !rounded-lg !py-2 !px-3 !whitespace-normal"><Icon name="bell" size={14} /> Relance conseillée : pas de réponse depuis au moins 14 jours (ou date de relance atteinte).</div>
      )}
      <div className="flex flex-wrap gap-2">
        <button className={"btn btn-sm " + (t.favorite ? "!border-amber-400 text-amber-600" : "")} onClick={() => u({ favorite: !t.favorite })}><Icon name="star" size={15} fill={!!t.favorite} /> {t.favorite ? "Favori" : "Ajouter aux favoris"}</button>
        <button className={"btn btn-sm " + (t.status === "intéressante" ? "!border-[var(--color-accent)]" : "")} onClick={() => u({ status: t.status === "intéressante" ? "aucun" : "intéressante" })}><Icon name="check" size={15} /> Intéressante</button>
        <button className="btn btn-sm" onClick={() => u({ status: "contact sollicité", contacted_at: t.contacted_at || today })}><Icon name="mail" size={15} /> Contact sollicité</button>
        <button className="btn btn-sm" onClick={() => u({ status: "candidature envoyée", applied_at: t.applied_at || today })}><Icon name="ext" size={15} /> Candidature envoyée</button>
      </div>
      <label className="grid gap-1 text-sm">
        <span className="text-xs font-semibold subtle">Étape de ma candidature</span>
        <select className="field" value={t.status || "aucun"} onChange={(e) => u({ status: e.target.value as AppStatus })}>
          {APP_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </label>
      <div className="grid grid-cols-2 gap-3">
        {date("Contact sollicité le", "contacted_at")}
        {date("Candidature envoyée le", "applied_at")}
        {date("Réponse reçue le", "response_at")}
        {date("Relancer le", "followup_at")}
      </div>
      <label className="grid gap-1 text-sm">
        <span className="text-xs font-semibold subtle">Réponse reçue</span>
        <input className="field" placeholder="Ex. entretien proposé / refus / pas de financement…" value={t.response || ""} onChange={(e) => u({ response: e.target.value })} />
      </label>
      <label className="grid gap-1 text-sm">
        <span className="text-xs font-semibold subtle">Notes personnelles</span>
        <textarea className="field min-h-[90px]" value={t.notes || ""} onChange={(e) => u({ notes: e.target.value })} placeholder="Points forts du projet, questions à poser, documents à préparer…" />
      </label>
      <div className="grid gap-2">
        <span className="text-xs font-semibold subtle">Entretiens</span>
        {(t.interviews || []).map((x, i) => (
          <div key={i} className="flex gap-2 items-center text-sm">
            <span className="chip"><Icon name="calendar" size={12} /> {x.date}</span>
            <span className="flex-1">{x.note}</span>
            <button className="btn btn-ghost btn-sm !px-2" aria-label="Supprimer" onClick={() => u({ interviews: (t.interviews || []).filter((_, j) => j !== i) })}><Icon name="x" size={14} /></button>
          </div>
        ))}
        <div className="flex gap-2 flex-wrap">
          <input type="datetime-local" className="field !w-auto" value={iv.date} onChange={(e) => setIv({ ...iv, date: e.target.value })} aria-label="Date de l'entretien" />
          <input className="field flex-1 min-w-[160px]" placeholder="Avec qui, format, préparation…" value={iv.note} onChange={(e) => setIv({ ...iv, note: e.target.value })} />
          <button className="btn btn-sm" disabled={!iv.date} onClick={() => { u({ interviews: [...(t.interviews || []), { date: iv.date.replace("T", " "), note: iv.note }], status: "entretien" }); setIv({ date: "", note: "" }); }}>Ajouter</button>
        </div>
      </div>
      <p className="text-xs subtle">{session ? "Synchronisé avec votre compte sur tous vos appareils." : "Enregistré sur cet appareil. Connectez-vous (Compte & alertes) pour synchroniser entre appareils."}</p>
    </div>
  );
}
