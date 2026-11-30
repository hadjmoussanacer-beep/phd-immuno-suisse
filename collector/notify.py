"""Diffusion des notifications : toast Windows (local), e-mail SMTP (optionnel), Web Push (optionnel).

Rien n'est envoyé sans configuration explicite (config.json ou variables d'environnement GitHub Actions)."""
from __future__ import annotations

import json
import logging
import os
import platform
import smtplib
import subprocess
from email.mime.text import MIMEText

from .common import load_config

log = logging.getLogger(__name__)


def _cfg():
    c = load_config()
    env = os.environ
    return {
        "site_url": env.get("SITE_URL") or c.get("site_url") or "http://localhost:8787/",
        "toast": c.get("windows_toast", True) and platform.system() == "Windows" and not env.get("GITHUB_ACTIONS"),
        "smtp": {
            "host": env.get("SMTP_HOST") or c.get("smtp", {}).get("host"),
            "port": int(env.get("SMTP_PORT") or c.get("smtp", {}).get("port") or 587),
            "user": env.get("SMTP_USER") or c.get("smtp", {}).get("user"),
            "password": env.get("SMTP_PASSWORD") or c.get("smtp", {}).get("password"),
            "to": env.get("ALERT_EMAIL_TO") or c.get("smtp", {}).get("to"),
        },
        "supabase_url": env.get("SUPABASE_URL") or c.get("supabase", {}).get("url"),
        # nouvelle clé secrète Supabase (sb_secret_…) : envoyée UNIQUEMENT dans l'en-tête « apikey » (ce n'est pas un JWT)
        "supabase_service_key": env.get("SUPABASE_SECRET_KEY") or c.get("supabase", {}).get("secret_key"),
        "vapid_private": env.get("VAPID_PRIVATE_KEY") or c.get("vapid", {}).get("private_key"),
        "vapid_subject": env.get("VAPID_SUBJECT") or c.get("vapid", {}).get("subject") or "mailto:alertes@example.invalid",
    }


def _toast(title: str, body: str):
    t = title.replace("'", "’")[:120]
    b = body.replace("'", "’")[:200]
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
        "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        f"$x.GetElementsByTagName('text').Item(0).AppendChild($x.CreateTextNode('{t}')) > $null;"
        f"$x.GetElementsByTagName('text').Item(1).AppendChild($x.CreateTextNode('{b}')) > $null;"
        "$n = [Windows.UI.Notifications.ToastNotification]::new($x);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Postdoc Immuno Europe').Show($n)"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=30)


def _email(cfg, notes):
    s = cfg["smtp"]
    if not (s["host"] and s["user"] and s["password"] and s["to"]):
        return False
    lines = [f"• {n['title']}\n  {n['body']}\n  {cfg['site_url']}#/offre/{n['offer_id']}\n" for n in notes]
    msg = MIMEText("Nouvelles alertes de la veille des emplois postdoctoraux en immunologie :\n\n" + "\n".join(lines), "plain", "utf-8")
    msg["Subject"] = f"[Postdoc Immuno] {len(notes)} alerte(s)"
    msg["From"] = s["user"]
    msg["To"] = s["to"]
    with smtplib.SMTP(s["host"], s["port"], timeout=30) as sm:
        sm.starttls()
        sm.login(s["user"], s["password"])
        sm.sendmail(s["user"], [s["to"]], msg.as_string())
    return True


def _prefs(cfg, h):
    """Préférences d'alerte par utilisateur (ligne « __prefs__ » de user_tracking ; défaut : tous pays)."""
    import requests

    r = requests.get(cfg["supabase_url"].rstrip("/") + "/rest/v1/user_tracking?item_id=eq.__prefs__&select=user_id,data", headers=h, timeout=30)
    return {row["user_id"]: (row.get("data") or {}) for row in (r.json() if r.ok else [])}


