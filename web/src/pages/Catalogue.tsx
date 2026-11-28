import { useMemo, useState } from "react";
import { useArchive, useLabs, useOffers } from "../lib/data";
import { cls, daysUntil, fmtShort, norm } from "../lib/format";
import type { Offer } from "../lib/types";
import type { Route } from "../lib/router";
import { useStore } from "../lib/store";
import { exportCsv, exportXlsx } from "../lib/exporter";
import { OfferCard } from "../components/OfferCard";
import { DeadlineChip, Empty, FavButton, Icon, ScoreBadge, StatusChip } from "../components/ui";

type F = {
  q: string; city: string; canton: string; etab: string; domaine: string; langue: string; pub: string; dl: string;
  contacts: boolean; funded: boolean; salary: boolean; exp: string; kind: string; status: string; sort: string; fav: boolean;
};

const uniq = (a: (string | null | undefined)[]) => [...new Set(a.filter(Boolean) as string[])].sort((x, y) => x.localeCompare(y, "fr"));

export default function Catalogue({ route, version }: { route: Route; version: number }) {
  const { data: offers } = useOffers(version);
  const { data: archive } = useArchive(version);
  const { data: labs } = useLabs(version);
  const { tracking } = useStore();
  const q = route.query;
  const [f, setF] = useState<F>({
    q: q.get("q") || "", city: "", canton: q.get("canton") || "", etab: q.get("etab") || "", domaine: q.get("domaine") || "",
    langue: "", pub: "", dl: "", contacts: q.get("contacts") === "1", funded: false, salary: false, exp: "", kind: "",
    status: q.get("status") || "ouvertes", sort: q.get("sort") || "nouveaute", fav: q.get("fav") === "1",
  });
  const [view, setView] = useState<"cartes" | "tableau">(() => (localStorage.getItem("phdimmuno.view") as "cartes") || "cartes");
  const [showFilters, setShowFilters] = useState(false);
  const set = (p: Partial<F>) => setF((x) => ({ ...x, ...p }));

  const all = useMemo(() => [...(offers || []), ...(f.status === "toutes" || f.status === "archivées" ? archive || [] : [])], [offers, archive, f.status]);
  const opts = useMemo(() => ({
    city: uniq(all.map((o) => o.city)), canton: uniq(all.map((o) => o.canton_name)), etab: uniq(all.map((o) => o.institution)),
    domaine: uniq(all.flatMap((o) => o.domains)), langue: uniq(all.flatMap((o) => o.languages)), exp: uniq(all.map((o) => o.experience_level)),
  }), [all]);

  const list = useMemo(() => {
    const qq = norm(f.q.trim());
    let r = all.filter((o) => {
      if (f.status === "ouvertes" && !(o.status === "active" || o.status === "uncertain")) return false;
      if (f.status === "vérifiées" && o.verification_status !== "vérifiée") return false;
      if (f.status === "archivées" && !["archived", "closed", "expired"].includes(o.status)) return false;
      if (qq && !norm([o.title, o.title_fr, o.institution, o.lab, o.city, o.domains.join(" "), o.terms?.join(" "), o.description].join(" ")).includes(qq)) return false;
      if (f.city && o.city !== f.city) return false;
      if (f.canton && o.canton_name !== f.canton) return false;
      if (f.etab && o.institution !== f.etab) return false;
      if (f.domaine && !o.domains.includes(f.domaine)) return false;
      if (f.langue && !o.languages.includes(f.langue)) return false;
      if (f.exp && o.experience_level !== f.exp) return false;
      if (f.kind && o.kind !== f.kind) return false;
      if (f.contacts && !o.contacts.some((c) => c.verified && c.email)) return false;
      if (f.funded && o.funded !== true) return false;
      if (f.salary && !o.salary) return false;
      if (f.fav && !tracking[o.id]?.favorite) return false;
      if (f.pub) {
        const ref = o.date_published || o.first_seen;
        if (!ref || (Date.now() - new Date(ref).getTime()) / 86400000 > Number(f.pub)) return false;
      }
      if (f.dl) {
        const d = daysUntil(o.deadline);
        if (f.dl === "sans") { if (o.deadline) return false; }
        else if (d === null || d < 0 || d > Number(f.dl)) return false;
      }
      return true;
    });
    const by: Record<string, (a: Offer, b: Offer) => number> = {
      nouveaute: (a, b) => Number(b.is_new) - Number(a.is_new) || (b.first_seen || "").localeCompare(a.first_seen || "") || b.score.total - a.score.total,
      score: (a, b) => b.score.total - a.score.total,
      deadline: (a, b) => (a.deadline || "9999").localeCompare(b.deadline || "9999"),
      publication: (a, b) => (b.date_published || b.first_seen || "").localeCompare(a.date_published || a.first_seen || ""),
    };
    r = [...r].sort(by[f.sort] || by.nouveaute);
    return r;
  }, [all, f, tracking]);

  const activeFilters = [f.city, f.canton, f.etab, f.domaine, f.langue, f.pub, f.dl, f.exp, f.kind].filter(Boolean).length + [f.contacts, f.funded, f.salary, f.fav].filter(Boolean).length;
  const sel = (label: string, key: keyof F, values: string[], fmt?: (v: string) => string) => (
    <label className="grid gap-1 text-sm">
      <span className="text-xs font-semibold subtle uppercase tracking-wide">{label}</span>
      <select className="field" value={f[key] as string} onChange={(e) => set({ [key]: e.target.value } as Partial<F>)}>
        <option value="">Tous</option>
        {values.map((v) => <option key={v} value={v}>{fmt ? fmt(v) : v}</option>)}
      </select>
    </label>
  );
  const tog = (label: string, key: keyof F) => (
    <label className="flex items-center gap-2 text-sm cursor-pointer min-h-[36px]">
      <input type="checkbox" className="w-4 h-4 accent-[var(--color-brand)]" checked={f[key] as boolean} onChange={(e) => set({ [key]: e.target.checked } as Partial<F>)} /> {label}
    </label>
  );

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Catalogue des offres</h1>
          <p className="text-sm muted">{list.length} résultat{list.length > 1 ? "s" : ""} · les nouvelles offres apparaissent en tête</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-sm" onClick={() => exportCsv("offres", list, labs || [], tracking)}><Icon name="download" size={15} /> CSV offres</button>
          <button className="btn btn-sm" onClick={() => exportCsv("contacts", list, labs || [], tracking)}><Icon name="download" size={15} /> CSV contacts</button>
          <button className="btn btn-sm" onClick={() => exportXlsx(list, labs || [], tracking)}><Icon name="download" size={15} /> Excel</button>
        </div>
      </div>

      <div className="card p-3 sm:p-4 grid gap-3">
        <div className="flex flex-wrap gap-2 items-center">
          <div className="relative flex-1 min-w-[220px]">
            <Icon name="search" size={17} className="absolute left-3 top-1/2 -translate-y-1/2 subtle" />
            <input className="field !pl-9" placeholder="Rechercher : T cell, vaccin, Lausanne, neuro-immunologie…" value={f.q} onChange={(e) => set({ q: e.target.value })} aria-label="Rechercher" />
          </div>
          <select className="field !w-auto" value={f.status} onChange={(e) => set({ status: e.target.value })} aria-label="Statut">
            <option value="ouvertes">Offres ouvertes</option>
            <option value="vérifiées">Vérifiées uniquement</option>
            <option value="toutes">Toutes (y c. archives)</option>
            <option value="archivées">Archives</option>
          </select>
          <select className="field !w-auto" value={f.sort} onChange={(e) => set({ sort: e.target.value })} aria-label="Trier">
            <option value="nouveaute">Nouveautés d'abord</option>
            <option value="score">Score de pertinence</option>
            <option value="deadline">Date limite</option>
            <option value="publication">Date de publication</option>
          </select>
          <button className={cls("btn", activeFilters > 0 && "!border-[var(--color-brand-2)]")} onClick={() => setShowFilters(!showFilters)} aria-expanded={showFilters}>
            <Icon name="filter" size={16} /> Filtres{activeFilters ? ` (${activeFilters})` : ""}
          </button>
          <div className="inline-flex rounded-xl border hair p-1 gap-1">
            {(["cartes", "tableau"] as const).map((v) => (
              <button key={v} className={cls("px-2.5 py-1.5 rounded-lg", view === v ? "bg-[var(--color-brand)] text-white" : "muted")} onClick={() => { setView(v); localStorage.setItem("phdimmuno.view", v); }} aria-label={`Vue ${v}`} title={`Vue ${v}`}>
                <Icon name={v === "cartes" ? "grid" : "table"} size={17} />
              </button>
            ))}
          </div>
        </div>
        {showFilters && (
          <div className="grid gap-3 pt-2 border-t hair">
            <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-3">
              {sel("Ville", "city", opts.city)}
              {sel("Canton", "canton", opts.canton)}
              {sel("Établissement", "etab", opts.etab)}
              {sel("Domaine scientifique", "domaine", opts.domaine)}
              {sel("Langue requise", "langue", opts.langue)}
              {sel("Publiée depuis", "pub", ["1", "7", "30", "90"], (v) => (v === "1" ? "24 heures" : `${v} jours`))}
              {sel("Date limite", "dl", ["7", "30", "90", "365", "sans"], (v) => (v === "sans" ? "Sans date fixe" : `Dans ≤ ${v} jours`))}
              {sel("Expérience exigée", "exp", opts.exp)}
              {sel("Type", "kind", ["offre", "programme"], (v) => (v === "offre" ? "Poste en laboratoire" : "Programme doctoral"))}
            </div>
            <div className="flex flex-wrap gap-x-5 gap-y-1">
              {tog("Contacts vérifiés", "contacts")}
              {tog("Doctorat financé", "funded")}
              {tog("Rémunération indiquée", "salary")}
              {tog("Mes favoris", "fav")}
              {activeFilters > 0 && <button className="text-sm underline muted" onClick={() => set({ city: "", canton: "", etab: "", domaine: "", langue: "", pub: "", dl: "", exp: "", kind: "", contacts: false, funded: false, salary: false, fav: false })}>Réinitialiser</button>}
            </div>
          </div>
        )}
      </div>

      {!offers && <p className="muted">Chargement…</p>}
      {offers && list.length === 0 && <Empty title="Aucune offre ne correspond">Élargissez les filtres, ou consultez l'annuaire des laboratoires pour une candidature spontanée.</Empty>}
      {view === "cartes" ? (
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">{list.map((o) => <OfferCard key={o.id} o={o} />)}</div>
      ) : (
        list.length > 0 && (
          <div className="card scroll-x">
            <table className="data min-w-[980px]">
              <thead>
                <tr><th>Score</th><th>Intitulé</th><th>Établissement</th><th>Lieu</th><th>Date limite</th><th>Publication</th><th>Contacts</th><th>Statut</th><th></th></tr>
              </thead>
              <tbody>
                {list.map((o) => (
                  <tr key={o.id} className="cursor-pointer" onClick={() => (window.location.hash = `/offre/${o.id}`)}>
                    <td><ScoreBadge score={o.score.total} size="sm" /></td>
                    <td className="max-w-[340px]">
                      <div className="font-semibold leading-snug">{o.title_fr && o.lang !== "fr" ? o.title_fr : o.title}</div>
                      <div className="flex gap-1 mt-1 flex-wrap">{o.is_new && <span className="chip chip-new">Nouvelle</span>}{o.kind === "programme" && <span className="chip chip-info">Programme</span>}</div>
                    </td>
                    <td className="max-w-[220px]">{o.institution}{o.lab && <div className="text-xs muted">{o.lab}</div>}</td>
                    <td>{o.city || <span className="nd">—</span>}{o.canton && <span className="subtle"> ({o.canton})</span>}</td>
                    <td><DeadlineChip o={o} /></td>
                    <td className="whitespace-nowrap">{fmtShort(o.date_published)}</td>
                    <td>{o.contacts.filter((c) => c.email).length || <span className="nd">0</span>}</td>
                    <td><StatusChip o={o} /></td>
                    <td><FavButton id={o.id} title={o.title} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}
    </div>
  );
}
