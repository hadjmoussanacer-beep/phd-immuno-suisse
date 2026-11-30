import { Flag } from "../components/Flag";
import { useMeta, useSources } from "../lib/data";
import { ago, fmtDate } from "../lib/format";
import { Icon, Section } from "../components/ui";
import { RefreshButton } from "../components/Layout";
import { COUNTRY, type CC } from "../lib/country";

export default function Sources({ cc, version, onRefreshed }: { cc: CC; version: number; onRefreshed: () => void }) {
  const { data: s } = useSources(cc, version);
  const { data: meta } = useMeta(cc, version);
  if (!s) return <p className="muted">Chargement…</p>;
  const ok = s.monitored.filter((m) => m.ok).length;
  const down = s.monitored.filter((m) => m.state === "inaccessible").length;
  const STATE: Record<string, [string, string]> = {
    ok: ["chip chip-ok", "Annonces lues"],
    aucune_offre: ["chip chip-info", "Accessible – aucune offre pertinente"],
    aucune_annonce: ["chip chip-warn", "Accessible – aucune annonce listée"],
    inaccessible: ["chip chip-bad", "Inaccessible"],
  };
  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap justify-between items-end gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Sources & collecte – {COUNTRY[cc].name}</h1>
          <p className="text-sm muted">
            {s.monitored.length} sources surveillées ({ok} consultées avec succès lors du dernier passage{down ? `, ${down} inaccessible${down > 1 ? "s" : ""}` : ""}) · collecte toutes les heures · dernière exécution {fmtDate(meta?.last_run?.finished, true)}.
          </p>
        </div>
        <RefreshButton onDone={onRefreshed} />
      </div>

      <Section title="Sources surveillées automatiquement">
        <div className="scroll-x">
          <table className="data min-w-[760px]">
            <thead><tr><th>Source</th><th>Méthode</th><th>Dernier passage</th><th>Dernière collecte réussie</th><th>Annonces lues</th><th>Offres retenues (total)</th><th>État</th></tr></thead>
            <tbody>
              {s.monitored.map((m) => (
                <tr key={m.id}>
                  <td>{m.home ? <a className="font-semibold hover:underline" href={m.home} target="_blank" rel="noreferrer">{m.name}</a> : <b>{m.name}</b>}</td>
                  <td className="text-xs muted">{{ prospective: "API JSON publique (prospective.ch)", workday: "API JSON publique (Workday)", html_list: "Page de liste HTML", pdf_links: "Annonces PDF", page_sections: "Page de projets", verification: "Re-vérification des pages officielles" }[m.type] || m.type}</td>
                  <td className="whitespace-nowrap">{m.last_check ? ago(m.last_check) : "—"}</td>
                  <td className="whitespace-nowrap">{m.last_success ? fmtDate(m.last_success, true) : "—"}</td>
                  <td className="tabular-nums">{m.items ?? "—"}</td>
                  <td className="tabular-nums">{m.offers_total}</td>
                  <td>{m.state && STATE[m.state] ? <span className={STATE[m.state][0]} title={m.detail || m.error || ""}>{m.state === "ok" && <Icon name="check" size={12} />} {STATE[m.state][1]}</span> : m.ok ? <span className="chip chip-ok"><Icon name="check" size={12} /> OK</span> : m.ok === false ? <span className="chip chip-bad" title={m.error || ""}>Échec</span> : <span className="chip">—</span>}
                    {m.pc_only && <div className="text-xs muted mt-1 max-w-[260px]">Collectée par l'ordinateur (refusée aux serveurs GitHub)</div>}
                    {m.state === "aucune_annonce" && m.detail && <div className="text-xs muted mt-1 max-w-[260px]">{m.detail}</div>}
                    {m.error && <div className="text-xs text-[var(--color-bad)] mt-1 max-w-[260px]">{m.error}</div>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section title="Sources consultées mais non collectables automatiquement">
        <p className="text-sm muted mb-3">Ces plateformes bloquent les robots, interdisent la collecte dans leurs conditions d'utilisation ou n'exposent pas leurs annonces sans JavaScript. Conformément aux règles du projet, aucune protection n'est contournée : consultez-les manuellement (liens directs ci-dessous). L'exhaustivité ne peut donc pas être garantie.</p>
        <ul className="grid md:grid-cols-2 gap-3">
          {s.not_collected.map((n) => (
            <li key={n.id} className="rounded-xl border hair p-3 text-sm">
              <a className="font-semibold hover:underline" href={n.home} target="_blank" rel="noreferrer">{n.name} <Icon name="ext" size={13} className="inline" /></a>
              <p className="muted mt-1">{n.reason}</p>
              {n.advice && n.advice !== "—" && <p className="text-xs subtle mt-1">Conseil : {n.advice}</p>}
            </li>
          ))}
        </ul>
      </Section>

      <div className="grid lg:grid-cols-2 gap-4">
        <Section title="Historique des collectes">
          <div className="scroll-x">
            <table className="data">
              <thead><tr><th>Début</th><th>Déclencheur</th><th>Sources OK</th><th>Nouvelles</th><th>Requêtes</th></tr></thead>
              <tbody>
                {s.runs.map((r) => (
                  <tr key={r.id}><td className="whitespace-nowrap">{fmtDate(r.started, true)}</td><td>{r.trigger}</td><td>{r.stats.sources_ok ?? "—"}/{(r.stats.sources_ok ?? 0) + (r.stats.sources_ko ?? 0)}</td><td>{r.stats.new ?? "—"}</td><td>{r.stats.requests ?? "—"}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
        <Section title="Journal des erreurs de collecte">
          {s.errors.length === 0 ? <p className="text-sm nd">Aucune erreur enregistrée.</p> : (
            <ul className="grid gap-2 text-sm max-h-[420px] overflow-y-auto">
              {s.errors.map((e, i) => (
                <li key={i} className="border-b hair pb-2"><div className="flex gap-2"><span className="subtle whitespace-nowrap">{ago(e.ts)}</span><b>{e.source_id}</b></div><div className="muted break-all">{e.message}</div>{e.url && <div className="text-xs subtle break-all">{e.url}</div>}</li>
              ))}
            </ul>
          )}
          {s.rejected_summary.length > 0 && (
            <div className="mt-4">
              <h3 className="text-sm font-semibold mb-2">Annonces écartées (motifs)</h3>
              <ul className="text-sm grid gap-1">{s.rejected_summary.map((r) => <li key={r.reason} className="flex justify-between gap-3"><span className="muted">{r.reason}</span><b className="tabular-nums">{r.c}</b></li>)}</ul>
            </div>
          )}
        </Section>
      </div>
    </div>
  );
}
