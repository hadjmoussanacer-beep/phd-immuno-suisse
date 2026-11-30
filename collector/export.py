"""Exports JSON statiques lus par le site, SÉPARÉS PAR PAYS (data/ch/…, data/fr/…).

Pour la Suisse, une copie est aussi écrite à la racine de data/ (compatibilité avec l'application déjà installée)."""
from __future__ import annotations

import datetime as dt
import json
import shutil

from .common import COUNTRY_NAMES, WEB_DATA, now_iso, today, web_data
from .classify import publishable
from .pipeline import AGGREGATORS, is_aggregator_url
from .sources import SOURCES, SOURCES_NOT_COLLECTED

LIGHT_EXCLUDE = {"text_original", "text_fr", "relevance", "translation_hash"}

CATEGORY_LABELS = {
    "ouverte": "Emplois postdoctoraux vérifiés",
    "scientifique": "Emplois scientifiques pour docteurs (hors postdoc)",
    "a_verifier": "À vérifier",
    "archivee": "Archives (expirées ou pourvues)",
}


def _sources(cc):
    if cc == "fr":
        from .sources_fr import SOURCES_FR, SOURCES_NOT_COLLECTED_FR
        return SOURCES_FR, SOURCES_NOT_COLLECTED_FR
    return SOURCES, SOURCES_NOT_COLLECTED


def category(o: dict, status: str, td: dt.date) -> str:
    """Classement d'un emploi : une offre ambiguë ou insuffisamment vérifiée n'est jamais présentée comme vérifiée."""
    if status in ("archived", "closed", "expired"):
        return "archivee"
    if status == "uncertain" or o.get("review_reasons") or o.get("job_level") not in ("postdoc", "scientifique"):
        return "a_verifier"
    return "ouverte" if o.get("job_level") == "postdoc" else "scientifique"


