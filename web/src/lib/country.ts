export type CC = "ch" | "fr";
export const COUNTRIES: CC[] = ["ch", "fr"];

export const COUNTRY: Record<CC, {
  name: string; long: string; flag: string; accent: string; accentSoft: string; currency: "CHF" | "EUR";
  geoLabel: string; geoField: "canton_name" | "region"; subGeoLabel?: string; subGeoField?: "department";
  center: [number, number]; zoom: number;
}> = {
  ch: {
    name: "Suisse", long: "Doctorats en immunologie en Suisse", flag: "🇨🇭", accent: "#d52b1e", accentSoft: "#fdeceb",
    currency: "CHF", geoLabel: "Canton", geoField: "canton_name", center: [46.8, 8.2], zoom: 8,
  },
  fr: {
    name: "France", long: "Doctorats en immunologie en France", flag: "🇫🇷", accent: "#0055a4", accentSoft: "#e8f0fa",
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

export const CATEGORY_ORDER = ["ouverte", "prochaine", "programme", "financement", "a_confirmer", "archivee"] as const;
export type Category = (typeof CATEGORY_ORDER)[number];
export const CATEGORY_LABEL: Record<Category, string> = {
  ouverte: "Offres ouvertes",
  prochaine: "Prochaines ouvertures",
  programme: "Programmes doctoraux",
  financement: "Bourses et financements",
  a_confirmer: "À confirmer",
  archivee: "Archives",
};
export const CATEGORY_HELP: Record<Category, string> = {
  ouverte: "Postes de doctorat publiés, page officielle vérifiée et candidature possible.",
  prochaine: "Appels annoncés ou récurrents dont la période de candidature n'est pas encore ouverte.",
  programme: "Écoles et programmes doctoraux : un appel commun pour plusieurs projets.",
  financement: "Dispositifs de financement (CIFRE, fondations…) à associer à un projet de thèse.",
  a_confirmer: "Annonces encore en ligne mais dont la disponibilité n'est pas certaine : vérifiez auprès du contact.",
  archivee: "Offres expirées, pourvues ou retirées.",
};
