import { Flag } from "../components/Flag";
import { useMemo, useState } from "react";
import { useArchive, useLabs, useOffers } from "../lib/data";
import { cls, daysUntil, fmtShort, norm } from "../lib/format";
import type { Offer } from "../lib/types";
import type { Route } from "../lib/router";
import { useStore } from "../lib/store";
import { exportCsv, exportXlsx } from "../lib/exporter";
import { CATEGORY_HELP, CATEGORY_LABEL, CATEGORY_ORDER, COUNTRY, type Category, type CC } from "../lib/country";
import { OfferCard } from "../components/OfferCard";
import { DeadlineChip, Empty, FavButton, Icon, ScoreBadge, StatusChip } from "../components/ui";

type F = {
  q: string; city: string; geo: string; sub: string; etab: string; domaine: string; langue: string; pub: string; dl: string;
  contacts: boolean; funded: boolean; salary: boolean; cifre: boolean; ftype: string; exp: string; sort: string; fav: boolean; mine: boolean;
};
const uniq = (a: (string | null | undefined)[]) => [...new Set(a.filter(Boolean) as string[])].sort((x, y) => x.localeCompare(y, "fr"));

export default function Catalogue({ cc, route, version }: { cc: CC; route: Route; version: number }) {
  const C = COUNTRY[cc];
  const { data: offers } = useOffers(cc, version);
  const { data: archive } = useArchive(cc, version);
  const { data: labs } = useLabs(cc, version);
  const { tracking } = useStore();
  const q = route.query;
  const [cat, setCat] = useState<Category>((q.get("cat") as Category) || "ouverte");
  const [f, setF] = useState<F>({
    q: q.get("q") || "", city: "", geo: q.get("geo") || "", sub: "", etab: q.get("etab") || "", domaine: q.get("domaine") || "",
    langue: "", pub: "", dl: "", contacts: q.get("contacts") === "1", funded: false, salary: false, cifre: q.get("cifre") === "1",
    ftype: "", exp: "", sort: q.get("sort") || "nouveaute", fav: q.get("fav") === "1", mine: false,
  });
  const [view, setView] = useState<"cartes" | "tableau">(() => (localStorage.getItem("phdimmuno.view") as "cartes") || "cartes");
  const [showFilters, setShowFilters] = useState(false);
  const set = (p: Partial<F>) => setF((x) => ({ ...x, ...p }));
  const favRegions = tracking["__prefs__"]?.regions?.[cc] || [];
  const geoOf = (o: Offer) => (cc === "fr" ? o.region : o.canton_name) || null;

  const all = useMemo(() => [...(offers || []), ...(archive || [])], [offers, archive]);
  const counts = useMemo(() => Object.fromEntries(CATEGORY_ORDER.map((k) => [k, all.filter((o) => (o.category || "ouverte") === k).length])), [all]);
  const opts = useMemo(() => ({
    city: uniq(all.map((o) => o.city)), geo: uniq(all.map(geoOf)), sub: uniq(all.map((o) => o.department)),
    etab: uniq(all.map((o) => o.institution)), domaine: uniq(all.flatMap((o) => o.domains)), langue: uniq(all.flatMap((o) => o.languages)),
    exp: uniq(all.map((o) => o.experience_level)), ftype: uniq(all.flatMap((o) => o.funding_types || [])),
  }), [all]);

  const list = useMemo(() => {
    const qq = norm(f.q.trim());
    const r = all.filter((o) => {
      if ((o.category || "ouverte") !== cat) return false;
      if (qq && !norm([o.title, o.title_fr, o.institution, o.lab, o.city, o.region, o.domains.join(" "), o.terms?.join(" "), o.description].join(" ")).includes(qq)) return false;
      if (f.city && o.city !== f.city) return false;
      if (f.geo && geoOf(o) !== f.geo) return false;
      if (f.sub && o.department !== f.sub) return false;
      if (f.etab && o.institution !== f.etab) return false;
      if (f.domaine && !o.domains.includes(f.domaine)) return false;
      if (f.langue && !o.languages.includes(f.langue)) return false;
      if (f.exp && o.experience_level !== f.exp) return false;
      if (f.ftype && !(o.funding_types || []).includes(f.ftype)) return false;
      if (f.contacts && !o.contacts.some((c) => c.verified && c.email)) return false;
      if (f.funded && o.funded !== true) return false;
      if (f.salary && !o.salary) return false;
      if (f.cifre && !o.cifre) return false;
      if (f.fav && !tracking[o.id]?.favorite) return false;
      if (f.mine && favRegions.length && !favRegions.includes(geoOf(o) || "")) return false;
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
    return [...r].sort(by[f.sort] || by.nouveaute);
  }, [all, f, cat, tracking, favRegions]);

  const activeFilters = [f.city, f.geo, f.sub, f.etab, f.domaine, f.langue, f.pub, f.dl, f.exp, f.ftype].filter(Boolean).length + [f.contacts, f.funded, f.salary, f.cifre, f.fav, f.mine].filter(Boolean).length;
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
      <input type="checkbox" className="w-4 h-4" checked={f[key] as boolean} onChange={(e) => set({ [key]: e.target.checked } as Partial<F>)} /> {label}
    </label>
  );

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Offres et appels – {C.name}</h1>
          <p className="text-sm muted">{CATEGORY_HELP[cat]}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-sm" onClick={() => exportCsv("offres", list, labs || [], tracking)}><Icon name="download" size={15} /> CSV</button>
          <button className="btn btn-sm" onClick={() => exportXlsx(list, labs || [], tracking)}><Icon name="download" size={15} /> Excel</button>
        </div>
      </div>

      <div className="flex gap-1.5 scroll-x pb-1" role="tablist" aria-label="Catégories">
        {CATEGORY_ORDER.map((k) => (
          <button key={k} role="tab" aria-selected={cat === k} onClick={() => setCat(k)}
            className={cls("px-3 py-2 rounded-full text-sm font-semibold whitespace-nowrap border min-h-[38px]", cat === k ? "text-white border-transparent" : "hair muted bg-[var(--card)]")}
            style={cat === k ? { background: C.accent } : undefined}>
            {CATEGORY_LABEL[k]} <span className="opacity-75 tabular-nums">{counts[k] ?? 0}</span>
          </button>
        ))}
        <a href={`#/${cc}/laboratoires`} className="px-3 py-2 rounded-full text-sm font-semibold whitespace-nowrap border hair muted bg-[var(--card)] no-underline min-h-[38px] flex items-center">Candidatures spontanées →</a>
      </div>

      <div className="card p-3 sm:p-4 grid gap-3">
        <div className="flex flex-wrap gap-2 items-center">
          <div className="relative flex-1 min-w-[200px]">
            <Icon name="search" size={17} className="absolute left-3 top-1/2 -translate-y-1/2 subtle" />
            <input className="field !pl-9" placeholder="Rechercher : lymphocytes T, vaccin, ville…" value={f.q} onChange={(e) => set({ q: e.target.value })} aria-label="Rechercher" />
          </div>
          <select className="field !w-auto" value={f.sort} onChange={(e) => set({ sort: e.target.value })} aria-label="Trier">
            <option value="nouveaute">Nouveautés d'abord</option>
            <option value="score">Pertinence</option>
            <option value="deadline">Date limite</option>
            <option value="publication">Date de publication</option>
          </select>
          <button className={cls("btn", activeFilters > 0 && "!border-[var(--accent)]")} onClick={() => setShowFilters(!showFilters)} aria-expanded={showFilters}>
            <Icon name="filter" size={16} /> Filtres{activeFilters ? ` (${activeFilters})` : ""}
          </button>
          <div className="inline-flex rounded-xl border hair p-1 gap-1">
            {(["cartes", "tableau"] as const).map((v) => (
              <button key={v} className={cls("px-2.5 py-1.5 rounded-lg", view === v ? "text-white" : "muted")} style={view === v ? { background: C.accent } : undefined}
                onClick={() => { setView(v); localStorage.setItem("phdimmuno.view", v); }} aria-label={`Vue ${v}`} title={`Vue ${v}`}>
                <Icon name={v === "cartes" ? "grid" : "table"} size={17} />
              </button>
            ))}
          </div>
        </div>
        {showFilters && (
          <div className="grid gap-3 pt-2 border-t hair">
            <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-3">
              {sel(C.geoLabel, "geo", opts.geo)}
              {cc === "fr" && sel("Département", "sub", opts.sub)}
              {sel("Ville", "city", opts.city)}
              {sel("Établissement", "etab", opts.etab)}
              {sel("Domaine scientifique", "domaine", opts.domaine)}
              {cc === "fr" && sel("Type de financement", "ftype", opts.ftype)}
              {sel("Langue requise", "langue", opts.langue)}
              {sel("Publiée depuis", "pub", ["1", "7", "30", "90"], (v) => (v === "1" ? "24 heures" : `${v} jours`))}
              {sel("Date limite", "dl", ["7", "30", "90", "365", "sans"], (v) => (v === "sans" ? "Sans date fixe" : `Dans ≤ ${v} jours`))}
              {sel("Expérience exigée", "exp", opts.exp)}
            </div>
            <div className="flex flex-wrap gap-x-5 gap-y-1">
              {tog("Contact vérifié", "contacts")}
              {tog("Doctorat financé", "funded")}
              {tog(`Rémunération indiquée (${C.currency})`, "salary")}
              {cc === "fr" && tog("Thèses CIFRE", "cifre")}
              {tog("Mes favoris", "fav")}
              {favRegions.length > 0 && tog(`Mes ${cc === "fr" ? "régions" : "cantons"} favoris`, "mine")}
              {activeFilters > 0 && <button className="text-sm underline muted" onClick={() => set({ city: "", geo: "", sub: "", etab: "", domaine: "", langue: "", pub: "", dl: "", exp: "", ftype: "", contacts: false, funded: false, salary: false, cifre: false, fav: false, mine: false })}>Réinitialiser</button>}
            </div>
          </div>
        )}
      </div>

      {!offers && <p className="muted">Chargement…</p>}
      {offers && list.length === 0 && (
        <Empty title={`Aucune opportunité dans « ${CATEGORY_LABEL[cat]} »`}>
          {cat === "ouverte" ? <>Consultez les <button className="underline" onClick={() => setCat("prochaine")}>prochaines ouvertures</button>, les <button className="underline" onClick={() => setCat("programme")}>programmes doctoraux</button> ou écrivez aux <a className="underline" href={`#/${cc}/laboratoires`}>laboratoires</a>.</> : "Élargissez les filtres."}
        </Empty>
      )}
      {view === "cartes" ? (
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">{list.map((o) => <OfferCard key={o.id} o={o} />)}</div>
      ) : list.length > 0 && (
        <div className="card scroll-x">
          <table className="data min-w-[900px]">
            <thead><tr><th>Score</th><th>Intitulé</th><th>Établissement</th><th>Lieu</th><th>Date limite</th><th>Publication</th><th>Statut</th><th></th></tr></thead>
            <tbody>
              {list.map((o) => (
                <tr key={o.id} className="cursor-pointer" onClick={() => (window.location.hash = `/${cc}/offre/${o.id}`)}>
                  <td><ScoreBadge score={o.score.total} size="sm" /></td>
                  <td className="max-w-[340px]"><div className="font-semibold leading-snug">{o.title_fr && o.lang !== "fr" ? o.title_fr : o.title}</div>
                    <div className="flex gap-1 mt-1 flex-wrap">{o.is_new && <span className="chip chip-new">Nouvelle</span>}{o.cifre && <span className="chip">CIFRE</span>}</div></td>
                  <td className="max-w-[220px]">{o.institution}{o.lab && <div className="text-xs muted">{o.lab}</div>}</td>
                  <td>{o.city || <span className="nd">—</span>}{geoOf(o) && <div className="text-xs subtle">{geoOf(o)}</div>}</td>
                  <td><DeadlineChip o={o} /></td>
                  <td className="whitespace-nowrap">{fmtShort(o.date_published)}</td>
                  <td><StatusChip o={o} /></td>
                  <td><FavButton id={o.id} title={o.title} country={cc} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
