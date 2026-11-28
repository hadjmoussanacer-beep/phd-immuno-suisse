"""Exports JSON statiques lus par le site (local ou hébergé)."""
from __future__ import annotations

import datetime as dt
import json
import shutil

from .common import WEB_DATA, now_iso, today
from .sources import SOURCES, SOURCES_NOT_COLLECTED

LIGHT_EXCLUDE = {"text_original", "text_fr", "relevance", "translation_hash"}
SOURCE_NAMES = {s["id"]: s["name"] for s in SOURCES}
SOURCE_NAMES["manuel"] = "Recherche web ciblée (page officielle vérifiée)"


def _w(name, obj):
    p = WEB_DATA / name
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(p)


def export_all(con):
    td = today()
    now = dt.datetime.now(dt.timezone.utc)
    rows = con.execute("SELECT * FROM offers").fetchall()
    srcs = {}
    for r in con.execute("SELECT offer_id, source_id, url, first_seen, last_seen FROM offer_sources"):
        srcs.setdefault(r["offer_id"], []).append({"id": r["source_id"], "name": SOURCE_NAMES.get(r["source_id"], r["source_id"]),
                                                   "url": r["url"], "first_seen": r["first_seen"], "last_seen": r["last_seen"]})
    hist = {}
    for r in con.execute("SELECT offer_id, ts, change, details FROM offer_history ORDER BY id DESC"):
        hist.setdefault(r["offer_id"], [])
        if len(hist[r["offer_id"]]) < 15:
            hist[r["offer_id"]].append({"ts": r["ts"], "change": r["change"], "details": json.loads(r["details"] or "{}")})
    light, archive = [], []
    det_dir = WEB_DATA / "offers"
    if det_dir.exists():
        shutil.rmtree(det_dir)
    det_dir.mkdir(parents=True)
    for r in rows:
        o = json.loads(r["data"])
        lv = dt.datetime.fromisoformat(r["last_verified"])
        verified = r["status"] == "active" and (now - lv) < dt.timedelta(hours=48)
        o.update({
            "id": r["id"], "status": r["status"], "first_seen": r["first_seen"], "last_seen": r["last_seen"],
            "last_verified": r["last_verified"], "last_changed": r["last_changed"],
            "verification_status": "vérifiée" if verified else ("incertaine" if r["status"] in ("active", "uncertain") else r["status"]),
            "is_new": (td - dt.date.fromisoformat(r["first_seen"][:10])).days < 7,
            "source_links": srcs.get(r["id"], []),
            "history": hist.get(r["id"], []),
            "terms": (o.get("relevance") or {}).get("terms", []),
        })
        full = dict(o)
        lo = {k: v for k, v in o.items() if k not in LIGHT_EXCLUDE}
        for k in ("description", "missions", "requirements"):
            if lo.get(k):
                lo[k] = lo[k][:400]
        lo.pop("history", None)
        (archive if r["status"] in ("archived", "closed") else light).append(lo)
        _w(f"offers/{r['id']}.json", full)
    light.sort(key=lambda x: (not x["is_new"], x["status"] != "active", -(x.get("score") or {}).get("total", 0)))
    archive.sort(key=lambda x: x.get("last_seen", ""), reverse=True)
    _w("offers.json", light)
    _w("archive.json", archive)

    # sources
    last_run = con.execute("SELECT * FROM runs WHERE finished IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    st = {}
    for r in con.execute("SELECT * FROM source_status ORDER BY rowid"):
        d = dict(r)
        prev = st.get(r["source_id"], {})
        d["last_success"] = r["ts"] if r["ok"] else prev.get("last_success")
        st[r["source_id"]] = d
    monitored = []
    for s in SOURCES + [{"id": "manuel", "name": SOURCE_NAMES["manuel"], "type": "verification", "home": None}]:
        d = st.get(s["id"], {})
        n_off = con.execute("SELECT COUNT(DISTINCT offer_id) c FROM offer_sources WHERE source_id=?", (s["id"],)).fetchone()["c"]
        monitored.append({"id": s["id"], "name": s["name"], "type": s["type"], "home": s.get("home") or s.get("url"),
                          "ok": bool(d.get("ok")) if d else None, "last_check": d.get("ts"), "last_success": d.get("last_success"),
                          "items": d.get("items"), "error": d.get("error"), "offers_total": n_off,
                          "duration": d.get("duration")})
    errors = [dict(r) for r in con.execute("SELECT ts, source_id, url, message FROM errors ORDER BY id DESC LIMIT 60")]
    rej = con.execute("SELECT reason, COUNT(*) c FROM rejected GROUP BY reason ORDER BY c DESC LIMIT 15").fetchall()
    runs = [dict(r) for r in con.execute("SELECT id, started, finished, trigger, stats FROM runs ORDER BY id DESC LIMIT 30")]
    for r in runs:
        r["stats"] = json.loads(r["stats"] or "{}")
    _w("sources.json", {"monitored": monitored, "not_collected": SOURCES_NOT_COLLECTED, "errors": errors,
                        "rejected_summary": [dict(r) for r in rej], "runs": runs})

    # notifications
    notes = [dict(r) for r in con.execute("SELECT id, ts, type, offer_id, title, body, score FROM notifications ORDER BY ts DESC LIMIT 150")]
    _w("notifications.json", notes)

    # labs
    labs = [json.loads(r["data"]) | {"last_verified": r["last_verified"]} for r in con.execute("SELECT * FROM labs")]
    labs.sort(key=lambda l: (l.get("institution") or "", l.get("name") or ""))
    _w("labs.json", labs)

    active = [o for o in light if o["status"] in ("active", "uncertain")]
    contacts_verified = sum(1 for o in active for c in o.get("contacts", []) if c.get("verified") and c.get("email"))
    lab_contacts = sum(1 for l in labs for c in l.get("contacts", []) if c.get("verified") and c.get("email"))
    meta = {
        "generated": now_iso(),
        "last_run": dict(last_run) if last_run else None,
        "counts": {
            "active": len(active),
            "verified": sum(1 for o in active if o["verification_status"] == "vérifiée"),
            "new7": sum(1 for o in active if o["is_new"]),
            "with_contacts": sum(1 for o in active if any(c.get("email") for c in o.get("contacts", []))),
            "contacts_verified_offers": contacts_verified,
            "contacts_verified_labs": lab_contacts,
            "labs": len(labs),
            "archived": len(archive),
            "sources_monitored": len(SOURCES) + 1,
            "sources_not_collected": len(SOURCES_NOT_COLLECTED),
        },
    }
    if meta["last_run"] and meta["last_run"].get("stats"):
        meta["last_run"]["stats"] = json.loads(meta["last_run"]["stats"])
    _w("meta.json", meta)
