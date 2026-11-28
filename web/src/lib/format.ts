export const ND = "Non disponible";

export function fmtDate(s: string | null | undefined, withTime = false): string {
  if (!s) return ND;
  if (!/^\d{4}-\d{2}-\d{2}/.test(s)) return s;
  const d = new Date(s.length <= 10 ? s + "T12:00:00" : s);
  if (isNaN(d.getTime())) return s;
  return d.toLocaleDateString("fr-CH", { day: "numeric", month: "long", year: "numeric", ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}) });
}

export function fmtShort(s: string | null | undefined): string {
  if (!s || !/^\d{4}-\d{2}-\d{2}/.test(s)) return s || ND;
  const d = new Date(s.length <= 10 ? s + "T12:00:00" : s);
  return d.toLocaleDateString("fr-CH", { day: "2-digit", month: "2-digit", year: "numeric" });
}

export function daysUntil(s: string | null | undefined): number | null {
  if (!s || !/^\d{4}-\d{2}-\d{2}/.test(s)) return null;
  const d = new Date(s.slice(0, 10) + "T23:59:59");
  return Math.ceil((d.getTime() - Date.now()) / 86400000);
}

export function ago(s: string | null | undefined): string {
  if (!s) return ND;
  const ms = Date.now() - new Date(s).getTime();
  const m = Math.round(ms / 60000);
  if (m < 1) return "à l'instant";
  if (m < 60) return `il y a ${m} min`;
  const h = Math.round(m / 60);
  if (h < 48) return `il y a ${h} h`;
  return `il y a ${Math.round(h / 24)} j`;
}

export function chf(n: number | undefined | null): string {
  if (n == null) return ND;
  return "CHF " + Math.round(n).toLocaleString("fr-CH").replace(/ | /g, "’");
}

export function norm(s: string): string {
  return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

export const STATUS_LABEL: Record<string, string> = {
  active: "Active",
  uncertain: "Statut incertain",
  expired: "Expirée",
  closed: "Fermée",
  archived: "Archivée",
};

export function cls(...a: (string | false | null | undefined)[]) {
  return a.filter(Boolean).join(" ");
}

export function scoreTone(s: number): string {
  if (s >= 75) return "score-high";
  if (s >= 55) return "score-mid";
  return "score-low";
}
