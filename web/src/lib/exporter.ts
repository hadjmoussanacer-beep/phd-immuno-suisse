import type { Lab, Offer, Tracking } from "./types";
import { ND } from "./format";

type Row = Record<string, string | number>;

function offerRows(offers: Offer[], tracking: Record<string, Tracking>): Row[] {
  return offers.map((o) => {
    const t = tracking[o.id] || {};
    const c = o.contacts.filter((x) => x.email || x.name);
    return {
      "Intitulé": o.title,
      "Type": o.kind === "programme" ? "Programme doctoral" : "Offre",
      "Établissement": o.institution,
      "Laboratoire": o.lab || ND,
      "Pays": o.country === "fr" ? "France" : "Suisse",
      "Ville": o.city || ND,
      "Canton / Région": (o.country === "fr" ? o.region : o.canton_name) || ND,
      "Département": o.department || "",
      "Catégorie": o.category || "",
      "École doctorale": o.doctoral_school || "",
      "Unité (UMR…)": o.unit_code || "",
      "Directeur·rice de thèse": o.thesis_director || "",
      "Codirecteur·rice": o.thesis_codirector || "",
      "Type de financement": (o.funding_types || []).join(" ; "),
      "CIFRE": o.cifre ? "oui" : "",
      "Domaines": o.domains.join(" ; "),
      "Score /100": o.score.total,
      "Statut": o.status,
      "Vérification": o.verification_status,
      "Date de publication": o.date_published || ND,
      "Date limite": o.deadline || o.deadline_note || ND,
      "Prise de poste": o.start_date || ND,
      "Durée": o.duration || ND,
      "Contrat": o.contract_type || ND,
      "Financement": o.funded === true ? "Oui" : o.funded === false ? "Non" : ND,
      "Salaire annuel brut": o.salary?.annual_min ? `${o.salary.annual_min}–${o.salary.annual_max} ${o.currency || "CHF"}` : ND,
      "Langues": o.languages.join(", ") || ND,
      "Contacts": c.map((x) => `${x.name || "?"} <${x.email || "e-mail non publié"}> (${x.role})`).join(" | ") || ND,
      "Lien annonce": o.url,
      "Lien candidature": o.apply_url || ND,
      "Dernière vérification": o.last_verified,
      "Favori": t.favorite ? "oui" : "",
      "Mon statut": t.status || "",
      "Mes notes": t.notes || "",
      "Candidature envoyée le": t.applied_at || "",
      "Réponse": t.response || "",
    };
  });
}

function contactRows(offers: Offer[], labs: Lab[]): Row[] {
  const rows: Row[] = [];
  for (const o of offers)
    for (const c of o.contacts)
      rows.push({
        "Nom": c.name || ND, "Fonction": c.role, "E-mail": c.email || ND, "Téléphone": c.phone || ND,
        "LinkedIn": c.linkedin || ND, "Contexte": `Offre : ${o.title}`, "Établissement": o.institution,
        "Source de vérification": c.source_url, "Vérifié le": c.verified_at,
      });
  for (const l of labs)
    for (const c of l.contacts)
      rows.push({
        "Nom": c.name || ND, "Fonction": c.role, "E-mail": c.email || ND, "Téléphone": c.phone || ND,
        "LinkedIn": c.linkedin || ND, "Contexte": `Laboratoire : ${l.name}`, "Établissement": l.institution,
        "Source de vérification": c.source_url, "Vérifié le": c.verified_at,
      });
  return rows;
}

function download(name: string, blob: Blob) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 500);
}

function toCsv(rows: Row[]): string {
  if (!rows.length) return "";
  const head = Object.keys(rows[0]);
  const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  return [head.map(esc).join(";"), ...rows.map((r) => head.map((h) => esc(r[h])).join(";"))].join("\r\n");
}

const stamp = () => new Date().toISOString().slice(0, 10);

export function exportCsv(kind: "offres" | "contacts", offers: Offer[], labs: Lab[], tracking: Record<string, Tracking>) {
  const rows = kind === "offres" ? offerRows(offers, tracking) : contactRows(offers, labs);
  download(`phd-immuno-${kind}-${stamp()}.csv`, new Blob(["﻿" + toCsv(rows)], { type: "text/csv;charset=utf-8" }));
}

export async function exportXlsx(offers: Offer[], labs: Lab[], tracking: Record<string, Tracking>) {
  const XLSX = await import("xlsx");
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(offerRows(offers, tracking)), "Offres");
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(contactRows(offers, labs)), "Contacts");
  XLSX.utils.book_append_sheet(
    wb,
    XLSX.utils.json_to_sheet(
      labs.map((l) => ({
        "Laboratoire": l.name, "Responsable": l.pi || ND, "Établissement": l.institution, "Département": l.department || ND,
        "Ville": l.city || ND, "Thématiques": l.themes.join(" ; "), "Site officiel": l.url, "Statut de vérification": l.status,
        "E-mails publiés": l.contacts.map((c) => c.email).filter(Boolean).join(", ") || ND,
      })),
    ),
    "Laboratoires",
  );
  const out = XLSX.write(wb, { bookType: "xlsx", type: "array" });
  download(`phd-immuno-suisse-${stamp()}.xlsx`, new Blob([out], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }));
}

export function exportBackup(tracking: Record<string, Tracking>) {
  download(`phd-immuno-sauvegarde-${stamp()}.json`, new Blob([JSON.stringify(tracking, null, 1)], { type: "application/json" }));
}


export async function exportXlsxCountries(offers: { ch: Offer[]; fr: Offer[] }, labs: { ch: Lab[]; fr: Lab[] }, tracking: Record<string, Tracking>) {
  const XLSX = await import("xlsx");
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(offerRows(offers.ch, tracking)), "Suisse – offres");
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(offerRows(offers.fr, tracking)), "France – offres");
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(contactRows(offers.ch, labs.ch)), "Suisse – contacts");
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(contactRows(offers.fr, labs.fr)), "France – contacts");
  const out = XLSX.write(wb, { bookType: "xlsx", type: "array" });
  download(`phd-immuno-europe-${stamp()}.xlsx`, new Blob([out], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }));
}
