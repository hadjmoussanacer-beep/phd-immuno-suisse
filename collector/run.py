"""Point d'entrée : python -m collector.run [--trigger planifie] [--only uzh,ethz] [--no-translate] [--labs]"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from .common import DATA, setup_logging

LOCK = DATA / "collecte.lock"


def main():
    ap = argparse.ArgumentParser(description="Collecte des offres de doctorat en immunologie en Suisse")
    ap.add_argument("--trigger", default="manuel")
    ap.add_argument("--only", default="")
    ap.add_argument("--no-translate", action="store_true")
    ap.add_argument("--labs", action="store_true", help="vérifier aussi l'annuaire des laboratoires")
    ap.add_argument("--labs-only", action="store_true")
    ap.add_argument("--sync-github", default="", metavar="UTILISATEUR/DEPOT",
                    help="synchroniser la base avec la branche data du dépôt (récupération avant, envoi après)")
    a = ap.parse_args()
    log = setup_logging()
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 3 * 3600:
        log.info("Une collecte est déjà en cours (verrou %s) — abandon.", LOCK)
        return 0
    LOCK.write_text(str(os.getpid()))
    if a.sync_github:
        from .ghsync import pull
        pull(a.sync_github)
    try:
        labs_due = a.labs or a.labs_only
        if not labs_due:
            # re-vérification automatique de l'annuaire des laboratoires tous les 7 jours
            from .pipeline import db
            con = db()
            row = con.execute("SELECT MIN(last_verified) m, COUNT(*) c FROM labs").fetchone()
            con.close()
            import datetime as dt
            labs_due = (row["c"] == 0) or (row["m"] and dt.datetime.fromisoformat(row["m"]) < dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7))
        if labs_due:
            from .labs import verify_labs
            verify_labs()
        if not a.labs_only:
            from .pipeline import run
            t = run(trigger=a.trigger, only=[x for x in a.only.split(",") if x] or None, do_translate=not a.no_translate)
            print(json.dumps(t, ensure_ascii=False))
        else:
            from .export import export_all
            from .pipeline import db
            con = db()
            export_all(con)
        if a.sync_github:
            from .ghsync import push
            push(a.sync_github)
    finally:
        LOCK.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
