"""Serveur local du site Postdoc Immuno Europe (waitress, robuste sous Windows).

- sert le site compilé (web/dist) et les données à jour (web/public/data) ;
- POST /api/refresh : lance une collecte immédiate (bouton « Actualiser maintenant ») ;
- GET  /api/status  : état de la collecte.

Usage : python server.py [--port 8787] [--lan]   (--lan : accessible depuis le téléphone sur le même Wi-Fi)
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "web" / "dist"
DATA = ROOT / "web" / "public" / "data"
LOCK = ROOT / "data" / "collecte.lock"
PY = sys.executable
mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("application/json", ".json")
_proc: subprocess.Popen | None = None


def running() -> bool:
    if _proc is not None and _proc.poll() is None:
        return True
    return any(l.exists() and time.time() - l.stat().st_mtime < 3 * 3600 for l in (LOCK, LOCK.with_name("collecte_fr.lock")))


def _json(start, obj, code="200 OK"):
    b = json.dumps(obj).encode()
    start(code, [("Content-Type", "application/json"), ("Content-Length", str(len(b))), ("Cache-Control", "no-store")])
    return [b]


def _file(environ, start, path: Path, no_cache: bool):
    try:
        path = path.resolve()
        if not (str(path).startswith(str(DIST.resolve())) or str(path).startswith(str(DATA.resolve()))) or not path.is_file():
            raise FileNotFoundError
    except (FileNotFoundError, OSError):
        start("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
        return [b"Introuvable"]
    ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/json", "text/javascript", "application/manifest+json"):
        ctype += "; charset=utf-8"
    headers = [("Content-Type", ctype), ("Content-Length", str(path.stat().st_size))]
    headers.append(("Cache-Control", "no-cache" if no_cache else "public, max-age=31536000, immutable"))
    start("200 OK", headers)
    f = open(path, "rb")
    wrapper = environ.get("wsgi.file_wrapper")
    return wrapper(f, 65536) if wrapper else iter(lambda: f.read(65536), b"")


def app(environ, start):
    global _proc
    p = environ.get("PATH_INFO", "/") or "/"
    method = environ.get("REQUEST_METHOD", "GET")
    if p.startswith("/api/status"):
        meta = {}
        try:
            meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
        except Exception:
            pass
        return _json(start, {"running": running(), "last_run": meta.get("last_run")})
    if p.startswith("/api/refresh"):
        if method != "POST":
            return _json(start, {"error": "POST requis"}, "405 Method Not Allowed")
        if running():
            return _json(start, {"started": False, "running": True})
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        _proc = subprocess.Popen([PY, "-m", "collector.run", "--trigger", "manuel (bouton)"], cwd=ROOT,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        return _json(start, {"started": True, "running": True})
    if p.startswith("/data/"):
        return _file(environ, start, DATA / p[len("/data/"):], no_cache=True)
    rel = p.lstrip("/") or "index.html"
    target = DIST / rel
    if target.is_dir():
        target = target / "index.html"
    hashed = rel.startswith("assets/")
    return _file(environ, start, target, no_cache=not hashed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--lan", action="store_true", help="écouter sur le réseau local (Wi-Fi)")
    a = ap.parse_args()
    if not (DIST / "index.html").exists():
        print("Site non compilé : lancer d'abord « npm run build » dans web/")
        sys.exit(1)
    from waitress import serve

    host = "0.0.0.0" if a.lan else "127.0.0.1"
    print(f"Postdoc Immuno Europe : http://localhost:{a.port}/  (Ctrl+C pour arrêter)")
    serve(app, host=host, port=a.port, threads=12, backlog=1024, connection_limit=500, channel_timeout=60, ident="phd-immuno")


if __name__ == "__main__":
    main()
