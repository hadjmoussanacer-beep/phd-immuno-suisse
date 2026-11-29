"""Génère docs/RAPPORT_SOURCES.md à partir des données de la dernière collecte, une section par pays."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"ch": "🇨🇭 Suisse", "fr": "🇫🇷 France"}
L = []
w = L.append
w("# Rapport des sources consultées – PhD Immuno Europe\n")
for cc in ("ch", "fr"):
    D = ROOT / "web" / "public" / "data" / cc
    if not (D / "meta.json").exists():
        continue
    src = json.loads((D / "sources.json").read_text(encoding="utf-8"))
    meta = json.loads((D / "meta.json").read_text(encoding="utf-8"))
    offers = json.loads((D / "offers.json").read_text(encoding="utf-8"))
    labs = json.loads((D / "labs.json").read_text(encoding="utf-8"))
    mf = ROOT / "collector" / ("manual_offers.json" if cc == "ch" else f"manual_offers_{cc}.json")
    manual = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else []
    c, cats = meta["counts"], meta.get("categories", {})
    w(f"## {NAMES[cc]}\n")
    w(f"Données générées le {meta['generated'][:16].replace('T', ' ')} UTC.\n")
    w(f"- Offres de doctorat ouvertes : **{cats.get('ouverte', 0)}** · à confirmer : {cats.get('a_confirmer', 0)}")
    w(f"- Programmes doctoraux : **{cats.get('programme', 0)}** · prochaines ouvertures : {cats.get('prochaine', 0)} · bourses et financements : {cats.get('financement', 0)}")
    w(f"- Thèses CIFRE : **{c.get('cifre', 0)}** · archives : {cats.get('archivee', 0)}")
    w(f"- Laboratoires recensés : **{c['labs']}** ({sum(1 for l in labs if l.get('status') == 'vérifié')} pages officielles confirmées)")
    w(f"- Contacts professionnels vérifiés : **{c['contacts_verified_offers']}** dans les offres, **{c['contacts_verified_labs']}** dans l'annuaire")
    w(f"- Responsables / directeurs de thèse identifiés : **{c.get('directors', 0)}**")
    w(f"- Sources surveillées automatiquement : **{c['sources_monitored']}** · non collectables : **{c['sources_not_collected']}**\n")
    w("### Sources surveillées automatiquement (toutes les heures)\n")
    w("| Source | Méthode | Dernier passage | Annonces lues | Offres retenues | État |")
    w("|---|---|---|---|---|---|")
    for m in src["monitored"]:
        etat = "OK" if m["ok"] else (("échec : " + (m["error"] or "")) if m["ok"] is False else "—")
        w(f"| [{m['name']}]({m['home']}) | {m['type']} | {(m['last_check'] or '—')[:16]} | {m['items'] if m['items'] is not None else '—'} | {m['offers_total']} | {etat} |")
    w("")
    if manual:
        w("### Appels, programmes et financements ajoutés par recherche ciblée (page officielle re-vérifiée)\n")
        for m in manual:
            w(f"- [{m['title']}]({m['url']}){' — ' + m['status_reason'] if m.get('status_reason') else ''}")
        w("")
    w("### Sources consultées mais non collectables automatiquement\n")
    w("| Source | Motif | Conseil |")
    w("|---|---|---|")
    for n in src["not_collected"]:
        w(f"| [{n['name']}]({n['home']}) | {n['reason']} | {n['advice']} |")
    w("")
    w("### Motifs d'exclusion automatique\n")
    for r in src["rejected_summary"]:
        w(f"- {r['reason']} : {r['c']}")
    w("")
    act = [o for o in offers if o.get("category") != "archivee"]
    geo = "region" if cc == "fr" else "canton_name"
    for label, key in [("Établissement", lambda o: [o["institution"]]), ("Région" if cc == "fr" else "Canton", lambda o: [o.get(geo) or "—"]), ("Domaine", lambda o: o["domains"])]:
        cnt = Counter(x for o in act for x in key(o))
        w(f"**{label}** : " + " · ".join(f"{k} ({v})" for k, v in cnt.most_common()))
        w("")
(ROOT / "docs" / "RAPPORT_SOURCES.md").write_text("\n".join(L), encoding="utf-8")
print("docs/RAPPORT_SOURCES.md écrit")
