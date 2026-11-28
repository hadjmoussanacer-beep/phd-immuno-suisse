"""Synchronisation de la base SQLite locale avec la base en ligne (branche « data » du dépôt GitHub).

Utilisé par la tâche horaire du PC (option --sync-github) : avant la collecte, on récupère la base en ligne (source de
référence) ; après, on la renvoie. Ainsi les sources que GitHub Actions ne peut pas joindre (limitation de requêtes
sur les serveurs partagés) alimentent quand même le site en ligne lorsque le PC est allumé."""
from __future__ import annotations

import logging
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import requests

from .common import DB_PATH, USER_AGENT, now_iso

log = logging.getLogger(__name__)


def _latest_run(path: Path) -> str:
    try:
        con = sqlite3.connect(path)
        r = con.execute("SELECT MAX(started) FROM runs WHERE finished IS NOT NULL").fetchone()
        con.close()
        return r[0] or ""
    except Exception:
        return ""


def pull(repo: str) -> bool:
    url = f"https://api.github.com/repos/{repo}/contents/phd_immuno.sqlite?ref=data"
    try:
        r = requests.get(url, headers={"Accept": "application/vnd.github.raw", "User-Agent": USER_AGENT}, timeout=60)
        if r.status_code != 200 or not r.content.startswith(b"SQLite format 3"):
            log.warning("Base en ligne non récupérée (HTTP %s)", r.status_code)
            return False
        tmp = DB_PATH.with_suffix(".remote")
        tmp.write_bytes(r.content)
        if _latest_run(tmp) >= _latest_run(DB_PATH):
            shutil.copyfile(tmp, DB_PATH)
            log.info("Base en ligne récupérée (plus récente que la base locale)")
        tmp.unlink(missing_ok=True)
        return True
    except Exception as e:
        log.warning("Synchronisation (récupération) impossible : %r", e)
        return False


def push(repo: str) -> bool:
    if not DB_PATH.exists():
        return False
    d = Path(tempfile.mkdtemp(prefix="phd-data-"))
    try:
        shutil.copyfile(DB_PATH, d / "phd_immuno.sqlite")
        git = shutil.which("git") or "git"
        kw = dict(cwd=d, capture_output=True, text=True, timeout=120)
        subprocess.run([git, "init", "-q", "-b", "data"], **kw)
        subprocess.run([git, "add", "phd_immuno.sqlite"], **kw)
        subprocess.run([git, "-c", "user.name=collecte-pc", "-c", "user.email=collecte-pc@users.noreply.github.com",
                        "commit", "-qm", f"Base de données (PC) – {now_iso()}"], **kw)
        r = subprocess.run([git, "push", "-fq", f"https://github.com/{repo}.git", "data:data"], **kw)
        if r.returncode != 0:
            log.warning("Synchronisation (envoi) impossible : %s", (r.stderr or "")[:300])
            return False
        log.info("Base envoyée vers la branche data de %s", repo)
        return True
    finally:
        shutil.rmtree(d, ignore_errors=True)
