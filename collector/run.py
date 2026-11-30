"""Point d'entrée : python -m collector.run [--country ch|fr|all] [--trigger planifie] [--only id1,id2] [--no-translate]
                                         [--labs | --labs-only] [--sync-github utilisateur/depot]

Chaque pays est collecté indépendamment (base, verrou, sources, exports et notifications séparés) : une erreur sur une
source française n'affecte pas la Suisse, et inversement."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import re
import sys
import time
import traceback

from .common import COUNTRIES, DATA, WEB_DATA, now_iso, setup_logging


def _lock(cc):
    return DATA / ("collecte.lock" if cc == "ch" else f"collecte_{cc}.lock")


def update_fx(log):
    """Taux de change EUR/CHF de référence de la BCE (gratuit, sans clé), au plus une fois par jour."""
    p = WEB_DATA / "fx.json"
    try:
        if p.exists() and json.loads(p.read_text(encoding="utf-8")).get("fetched", "")[:10] == dt.date.today().isoformat():
            return
        from .common import Http
        r = Http(1).get("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml")
        rate = re.search(r"currency='CHF' rate='([0-9.]+)'", r.text)
        day = re.search(r"time='(\d{4}-\d{2}-\d{2})'", r.text)
        if rate:
            p.write_text(json.dumps({"eur_chf": float(rate.group(1)), "date": day.group(1) if day else None,
                                     "source": "Banque centrale européenne (taux de référence)", "fetched": now_iso()}), encoding="utf-8")
            log.info("Taux BCE EUR/CHF = %s (%s)", rate.group(1), day.group(1) if day else "?")
    except Exception as e:
        log.warning("Taux de change non mis à jour : %r", e)


def run_country(cc, a, log):
    lock = _lock(cc)
    if lock.exists() and time.time() - lock.stat().st_mtime < 3 * 3600:
        log.info("[%s] Collecte déjà en cours (verrou) — ignorée.", cc)
        return None
    lock.write_text(str(os.getpid()))
    try:
        from .pipeline import db
        labs_due = a.labs or a.labs_only
        if not labs_due:
            con = db(cc)
            row = con.execute("SELECT MIN(last_verified) m, COUNT(*) c FROM labs").fetchone()
            con.close()
            # re-vérification de l'annuaire tous les 7 jours
            labs_due = (row["c"] == 0) or bool(row["m"] and dt.datetime.fromisoformat(row["m"]) < dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7))
        if labs_due:
            from .labs import verify_labs
            verify_labs(cc)
        if a.labs_only:
            from .export import export_all
            export_all(db(cc), cc)
            return {"labs": "ok"}
        from .pipeline import run
        return run(trigger=a.trigger, only=[x for x in a.only.split(",") if x] or None,
                   do_translate=not a.no_translate, country=cc)
    finally:
        lock.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description="Collecte des emplois postdoctoraux en immunologie (Suisse, France)")
    ap.add_argument("--country", default="all", choices=["ch", "fr", "all"])
    ap.add_argument("--trigger", default="manuel")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-translate", action="store_true")
    ap.add_argument("--labs", action="store_true", help="vérifier aussi l'annuaire des laboratoires")
    ap.add_argument("--labs-only", action="store_true")
    ap.add_argument("--sync-github", default="", metavar="UTILISATEUR/DEPOT",
                    help="synchroniser les bases avec la branche data du dépôt (récupération avant, envoi après)")
    a = ap.parse_args()
    log = setup_logging()
    countries = list(COUNTRIES) if a.country == "all" else [a.country]
    if a.sync_github:
        from .ghsync import pull
        pull(a.sync_github)
    update_fx(log)
    results, failed = {}, []
    for cc in countries:
        try:
            results[cc] = run_country(cc, a, log)
        except Exception as e:  # un pays en échec n'arrête pas l'autre
            failed.append(cc)
            log.error("[%s] Collecte en échec : %r\n%s", cc, e, traceback.format_exc())
    if a.sync_github:
        from .ghsync import push
        push(a.sync_github)
    print(json.dumps(results, ensure_ascii=False, default=str))
    return 1 if failed and len(failed) == len(countries) else 0


if __name__ == "__main__":
    logging.captureWarnings(True)
    sys.exit(main())
