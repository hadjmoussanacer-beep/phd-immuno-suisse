"""Socle commun : chemins, client HTTP respectueux (robots.txt, délai par domaine, retries), journalisation."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
import re
import sys
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlparse

try:  # Certificats du magasin Windows/OS (proxy TLS d'entreprise, antivirus…)
    import truststore

    truststore.inject_into_ssl()
except Exception:  # pragma: no cover
    pass

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DB_PATH = DATA / "phd_immuno.sqlite"
WEB_DATA = ROOT / "web" / "public" / "data"
LOGS = ROOT / "logs"
CONFIG_PATH = ROOT / "config.json"
for d in (DATA, WEB_DATA, LOGS):
    d.mkdir(parents=True, exist_ok=True)

COUNTRIES = ("ch", "fr")
COUNTRY_NAMES = {"ch": "Suisse", "fr": "France"}
CURRENCY = {"ch": "CHF", "fr": "EUR"}


def db_path(cc: str = "ch") -> Path:
    """Une base par pays : une panne côté France n'affecte pas la Suisse, et inversement."""
    return DATA / ("phd_immuno.sqlite" if cc == "ch" else f"phd_immuno_{cc}.sqlite")


def web_data(cc: str) -> Path:
    p = WEB_DATA / cc
    p.mkdir(parents=True, exist_ok=True)
    return p

os.environ.setdefault("ARGOS_PACKAGES_DIR", str(DATA / "argos-packages"))
os.environ.setdefault("XDG_DATA_HOME", str(DATA / "xdg"))
os.environ.setdefault("XDG_CACHE_HOME", str(DATA / "xdg-cache"))

USER_AGENT = (
    "Mozilla/5.0 (compatible; PhDImmunoCH-Veille/1.0; veille personnelle non commerciale; "
    "respecte robots.txt)"
)
MIN_DELAY_PER_HOST = 2.0  # secondes entre deux requêtes vers un même domaine


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def now_iso() -> str:
    return now_utc().isoformat()


def today() -> dt.date:
    return dt.datetime.now().date()


def sha(text: str, n: int = 16) -> str:
    return hashlib.sha256(text.encode("utf-8", "ignore")).hexdigest()[:n]


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            logging.exception("config.json illisible")
    return {}


def setup_logging(name: str = "collecte") -> logging.Logger:
    log = logging.getLogger()
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    fh = logging.FileHandler(LOGS / f"{name}.log", encoding="utf-8")
    fh.setFormatter(fmt)
    log.addHandler(fh)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    log.addHandler(sh)
    for noisy in ("urllib3", "stanza", "argostranslate", "charset_normalizer"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return log


class RobotsDenied(Exception):
    pass


class Http:
    """Client HTTP poli : respecte robots.txt, espace les requêtes par domaine, réessaie prudemment.

    N'essaie jamais de contourner une protection anti-bot : un 403/429/challenge est consigné comme
    source inaccessible."""

    def __init__(self, delay: float = MIN_DELAY_PER_HOST):
        self.s = requests.Session()
        self.s.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept-Language": "en,fr;q=0.9,de;q=0.8,it;q=0.7",
            }
        )
        self.delay = delay
        self._last: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.requests_count = 0

    def _robot(self, url: str):
        p = urlparse(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.s.get(base + "/robots.txt", timeout=15)
                if r.status_code == 200:
                    rp.parse(r.text.splitlines())
                else:
                    rp = None  # pas de robots.txt -> autorisé
            except Exception:
                rp = None
            self._robots[base] = rp
        return self._robots[base]

    def allowed(self, url: str) -> bool:
        rp = self._robot(url)
        if rp is None:
            return True
        return rp.can_fetch(USER_AGENT, url) and rp.can_fetch("*", url)

    def _wait(self, url: str):
        host = urlparse(url).netloc
        last = self._last.get(host, 0)
        wait = self.delay - (time.time() - last)
        if wait > 0:
            time.sleep(wait)
        self._last[host] = time.time()

    def request(self, method: str, url: str, *, check_robots: bool = True, retries: int = 2, **kw):
        if check_robots and not self.allowed(url):
            raise RobotsDenied(f"robots.txt interdit l'accès à {url}")
        kw.setdefault("timeout", 30)
        err = None
        for attempt in range(retries + 1):
            self._wait(url)
            try:
                self.requests_count += 1
                r = self.s.request(method, url, **kw)
                if r.status_code in (502, 503, 504) and attempt < retries:
                    time.sleep(3 * (attempt + 1))
                    continue
                return r
            except requests.RequestException as e:
                err = e
                time.sleep(3 * (attempt + 1))
        raise err  # type: ignore[misc]

    def get(self, url: str, **kw):
        return self.request("GET", url, **kw)

    def post(self, url: str, **kw):
        return self.request("POST", url, **kw)


def looks_blocked(r: requests.Response) -> str | None:
    """Détecte un blocage (anti-bot, quota). Renvoie une raison ou None."""
    if r.status_code in (401, 403):
        if "cf-chl" in r.text or "Just a moment" in r.text or "cloudflare" in r.text.lower():
            return f"HTTP {r.status_code} — protection anti-bot (Cloudflare) : accès automatisé refusé"
        return f"HTTP {r.status_code} — accès refusé"
    if r.status_code == 429:
        return "HTTP 429 — limitation de requêtes atteinte"
    final = (getattr(r, "url", "") or "").lower()
    if any(k in final for k in ("/verify", "/captcha", "/challenge", "cdn-cgi/challenge")):
        return "redirection vers une page de vérification anti-robot : accès automatisé refusé (non contourné)"
    return None


def clean_ws(t: str | None) -> str:
    if not t:
        return ""
    t = t.replace("\xa0", " ").replace("​", "")
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    t = re.sub(r"\n\s*\n\s*\n+", "\n\n", t)
    return t.strip()
