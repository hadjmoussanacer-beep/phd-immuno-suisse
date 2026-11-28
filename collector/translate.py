"""Traduction automatique hors-ligne vers le français (Argos Translate, gratuit, sans API).

Le texte original est toujours conservé. Les traductions sont mises en cache (table translations)."""
from __future__ import annotations

import logging
import re

_ready = None


def _quiet():
    for name in list(logging.root.manager.loggerDict):
        if name.startswith(("argos", "stanza", "ctranslate2", "sentencepiece")):
            logging.getLogger(name).setLevel(logging.WARNING)
    logging.getLogger("argos-translate").setLevel(logging.WARNING)


def _init() -> bool:
    global _ready
    if _ready is not None:
        return _ready
    try:
        import argostranslate.package as P
        import argostranslate.translate  # noqa: F401

        _quiet()

        installed = {(p.from_code, p.to_code) for p in P.get_installed_packages()}
        need = [("en", "fr"), ("de", "en"), ("it", "en")]
        missing = [n for n in need if n not in installed]
        if missing:
            P.update_package_index()
            av = P.get_available_packages()
            for f, t in missing:
                m = [p for p in av if p.from_code == f and p.to_code == t]
                if m:
                    P.install_from_path(m[0].download())
        _ready = True
    except Exception as e:  # pragma: no cover
        logging.warning("Traduction indisponible : %s", e)
        _ready = False
    return _ready


def translate(text: str, src: str) -> str | None:
    if not text or src == "fr":
        return text
    if not _init():
        return None
    import argostranslate.translate as T

    out = []
    # par paragraphes pour préserver la structure et limiter la mémoire
    for para in re.split(r"\n{2,}", text):
        para = para.strip()
        if not para:
            continue
        lines = []
        for line in para.split("\n"):
            line = line.strip()
            if not line:
                continue
            bullet = line.startswith("•")
            core = line.lstrip("• ").strip()
            if len(core) < 2 or not re.search(r"[A-Za-zÀ-ÿ]", core):
                lines.append(line)
                continue
            try:
                tr = T.translate(core, src if src in ("en", "de", "it") else "en", "fr")
            except Exception:
                tr = core
            lines.append(("• " if bullet else "") + tr)
        out.append("\n".join(lines))
    return "\n\n".join(out)
