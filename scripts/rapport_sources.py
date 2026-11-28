"""Génère docs/RAPPORT_SOURCES.md à partir des données de la dernière collecte."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "web" / "public" / "data"
src = json.loads((D / "sources.json").read_text(encoding="utf-8"))
meta = json.loads((D / "meta.json").read_text(encoding="utf-8"))
offers = json.loads((D / "offers.json").read_text(encoding="utf-8"))
labs = json.loads((D / "labs.json").read_text(encoding="utf-8"))
manual = json.loads((ROOT / "collector" / "manual_offers.json").read_text(encoding="utf-8"))

L = []
w = L.append
w("# Rapport des sources consultées\n")
w(f"Généré automatiquement le {meta['generated'][:16].replace('T', ' ')} UTC à partir de la dernière collecte.\n")
c = meta["counts"]
w("## Synthèse\n")
w(f"- Offres et appels actifs recensés : **{c['active']}** (dont {c['verified']} vérifiés dans les 48 h)")
w(f"- Postes en laboratoire : {sum(1 for o in offers if o['kind'] == 'offre' and o['status'] in ('active', 'uncertain'))} · programmes doctoraux : {sum(1 for o in offers if o['kind'] == 'programme' and o['status'] in ('active', 'uncertain'))}")
w(f"- Statut incertain : {sum(1 for o in offers if o['status'] == 'uncertain')} · archivées : {c['archived']}")
w(f"- Laboratoires dans l'annuaire : **{c['labs']}** ({sum(1 for l in labs if l['status'] == 'vérifié')} pages officielles confirmées)")
w(f"- Contacts professionnels vérifiés (e-mail relevé sur la source) : **{c['contacts_verified_offers']}** dans les offres, **{c['contacts_verified_labs']}** dans l'annuaire")
w(f"- Sources surveillées automatiquement : **{c['sources_monitored']}** · sources documentées non collectables : {c['sources_not_collected']}\n")

w("## Sources surveillées automatiquement (toutes les heures)\n")
w("| Source | Méthode | Dernier passage | Annonces lues | Offres retenues | État |")
w("|---|---|---|---|---|---|")
for m in src["monitored"]:
    w(f"| [{m['name']}]({m['home']}) | {m['type']} | {(m['last_check'] or '—')[:16]} | {m['items'] if m['items'] is not None else '—'} | {m['offers_total']} | {'OK' if m['ok'] else ('échec : ' + (m['error'] or '')) if m['ok'] is False else '—'} |")
w("")
w("## Offres et appels ajoutés par recherche web ciblée (page officielle re-vérifiée à chaque passage)\n")
for m in manual:
    w(f"- [{m['title']}]({m['url']}){' — statut incertain : ' + m['status_reason'] if m.get('status_hint') else ''}")
w("")
w("## Sources consultées mais non collectables automatiquement\n")
w("Aucune protection n'a été contournée ; ces sources doivent être consultées manuellement. L'exhaustivité ne peut donc pas être garantie.\n")
w("| Source | Motif | Conseil |")
w("|---|---|---|")
for n in src["not_collected"]:
    w(f"| [{n['name']}]({n['home']}) | {n['reason']} | {n['advice']} |")
w("")
w("## Pistes vérifiées et écartées lors de la recherche initiale (28/11/2026)\n")
w("Annonces trouvées via moteurs de recherche ou agrégateurs, mais **fermées** sur la source officielle au moment de la vérification (HTTP 404/410 ou « poste pourvu ») ou dont la date limite était passée — non présentées comme ouvertes :\n")
for t in [
    "UZH – PhD position in mucosal immunology research (Leibundgut lab) : HTTP 410 sur jobs.uzh.ch",
    "Inselspital – PhD or MD-PhD position in human skin immunology : « Die Stelle ist nicht mehr online » (HTTP 410)",
    "Inselspital – PhD position in pediatric allergy research : HTTP 410",
    "Inselspital/DBMR – PhD Student in Therapeutic Cancer Vaccines and Tumor Immunology : vacance fermée (prospective.ch 404)",
    "Université de Berne – PhD student position (cancer immunology / leukemia stem cells, DBMR) : HTTP 410",
    "Université de Bâle – PhD Peripheral Neuroscience and Neuroimmunology (Dixon lab) : date limite 27/11/2026 dépassée",
    "Université de Bâle – PhD Translational Tumor Immunology (Binder/Adamo) : date limite 15/11/2026 dépassée",
    "UZH Institute of Medical Virology – PhD Studentship in Molecular Immunology (Hale lab) : date limite 01/05/2026 dépassée",
    "Biozentrum Bâle – PhD Fellowships Winter Call 2026/27 : clôturé le 18/10/2026 (appel d'été 2027 suivi)",
    "LSZGS Zurich – tour du 01/11/2026 clôturé (tour du 01/05/2027 suivi)",
    "UNIL – PhD Program Cancer and Immunology : pages de candidature introuvables (HTTP 404) au moment de la vérification",
]:
    w(f"- {t}")
w("")
w("## Motifs d'exclusion automatique (cumul)\n")
for r in src["rejected_summary"]:
    w(f"- {r['reason']} : {r['c']}")
w("")
w("## Répartition des offres actives\n")
act = [o for o in offers if o["status"] in ("active", "uncertain")]
for label, key in [("Établissement", lambda o: [o["institution"]]), ("Canton", lambda o: [o.get("canton_name") or "—"]), ("Domaine", lambda o: o["domains"])]:
    cnt = Counter(x for o in act for x in key(o))
    w(f"**{label}** : " + " · ".join(f"{k} ({v})" for k, v in cnt.most_common()))
    w("")
(ROOT / "docs" / "RAPPORT_SOURCES.md").write_text("\n".join(L), encoding="utf-8")
print("docs/RAPPORT_SOURCES.md écrit")
