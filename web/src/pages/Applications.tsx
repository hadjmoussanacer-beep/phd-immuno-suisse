import { Flag } from "../components/Flag";
import { useMemo, useRef, useState } from "react";
import { useArchive, useLabs, useOffers } from "../lib/data";
import { fmtShort } from "../lib/format";
import { APP_STATUSES, needsFollowup, useStore } from "../lib/store";
import { exportBackup, exportCsv, exportXlsx } from "../lib/exporter";
import type { Tracking } from "../lib/types";
import { Empty, Icon, Tabs } from "../components/ui";
import { COUNTRY, type CC } from "../lib/country";

const PIPE = ["intéressante", "à préparer", "contact sollicité", "candidature envoyée", "entretien", "réponse positive", "refus"] as const;

export default function Applications({ cc, version }: { cc: CC; version: number }) {
  const { data: offers } = useOffers(cc, version);
  const { data: archive } = useArchive(cc, version);
  const { data: labs } = useLabs(cc, version);
  const { tracking, replaceAll, update } = useStore();
  const [tab, setTab] = useState<"tout" | "favoris" | "relances" | "entretiens">("tout");
  const file = useRef<HTMLInputElement>(null);

  const rows = useMemo(() => {
    const allOffers = [...(offers || []), ...(archive || [])];
    return Object.entries(tracking)
      .filter(([id, t]) => id !== "__prefs__" && (t.favorite || (t.status && t.status !== "aucun") || t.notes || t.applied_at || t.contacted_at))
      .map(([id, t]) => {
        const isLab = id.startsWith("lab:");
        const o = isLab ? null : allOffers.find((x) => x.id === id);
        const l = isLab ? (labs || []).find((x) => `lab:${x.id}` === id) : null;
        const here = !!(o || l);
        if (t.country ? t.country !== cc : !(here || cc === "ch")) return null;
        return { id, t, title: o?.title_fr || o?.title || l?.name || t.title || id, sub: o ? `${o.institution}${o.deadline ? ` · limite ${fmtShort(o.deadline)}` : ""}` : l ? `Candidature spontanée · ${l.institution}` : "Offre archivée", href: isLab ? `#/${cc}/laboratoire/${id.slice(4)}` : `#/${cc}/offre/${id}`, closed: o ? !["active", "uncertain"].includes(o.status) : false };
      })
      .filter((r): r is NonNullable<typeof r> => r !== null)
      .sort((a, b) => (b.t.updated_at || "").localeCompare(a.t.updated_at || ""));
  }, [tracking, offers, archive, labs]);

  const filtered = rows.filter((r) => tab === "tout" || (tab === "favoris" && r.t.favorite) || (tab === "relances" && needsFollowup(r.t)) || (tab === "entretiens" && (r.t.interviews?.length || r.t.status === "entretien")));
  const counts = Object.fromEntries(PIPE.map((s) => [s, rows.filter((r) => r.t.status === s).length]));

  async function importBackup(f: File) {
    const data = JSON.parse(await f.text()) as Record<string, Tracking>;
    if (confirm(`Importer ${Object.keys(data).length} élément(s) ? Les données actuelles seront fusionnées (les plus récentes l'emportent).`)) {
      const merged = { ...tracking };
      for (const [k, v] of Object.entries(data)) if (!merged[k] || (merged[k].updated_at || "") < (v.updated_at || "")) merged[k] = v;
      replaceAll(merged);
    }
  }

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap justify-between items-end gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight"><Flag cc={cc} /> Mes candidatures – {COUNTRY[cc].name}</h1>
          <p className="text-sm muted">Favoris, contacts sollicités, candidatures envoyées, réponses, entretiens et relances.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-sm" onClick={() => exportXlsx((offers || []).filter((o) => tracking[o.id]), labs || [], tracking)}><Icon name="download" size={15} /> Excel (mes offres)</button>
          <button className="btn btn-sm" onClick={() => exportCsv("offres", (offers || []).filter((o) => tracking[o.id]), labs || [], tracking)}><Icon name="download" size={15} /> CSV</button>
          <button className="btn btn-sm" onClick={() => exportBackup(tracking)}><Icon name="archive" size={15} /> Sauvegarde</button>
          <button className="btn btn-sm" onClick={() => file.current?.click()}>Importer</button>
          <input ref={file} type="file" accept="application/json" hidden onChange={(e) => e.target.files?.[0] && importBackup(e.target.files[0])} />
        </div>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
        {PIPE.map((s) => (
          <div key={s} className="card p-3"><div className="text-[11px] uppercase tracking-wide font-semibold subtle">{s}</div><div className="text-2xl font-bold tabular-nums">{counts[s]}</div></div>
        ))}
      </div>
      <Tabs value={tab} onChange={setTab} items={[
        { v: "tout", label: "Tout", count: rows.length },
        { v: "favoris", label: "Favoris", count: rows.filter((r) => r.t.favorite).length },
        { v: "relances", label: "À relancer", count: rows.filter((r) => needsFollowup(r.t)).length },
        { v: "entretiens", label: "Entretiens", count: rows.filter((r) => r.t.interviews?.length || r.t.status === "entretien").length },
      ]} />
      {filtered.length === 0 ? (
        <Empty title="Rien à afficher ici">Ajoutez des offres en favori (étoile) ou mettez à jour le statut d'une candidature depuis sa fiche.</Empty>
      ) : (
        <div className="card scroll-x">
          <table className="data min-w-[860px]">
            <thead><tr><th>Offre / laboratoire</th><th>Étape</th><th>Contact</th><th>Envoyée</th><th>Réponse</th><th>Relance</th><th>Notes</th></tr></thead>
            <tbody>
              {filtered.map((r) => (
                <tr key={r.id}>
                  <td className="max-w-[320px]">
                    <a href={r.href} className="font-semibold hover:underline">{r.t.favorite && "★ "}{r.title}</a>
                    <div className="text-xs muted">{r.sub}{r.closed && " · offre fermée"}</div>
                  </td>
                  <td>
                    <select className="field !min-h-[34px] !py-1 !text-sm" value={r.t.status || "aucun"} onChange={(e) => update(r.id, { status: e.target.value as Tracking["status"] })}>
                      {APP_STATUSES.map((s) => <option key={s}>{s}</option>)}
                    </select>
                  </td>
                  <td className="whitespace-nowrap">{fmtShort(r.t.contacted_at)}</td>
                  <td className="whitespace-nowrap">{fmtShort(r.t.applied_at)}</td>
                  <td className="max-w-[180px]">{r.t.response || <span className="nd">—</span>}</td>
                  <td>{needsFollowup(r.t) ? <span className="chip chip-warn">À relancer</span> : r.t.followup_at ? fmtShort(r.t.followup_at) : <span className="nd">—</span>}</td>
                  <td className="max-w-[240px] text-xs muted">{r.t.notes?.slice(0, 140) || ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