def export_all(con, cc: str = "ch"):
    out_dir = web_data(cc)
    sources, not_collected = _sources(cc)
    names = {s["id"]: s["name"] for s in sources}
    names["manuel"] = "Recherche web ciblée (page officielle vérifiée)"
    legacy = cc == "ch"

    def w(name, obj):
        targets = [out_dir / name] + ([WEB_DATA / name] if legacy else [])
        for p in targets:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            tmp.replace(p)

    td = today()
    now = dt.datetime.now(dt.timezone.utc)
    rows = con.execute("SELECT * FROM offers").fetchall()
    srcs = {}
    for r in con.execute("SELECT offer_id, source_id, url, first_seen, last_seen FROM offer_sources"):
        srcs.setdefault(r["offer_id"], []).append({"id": r["source_id"], "name": names.get(r["source_id"], r["source_id"]),
                                                   "url": r["url"], "first_seen": r["first_seen"], "last_seen": r["last_seen"]})
    hist = {}
    for r in con.execute("SELECT offer_id, ts, change, details FROM offer_history ORDER BY id DESC"):
        hist.setdefault(r["offer_id"], [])
        if len(hist[r["offer_id"]]) < 15:
            hist[r["offer_id"]].append({"ts": r["ts"], "change": r["change"], "details": json.loads(r["details"] or "{}")})
    light, archive = [], []
    for d in [out_dir / "offers"] + ([WEB_DATA / "offers"] if legacy else []):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    blocked = 0
    for r in rows:
        o = json.loads(r["data"])
        if not publishable(o):  # garde-fou final : aucune offre de doctorat n'est jamais exportée
            blocked += 1
            continue
        lv = dt.datetime.fromisoformat(r["last_verified"])
        verified = r["status"] == "active" and (now - lv) < dt.timedelta(hours=48)
        o.setdefault("country", cc)
        o.setdefault("currency", "EUR" if cc == "fr" else "CHF")
        # lien officiel privilégié : page de l'établissement plutôt que l'agrégateur qui relaie l'annonce
        official = next((s["url"] for s in srcs.get(r["id"], []) if s["id"] not in AGGREGATORS and s["id"] != "manuel"
                         and not is_aggregator_url(s["url"])), None)
        if official and is_aggregator_url(o.get("url")):
            o["aggregator_url"], o["url"] = o.get("url"), official
        if official and (not o.get("apply_url") or is_aggregator_url(o.get("apply_url"))):
            o["apply_url"] = official
        o.update({
            "id": r["id"], "status": r["status"], "first_seen": r["first_seen"], "last_seen": r["last_seen"],
            "last_verified": r["last_verified"], "last_changed": r["last_changed"],
            "verification_status": "vérifiée" if verified else ("incertaine" if r["status"] in ("active", "uncertain") else r["status"]),
            "is_new": (td - dt.date.fromisoformat(r["first_seen"][:10])).days < 7,
            "source_links": srcs.get(r["id"], []),
            "history": hist.get(r["id"], []),
            "terms": (o.get("relevance") or {}).get("terms", []),
            "category": category(o, r["status"], td),
        })
        full = dict(o)
        lo = {k: v for k, v in o.items() if k not in LIGHT_EXCLUDE}
        for k in ("description", "missions", "requirements"):
            if lo.get(k):
                lo[k] = lo[k][:400]
        lo.pop("history", None)
        (archive if r["status"] in ("archived", "closed") else light).append(lo)
        w(f"offers/{r['id']}.json", full)
    light.sort(key=lambda x: (not x["is_new"], x["status"] != "active", -(x.get("score") or {}).get("total", 0)))
    archive.sort(key=lambda x: x.get("last_seen", ""), reverse=True)
    w("offers.json", light)
    w("archive.json", archive)

    last_run = con.execute("SELECT * FROM runs WHERE finished IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    st = {}
    for r in con.execute("SELECT * FROM source_status ORDER BY rowid"):
        d = dict(r)
        prev = st.get(r["source_id"], {})
        if d.get("state") == "ordinateur":  # passage GitHub sans appel : on garde le dernier résultat réel
            d = dict(prev, state_ci="ordinateur", ts=prev.get("ts") or r["ts"]) if prev else d
            st[r["source_id"]] = d
            continue
        d["last_success"] = r["ts"] if r["ok"] else prev.get("last_success")
        d["last_with_offers"] = r["ts"] if (r["ok"] and r["items"]) else prev.get("last_with_offers")
        if not d.get("state"):
            d["state"] = "inaccessible" if not r["ok"] else ("ok" if r["items"] else "aucune_offre")
        st[r["source_id"]] = d
    monitored = []
    for s in sources + [{"id": "manuel", "name": names["manuel"], "type": "verification", "home": None}]:
        d = st.get(s["id"], {})
        n_off = con.execute("SELECT COUNT(DISTINCT offer_id) c FROM offer_sources WHERE source_id=?", (s["id"],)).fetchone()["c"]
        monitored.append({"id": s["id"], "name": s["name"], "type": s["type"], "home": s.get("home") or s.get("url"),
                          "ok": bool(d.get("ok")) if d else None, "last_check": d.get("ts"), "last_success": d.get("last_success"),
                          "items": d.get("items"), "error": d.get("error"), "offers_total": n_off, "duration": d.get("duration"),
                          "state": d.get("state") or ("ok" if s["id"] == "manuel" else None), "detail": d.get("detail"),
                          "last_with_offers": d.get("last_with_offers"), "pc_only": bool(s.get("pc_only")) or d.get("state_ci") == "ordinateur"})
    errors = [dict(r) for r in con.execute("SELECT ts, source_id, url, message FROM errors ORDER BY id DESC LIMIT 60")]
    rej = con.execute("SELECT reason, COUNT(*) c FROM rejected GROUP BY reason ORDER BY c DESC LIMIT 15").fetchall()
    runs = [dict(r) for r in con.execute("SELECT id, started, finished, trigger, stats FROM runs ORDER BY id DESC LIMIT 30")]
    for r in runs:
        r["stats"] = json.loads(r["stats"] or "{}")
    w("sources.json", {"monitored": monitored, "not_collected": not_collected, "errors": errors,
                       "rejected_summary": [dict(r) for r in rej], "runs": runs})

    notes = [dict(r) | {"country": cc} for r in con.execute(
        "SELECT id, ts, type, offer_id, title, body, score FROM notifications ORDER BY ts DESC LIMIT 150")]
    w("notifications.json", notes)

    labs = [json.loads(r["data"]) | {"last_verified": r["last_verified"], "country": cc} for r in con.execute("SELECT * FROM labs")]
    labs.sort(key=lambda l: (l.get("institution") or "", l.get("name") or ""))
    w("labs.json", labs)

    active = [o for o in light if o["status"] in ("active", "uncertain")]
    cats = {k: sum(1 for o in light if o["category"] == k) for k in CATEGORY_LABELS}
    cats["archivee"] += len(archive)
    contacts_verified = sum(1 for o in active for c in o.get("contacts", []) if c.get("verified") and c.get("email"))
    lab_contacts = sum(1 for l in labs for c in l.get("contacts", []) if c.get("verified") and c.get("email"))
    directors = {(c.get("name") or "").lower() for o in active for c in o.get("contacts", [])
                 if c.get("name") and ("Directeur" in c.get("role", "") or "PI" in c.get("role", ""))}
    directors |= {(l.get("pi") or "").lower() for l in labs if l.get("pi") and l.get("pi_confirmed")}
    meta = {
        "country": cc, "country_name": COUNTRY_NAMES.get(cc, cc),
        "generated": now_iso(),
        "last_run": dict(last_run) if last_run else None,
        "categories": cats,
        "category_labels": CATEGORY_LABELS,
        "counts": {
            "active": len(active),
            "open": cats["ouverte"],
            "verified": sum(1 for o in active if o["verification_status"] == "vérifiée"),
            "new7": sum(1 for o in active if o["is_new"]),
            "to_verify": cats["a_verifier"],
            "scientist": cats["scientifique"],
            "blocked_by_guard": blocked,
            "purged": con.execute("SELECT COUNT(*) c FROM purged").fetchone()["c"],
            "with_contacts": sum(1 for o in active if any(c.get("email") for c in o.get("contacts", []))),
            "contacts_verified_offers": contacts_verified,
            "contacts_verified_labs": lab_contacts,
            "directors": len(directors - {""}),
            "labs": len(labs),
            "archived": len(archive),
            "sources_monitored": len(sources) + 1,
            "sources_not_collected": len(not_collected),
        },
    }
    if meta["last_run"] and meta["last_run"].get("stats"):
        meta["last_run"]["stats"] = json.loads(meta["last_run"]["stats"])
    w("meta.json", meta)
    # identifiants des offres de doctorat supprimées : le site efface les suivis correspondants
    w("purged.json", [r["id"] for r in con.execute("SELECT id FROM purged")])