def _push(cfg, notes, cc="ch", con=None):
    """Web Push vers les abonnements Supabase, filtré par pays, régions/cantons favoris et score minimal."""
    if not (cfg["supabase_url"] and cfg["supabase_service_key"] and cfg["vapid_private"]):
        return False
    import requests
    from pywebpush import WebPushException, webpush

    h = {"apikey": cfg["supabase_service_key"]}
    r = requests.get(cfg["supabase_url"].rstrip("/") + "/rest/v1/push_subscriptions?select=id,user_id,subscription,min_score", headers=h, timeout=30)
    r.raise_for_status()
    subs = r.json()
    prefs = _prefs(cfg, h)
    geo = {}
    if con is not None:
        for row in con.execute("SELECT id, data FROM offers"):
            d = json.loads(row["data"])
            geo[row["id"]] = d.get("region") if cc == "fr" else d.get("canton_name")
    flag = "🇫🇷" if cc == "fr" else "🇨🇭"
    for sub in subs:
        p = prefs.get(sub.get("user_id"), {})
        if cc not in (p.get("countries") or ["ch", "fr"]):
            continue
        fav = set((p.get("regions") or {}).get(cc) or [])
        min_score = p.get("min_score", sub.get("min_score") or 0)
        mine = [n for n in notes if (n["type"] == "deadline" or (n.get("score") or 0) >= min_score)
                and (not fav or geo.get(n["offer_id"]) in fav)]
        if not mine:
            continue
        payload = {"title": f"{flag} " + (mine[0]["title"] if len(mine) == 1 else f"{len(mine)} nouvelles alertes postdoc immunologie"),
                   "body": mine[0]["body"] if len(mine) == 1 else " · ".join(n["title"][:60] for n in mine[:3]),
                   "url": f"#/{cc}/offre/{mine[0]['offer_id']}" if len(mine) == 1 else f"#/{cc}/nouveautes"}
        try:
            webpush(subscription_info=sub["subscription"], data=json.dumps(payload, ensure_ascii=False),
                    vapid_private_key=cfg["vapid_private"], vapid_claims={"sub": cfg["vapid_subject"]}, ttl=86400)
        except WebPushException as e:
            if e.response is not None and e.response.status_code in (404, 410):
                requests.delete(cfg["supabase_url"].rstrip("/") + f"/rest/v1/push_subscriptions?id=eq.{sub['id']}", headers=h, timeout=30)
            log.warning("Push : %s", e)
    return True


def sync_offers_supabase(con, cc: str | None = None):
    from .classify import publishable

    """Recopie les offres dans la table publique « offers » de Supabase (base de données en ligne)."""
    cfg = _cfg()
    if not (cfg["supabase_url"] and cfg["supabase_service_key"]):
        return False
    import requests

    h = {"apikey": cfg["supabase_service_key"],
         "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates"}
    rows = []
    for r in con.execute("SELECT id, status, data, first_seen FROM offers"):
        d = json.loads(r["data"])
        if not publishable(d):  # garde-fou : jamais d'offre de doctorat en ligne
            continue
        dl = d.get("deadline")
        rows.append({"id": r["id"], "status": r["status"], "title": d.get("title", "")[:500], "institution": d.get("institution"),
                     "deadline": dl if dl and len(dl) == 10 else None, "score": (d.get("score") or {}).get("total"),
                     "data": {k: v for k, v in d.items() if k not in ("text_original", "text_fr")} | {"country": d.get("country", "ch")},
                     "first_seen": r["first_seen"]})
    for i in range(0, len(rows), 200):
        resp = requests.post(cfg["supabase_url"].rstrip("/") + "/rest/v1/offers", headers=h, json=rows[i:i + 200], timeout=60)
        resp.raise_for_status()
    # suppression en ligne des offres retirées de la base de ce pays (offres de doctorat purgées, etc.)
    base = cfg["supabase_url"].rstrip("/") + "/rest/v1/offers"
    keep = {r["id"] for r in rows}
    cc = cc or "ch"
    online = requests.get(base + "?select=id,data->>country", headers={"apikey": cfg["supabase_service_key"]}, timeout=60)
    online.raise_for_status()
    stale = [r["id"] for r in online.json() if (r.get("country") or "ch") == cc and r["id"] not in keep]
    for i in range(0, len(stale), 50):
        ids = ",".join(stale[i:i + 50])
        d = requests.delete(base + f"?id=in.({ids})", headers={"apikey": cfg["supabase_service_key"]}, timeout=60)
        d.raise_for_status()
    if stale:
        log.info("Supabase : %d offre(s) retirée(s) de la table en ligne (%s)", len(stale), cc)
    return True


def dispatch(con, cc: str = "ch"):
    try:
        sync_offers_supabase(con, cc)
    except Exception as e:
        log.warning("Copie Supabase des offres : %r", e)
    cfg = _cfg()
    pending = [dict(r) for r in con.execute("SELECT * FROM notifications WHERE pushed=0 ORDER BY ts")]
    if not pending:
        return
    if cfg["toast"]:
        try:
            pays = "France" if cc == "fr" else "Suisse"
            n = dict(pending[0], title=f"[{pays}] " + pending[0]["title"]) if len(pending) == 1 else {"title": f"[{pays}] {len(pending)} nouvelles alertes postdoc immunologie",
                                                       "body": " · ".join(p["title"][:50] for p in pending[:3])}
            _toast(n["title"], n["body"])
        except Exception as e:
            log.warning("Toast Windows : %r", e)
    sent_mail = False
    try:
        sent_mail = _email(cfg, pending)
    except Exception as e:
        log.warning("E-mail : %r", e)
    try:
        _push(cfg, pending, cc, con)
    except Exception as e:
        log.warning("Web Push : %r", e)
    con.executemany("UPDATE notifications SET pushed=1, emailed=? WHERE id=?", [(int(sent_mail), p["id"]) for p in pending])
    con.commit()
