import { Flag } from "../components/Flag";
import { useMemo, useState } from "react";
import { useLabs, useMeta, useOffers } from "../lib/data";
import { COUNTRY, COUNTRIES, lastCountry, type CC } from "../lib/country";
import { norm } from "../lib/format";
import { useStore } from "../lib/store";
import { exportXlsxCountries } from "../lib/exporter";
import { Icon } from "../components/ui";
import { OfferCard } from "../components/OfferCard";

function CountryCard({ cc, version }: { cc: CC; version: number }) {
  const { data: meta } = useMeta(cc, version);
  const c = COUNTRY[cc];
  const n = meta?.counts;
  return (
    <a href={`#/${cc}`} className="card p-6 no-underline text-inherit hover:shadow-lg transition flex flex-col gap-4" style={{ borderTop: `5px solid ${c.accent}` }}>
      <div className="flex items-center gap-3">
        <span className="text-5xl leading-none" aria-hidden><Flag cc={cc} size={46} /></span>
        <div>
          <div className="text-xs font-semibold uppercase tracking-wide subtle">Espace</div>
          <h2 className="text-xl font-bold leading-tight">{c.long}</h2>
        </div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
        {[["Emplois vérifiés", n?.open], ["À vérifier", n?.to_verify], ["Nouvelles (7 j)", n?.new7], ["Laboratoires", n?.labs]].map(([l, v]) => (
          <div key={l as string} className="rounded-xl p-3" style={{ background: c.accentSoft }}>
            <div className="text-2xl font-bold tabular-nums" style={{ color: c.accent }}>{v ?? "…"}</div>
            <div className="text-[11px] font-semibold text-[#3b4a52] leading-tight mt-0.5">{l}</div>
          </div>
        ))}
      </div>
      <span className="btn self-start text-white !border-transparent" style={{ background: c.accent }}>Entrer dans l'espace {c.name} →</span>
    </a>
  );
}

function SearchBoth({ version }: { version: number }) {
  const [q, setQ] = useState("");
  const ch = useOffers("ch", version).data || [];
  const fr = useOffers("fr", version).data || [];
  const res = useMemo(() => {
    const qq = norm(q.trim());
    if (qq.length < 3) return null;
    const f = (l: typeof ch) => l.filter((o) => norm([o.title, o.title_fr, o.institution, o.lab, o.city, o.region, o.domains.join(" ")].join(" ")).includes(qq));
    return { ch: f(ch), fr: f(fr) };
  }, [q, ch, fr]);
  return (
    <section className="card p-4 sm:p-5 grid gap-4">
      <div>
        <h2 className="font-semibold">Rechercher dans les deux pays</h2>
        <p className="text-sm muted">Les résultats restent présentés séparément, pays par pays.</p>
      </div>
      <div className="relative">
        <Icon name="search" size={17} className="absolute left-3 top-1/2 -translate-y-1/2 subtle" />
        <input className="field !pl-9" placeholder="Ex. lymphocytes T, vaccin, neuro-immunologie, Lyon…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Recherche dans les deux pays" />
      </div>
      {res && COUNTRIES.map((cc) => (
        <div key={cc} className="grid gap-2">
          <h3 className="font-semibold flex items-center gap-2" style={{ color: COUNTRY[cc].accent }}><Flag cc={cc} /> {COUNTRY[cc].name} · {res[cc].length} résultat{res[cc].length > 1 ? "s" : ""}</h3>
          {res[cc].length === 0 ? <p className="text-sm nd">Aucun résultat.</p> : (
            <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">{res[cc].slice(0, 6).map((o) => <OfferCard key={o.id} o={o} />)}</div>
          )}
          {res[cc].length > 6 && <a className="text-sm underline" href={`#/${cc}/offres?q=${encodeURIComponent(q)}`}>Voir les {res[cc].length} résultats en {COUNTRY[cc].name}</a>}
        </div>
      ))}
    </section>
  );
}

export default function Home({ version }: { version: number }) {
  const last = lastCountry();
  const { tracking } = useStore();
  const ch = useOffers("ch", version).data;
  const fr = useOffers("fr", version).data;
  const labsCh = useLabs("ch", version).data;
  const labsFr = useLabs("fr", version).data;
  return (
    <div className="grid gap-5 max-w-5xl mx-auto">
      <div className="text-center pt-2">
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">Trouver un emploi postdoctoral en immunologie</h1>
        <p className="muted mt-1">Emplois de chercheur·e après le doctorat (postdoc, research scientist) en Suisse et en France. Choisissez votre pays : les deux espaces sont strictement séparés.</p>
        {last && (
          <a href={`#/${last}`} className="btn mt-3" style={{ borderColor: COUNTRY[last].accent, color: COUNTRY[last].accent }}>
            <Flag cc={last} /> Reprendre dans l'espace {COUNTRY[last].name}
          </a>
        )}
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        {COUNTRIES.map((cc) => <CountryCard key={cc} cc={cc} version={version} />)}
      </div>
      <SearchBoth version={version} />
      <div className="flex flex-wrap gap-2 justify-center text-sm">
        <button className="btn btn-sm" disabled={!ch || !fr} onClick={() => exportXlsxCountries({ ch: ch || [], fr: fr || [] }, { ch: labsCh || [], fr: labsFr || [] }, tracking)}>
          <Icon name="download" size={15} /> Exporter les deux pays (Excel, un onglet par pays)
        </button>
        <a className="btn btn-sm" href="#/parametres"><Icon name="settings" size={15} /> Compte & alertes</a>
      </div>
    </div>
  );
}
