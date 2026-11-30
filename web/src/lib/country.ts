export type CC = "ch" | "fr";
export const COUNTRIES: CC[] = ["ch", "fr"];

export const COUNTRY: Record<CC, {
  name: string; long: string; flag: string; accent: string; accentSoft: string; currency: "CHF" | "EUR";
  geoLabel: string; geoField: "canton_name" | "region"; subGeoLabel?: string; subGeoField?: "department";
  center: [number, number]; zoom: number;
}> = {
  ch: {
    name: "Suisse", long: "Emplois postdoctoraux en immunologie en Suisse", flag: "🇨🇭", accent: "#d52b1e", accentSoft: "#fdeceb",
    currency: "CHF", geoLabel: "Canton", geoField: "canton_name", center: [46.8, 8.2], zoom: 8,
  },
  fr: {
    name: "France", long: "Emplois postdoctoraux en immunologie en France", flag: "🇫🇷", accent: "#0055a4", accentSoft: "#e8f0fa",
    currency: "EUR", geoLabel: "Région", geoField: "region", subGeoLabel: "Département", subGeoField: "department",
    center: [46.6, 2.4], zoom: 6,
  },
};

export const GEO_LIST: Record<CC, string[]> = {
  ch: ["Appenzell Rh.-Ext.", "Appenzell Rh.-Int.", "Argovie", "Bâle-Campagne", "Bâle-Ville", "Berne", "Fribourg", "Genève", "Glaris",
    "Grisons", "Jura", "Lucerne", "Neuchâtel", "Nidwald", "Obwald", "Saint-Gall", "Schaffhouse", "Schwytz", "Soleure", "Tessin",
    "Thurgovie", "Uri", "Valais", "Vaud", "Zoug", "Zurich"],
  fr: ["Auvergne-Rhône-Alpes", "Bourgogne-Franche-Comté", "Bretagne", "Centre-Val de Loire", "Corse", "Grand Est", "Guadeloupe",
    "Guyane", "Hauts-de-France", "Île-de-France", "La Réunion", "Normandie", "Nouvelle-Aquitaine", "Occitanie", "Pays de la Loire",
    "Provence-Alpes-Côte d'Azur"],
};

const LAST = "phdimmuno.lastCountry.v1";
export const isCC = (s: string | undefined): s is CC => s === "ch" || s === "fr";
export function lastCountry(): CC | null {
  const v = localStorage.getItem(LAST);
  return isCC(v || undefined) ? (v as CC) : null;
}
export function rememberCountry(cc: CC) {
  localStorage.setItem(LAST, cc);
}

export function money(n: number | undefined | null, cur: "CHF" | "EUR"): string {
  if (n == null) return "Non disponible";
  const v = Math.round(n).toLocaleString("fr-CH").replace(/ | /g, cur === "CHF" ? "’" : " ");
  return cur === "CHF" ? `CHF ${v}` : `${v} €`;
}

export const CATEGORY_ORDER = ["ouverte", "scientifique", "a_verifier", "archivee"] as const;
export type Category = (typeof CATEGORY_ORDER)[number];
export const CATEGORY_LABEL: Record<Category, string> = {
  ouverte: "Emplois vérifiés",
  scientifique: "Emplois scientifiques",
  a_verifier: "À vérifier",
  archivee: "Archives",
};
export const CATEGORY_HELP: Record<Category, string> = {
  ouverte: "Emplois postdoctoraux rémunérés : niveau postdoctoral confirmé, doctorat exigé, offre active, page officielle et lien de candidature vérifiés.",
  scientifique: "Emplois scientifiques hors postdoc accessibles aux titulaires d'un doctorat (Research Scientist, Research Fellow, Junior Scientist, chercheur·e, CDD ou CDI) : doctorat exigé, poste de début de carrière, offre active et lien de candidature vérifiés.",
  a_verifier: "Offres plausibles mais ambiguës (rémunération, niveau, financement ou lien à confirmer) : la raison est indiquée sur chaque offre.",
  archivee: "Offres expirées, pourvues ou retirées.",
};
