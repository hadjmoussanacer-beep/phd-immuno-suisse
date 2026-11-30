"""Score de pertinence sur 100, critères transparents.

Chaque détail est typé : ok (point obtenu), missing (information absente de l'annonce — ce n'est PAS un défaut
de l'offre) ou unfavorable (critère réellement défavorable)."""
from __future__ import annotations

import datetime as dt


def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def compute(o: dict, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    crit = []

    # 1. Immunologie (40)
    rel = o.get("relevance") or {}
    p1 = int(rel.get("points", 0))
    det = []
    if rel.get("title_hit"):
        det.append({"kind": "ok", "text": "Thématique immunologique explicite dans l'intitulé"})
    if rel.get("terms"):
        det.append({"kind": "ok", "text": "Termes détectés : " + ", ".join(rel["terms"][:10])})
    if p1 < 20:
        det.append({"kind": "unfavorable", "text": "Lien avec l'immunologie indirect ou partiel"})
    crit.append({"key": "immuno", "label": "Correspondance avec l'immunologie", "points": p1, "max": 40, "details": det})

    # 2. Rémunération & contrat (20) — emploi postdoctoral rémunéré
    p2, det = 0, []
    if o.get("salary"):
        p2 += 10
        det.append({"kind": "ok", "text": "Salaire chiffré indiqué dans l'annonce"})
    elif o.get("funded") is False:
        det.append({"kind": "unfavorable", "text": "L'annonce évoque une absence de financement / bourse à obtenir"})
    else:
        det.append({"kind": "missing", "text": "Salaire non chiffré dans l'annonce (souvent selon la grille de l'établissement)"})
    if o.get("contract_type"):
        p2 += 5
        det.append({"kind": "ok", "text": "Type de contrat indiqué : " + str(o["contract_type"])[:80]})
    else:
        det.append({"kind": "missing", "text": "Type de contrat non précisé"})
    if o.get("duration") or o.get("start_date"):
        p2 += 5
        det.append({"kind": "ok", "text": "Durée du contrat ou date de prise de poste indiquée"})
    else:
        det.append({"kind": "missing", "text": "Durée et date de prise de poste non précisées"})
    crit.append({"key": "funding", "label": "Rémunération et conditions contractuelles", "points": p2, "max": 20, "details": det})

    # 3. Fraîcheur (15)
    det = []
    pub = _d(o.get("date_published"))
    ref = pub or _d(o.get("first_seen"))
    deadline = _d(o.get("deadline"))
    if deadline and deadline < today:
        p3 = 0
        det.append({"kind": "unfavorable", "text": f"Date limite dépassée ({deadline.isoformat()})"})
    elif ref:
        age = (today - ref).days
        p3 = 15 if age <= 7 else 12 if age <= 30 else 9 if age <= 60 else 6 if age <= 120 else 3
        det.append({"kind": "ok" if age <= 60 else "unfavorable",
                    "text": (f"Publiée il y a {age} j" if pub else f"Date de publication inconnue — détectée il y a {age} j par la veille")})
        if not pub:
            det.append({"kind": "missing", "text": "Date de publication non indiquée par la source"})
        if deadline:
            left = (deadline - today).days
            det.append({"kind": "ok", "text": f"Date limite dans {left} j"})
    else:
        p3 = 5
        det.append({"kind": "missing", "text": "Aucune date disponible"})
    crit.append({"key": "fresh", "label": "Fraîcheur de l'annonce", "points": p3, "max": 15, "details": det})

    # 4. Contacts (15)
    det = []
    cs = o.get("contacts") or []
    named = [c for c in cs if c.get("verified") and c.get("name") and c.get("email")]
    personal = [c for c in cs if c.get("verified") and c.get("email") and "adresse indiquée" not in (c.get("role") or "")]
    generic = [c for c in cs if c.get("verified") and c.get("email")]
    if named:
        p4 = 15
        det.append({"kind": "ok", "text": f"{len(named)} contact(s) nominatif(s) vérifié(s) sur la source officielle"})
    elif personal:
        p4 = 12
        det.append({"kind": "ok", "text": "Adresse e-mail personnelle vérifiée (nom non identifié avec certitude)"})
    elif generic:
        p4 = 8
        det.append({"kind": "ok", "text": "Seulement une adresse générique (RH / programme) vérifiée"})
    else:
        p4 = 0
        det.append({"kind": "missing", "text": "Aucun contact publié dans l'annonce (candidature via formulaire)"})
    crit.append({"key": "contacts", "label": "Disponibilité des contacts professionnels", "points": p4, "max": 15, "details": det})

    # 5. Qualité / exhaustivité (10)
    fields = {
        "lab": "laboratoire", "city": "ville", "description": "description", "missions": "missions",
        "requirements": "exigences", "languages": "langues", "deadline": "date limite", "start_date": "date de début",
        "duration": "durée du contrat", "date_published": "date de publication",
    }
    have = [lab for k, lab in fields.items() if o.get(k)]
    miss = [lab for k, lab in fields.items() if not o.get(k)]
    if not o.get("deadline") and o.get("deadline_note"):
        have.append("modalités de délai")
        if "date limite" in miss:
            miss.remove("date limite")
    p5 = round(10 * min(len(have), len(fields)) / len(fields))
    det = [{"kind": "ok", "text": "Renseigné : " + ", ".join(have)}] if have else []
    if miss:
        det.append({"kind": "missing", "text": "Non disponible : " + ", ".join(miss)})
    crit.append({"key": "quality", "label": "Qualité et exhaustivité des informations", "points": p5, "max": 10, "details": det})

    total = sum(c["points"] for c in crit)
    return {"total": total, "criteria": crit}
