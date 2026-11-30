"""Pipeline de collecte des EMPLOIS POSTDOCTORAUX : sources -> filtrage (niveau postdoc, emploi rémunéré, immunologie,
pays) -> enrichissement -> vérifications (offre active, lien de candidature) -> déduplication -> base SQLite -> exports JSON."""
from __future__ import annotations

import datetime as dt
import difflib
import html as html_lib
import json
import os
import logging
import re
import sqlite3
import time
import traceback
from pathlib import Path

from . import score as scoring
from .classify import NON_SWISS, immuno_relevance, is_phd_offer, locate, normalize_institution, postdoc_status, publishable

# niveau du poste enregistré sur l'offre selon le verdict du classifieur
LEVEL_OF = {"postdoc": "postdoc", "scientifique": "scientifique"}
from .common import ROOT, Http, clean_ws, db_path, now_iso, sha, today
from .geo_fr import NON_FR, locate_fr, normalize_institution_fr
from .extract import extract_fr_fields
from .extract import (detect_lang, extract_contacts, extract_contract, extract_deadline, extract_degree,
                      extract_duration, extract_experience, extract_funding, extract_languages, extract_salary,
                      extract_start, html_to_text, jsonld_jobposting, soup_of, split_sections, strip_accents)
from .sources import ADAPTERS, SOURCES, SourceBlocked, pdf_text, phenom_detail, workday_detail

log = logging.getLogger(__name__)
# pays en cours de traitement (une collecte = un pays, base et fichiers séparés)
CTX = {"cc": "ch"}


def manual_path(cc: str | None = None) -> Path:
    cc = cc or CTX["cc"]
    return ROOT / "collector" / ("manual_offers.json" if cc == "ch" else f"manual_offers_{cc}.json")


def sources_for(cc: str) -> list[dict]:
    if cc == "fr":
        from .sources_fr import SOURCES_FR
        return SOURCES_FR
    return SOURCES


REJECT_TTL_DAYS = 10
REVERIFY_HOURS = 12

SCHEMA = """
CREATE TABLE IF NOT EXISTS offers(
  id TEXT PRIMARY KEY, dkey TEXT, status TEXT, data TEXT, content_hash TEXT,
  first_seen TEXT, last_seen TEXT, last_verified TEXT, last_changed TEXT, fail_count INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS offer_sources(
  offer_id TEXT, source_id TEXT, url TEXT PRIMARY KEY, first_seen TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS offer_history(
  id INTEGER PRIMARY KEY AUTOINCREMENT, offer_id TEXT, ts TEXT, change TEXT, details TEXT);
CREATE TABLE IF NOT EXISTS rejected(url TEXT PRIMARY KEY, title TEXT, reason TEXT, source_id TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY AUTOINCREMENT, started TEXT, finished TEXT, trigger TEXT, stats TEXT);
CREATE TABLE IF NOT EXISTS source_status(
  run_id INTEGER, source_id TEXT, ok INTEGER, items INTEGER, candidates INTEGER, new INTEGER,
  error TEXT, duration REAL, ts TEXT);
CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, ts TEXT, source_id TEXT, url TEXT, message TEXT);
CREATE TABLE IF NOT EXISTS translations(h TEXT PRIMARY KEY, lang TEXT, fr TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS notifications(
  id TEXT PRIMARY KEY, ts TEXT, type TEXT, offer_id TEXT, title TEXT, body TEXT, score INTEGER,
  pushed INTEGER DEFAULT 0, emailed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS labs(id TEXT PRIMARY KEY, data TEXT, last_verified TEXT);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS purged(id TEXT PRIMARY KEY, title TEXT, institution TEXT, status TEXT, reason TEXT, ts TEXT);
"""
# Version du périmètre : « postdoc-v1 » = emplois postdoctoraux uniquement (2026-11-30)
SCOPE = "postdoc-v1"
# Au-delà de cet âge sans date limite, une annonce encore en ligne est placée dans « À vérifier »
STALE_DAYS = 180


def db(cc: str | None = None) -> sqlite3.Connection:
    con = sqlite3.connect(db_path(cc or CTX["cc"]))
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(source_status)")}
    for col in ("state", "detail"):
        if col not in cols:
            con.execute(f"ALTER TABLE source_status ADD COLUMN {col} TEXT")
    return con


# Agrégateurs et portails de relais : le lien de l'établissement (site officiel) leur est toujours préféré
AGGREGATORS = {"jobsch", "jobup", "myscience", "nature", "jobsacuk", "fr_csp", "fr_sfi", "fr_nature", "fr_jobsacuk",
               "fr_francetravail"}
AGGREGATOR_HOSTS = ("jobs.ch", "jobup.ch", "myscience.", "nature.com", "jobs.ac.uk", "choisirleservicepublic.gouv.fr",
                    "francetravail.fr", "immunology.fr", "application-service-api.")


def is_aggregator_url(u: str | None) -> bool:
    return bool(u) and any(h in u for h in AGGREGATOR_HOSTS)


# ---------------------------------------------------------------- décisions de revue individuelle

def review_decisions() -> dict[str, dict]:
    """Décisions prises après examen individuel d'une offre (collector/review_decisions.json), indexées par URL.
    « exclure » : retirée (hors immunologie, hors pays, doublon…) ; « verifie » : publiée au niveau indiqué."""
    p = Path(__file__).with_name("review_decisions.json")
    if not p.exists():
        return {}
    out = {}
    for e in json.loads(p.read_text(encoding="utf-8")):
        if e.get("country", CTX["cc"]) != CTX["cc"]:
            continue
        for u in e.get("urls", []):
            out[u] = e
    return out


def cached_decisions() -> dict:
    k = "decisions_" + CTX["cc"]
    if k not in CTX:
        CTX[k] = review_decisions()
    return CTX[k]


def decision_for(con, oid: str, obj: dict, decisions: dict) -> dict | None:
    urls = {obj.get("url"), obj.get("apply_url")} | {r["url"] for r in con.execute(
        "SELECT url FROM offer_sources WHERE offer_id=?", (oid,))}
    for u in urls:
        if u and u in decisions:
            return decisions[u]
    return None


def remove_offer(con, store, oid: str, reason: str):
    """Retire une offre (conservée dans la table « purged » avec le motif). Les comptes et suivis ne sont pas touchés."""
    row = store.offers.get(oid)
    d = row["obj"] if row else {}
    con.execute("INSERT OR REPLACE INTO purged(id,title,institution,status,reason,ts) VALUES(?,?,?,?,?,?)",
                (oid, d.get("title"), d.get("institution"), row["status"] if row else None, reason, now_iso()))
    for t, col in (("offers", "id"), ("offer_sources", "offer_id"), ("offer_history", "offer_id"), ("notifications", "offer_id")):
        con.execute(f"DELETE FROM {t} WHERE {col}=?", (oid,))
    store.offers.pop(oid, None)
    store.url_map = {u: o for u, o in store.url_map.items() if o != oid}


def apply_decision(con, store, oid: str, decisions: dict) -> bool:
    """Applique la décision de revue individuelle ; renvoie False si l'offre a été retirée."""
    row = store.offers.get(oid)
    if not row:
        return False
    dec = decision_for(con, oid, row["obj"], decisions)
    if not dec:
        return True
    if dec["decision"] == "exclure":
        remove_offer(con, store, oid, f"Revue individuelle du {dec['reviewed']} : {dec['reason']}")
        return False
    obj = row["obj"]
    obj.update(dec.get("fields") or {})
    obj["job_level"] = dec.get("job_level", "postdoc")
    obj["level_reason"] = f"Vérifiée individuellement le {dec['reviewed']} : {dec['reason']}"
    obj["review_note"] = obj["level_reason"]
    # les réserves dynamiques (lien cassé, date limite) restent gérées par les statuts de re-vérification
    keep = [r for r in (obj.get("review_reasons") or []) if r.startswith("lien de candidature non fonctionnel")]
    apply_review(store, oid, keep, {})
    return True


# ---------------------------------------------------------------- utilitaires

def norm_title(t: str) -> str:
    t = strip_accents(t or "").lower()
    t = re.sub(r"\(.*?\)|\d+\s*%|\bm/f/d\b|\bw/m/d\b|\bf/m/d\b|\bm/w/d\b", " ", t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = re.sub(r"\b(position|positions|poste|stelle|the|a|an|in|of|for|at|de|du|des|la|le|en|und|im|am)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


LAB_RX = re.compile(
    r"((?:the\s+)?(?:[A-Z][\w\-]+\s+){0,4}(?:lab(?:oratory)?|group|team|unit)\s+(?:of|led by|headed by|directed by)\s+"
    r"(?:Prof(?:essor)?\.?\s*|Dr\.?\s*|PD\s+)*(?:[A-Z][\w\-’']+\.?\s?){1,4})"
    r"|((?:Prof(?:essor)?\.?|Dr\.?)\s+(?:[A-Z][\w\-’']+\.?\s?){1,4}(?:'s)?\s+(?:lab(?:oratory)?|group|team))"
    r"|((?:laboratoire|groupe|equipe|équipe)\s+(?:du|de|de la|dirig[ée]+ par)\s+(?:Prof\.?\s*|Dr\.?\s*)?(?:[A-Z][\w\-’']+\s?){1,4})"
    r"|((?:Arbeitsgruppe|Forschungsgruppe|Labor|Gruppe)\s+(?:von\s+)?(?:Prof\.?\s*(?:Dr\.?\s*)?|Dr\.?\s*)?(?:[A-Z][\w\-’']+\s?){1,4})"
    r"|((?:The\s+)?[A-Z][\w\-]+(?:\s+[A-Z][\w\-]+){0,3}\s+(?:Lab|Laboratory|Group|Research Group)\b)",
)


def find_lab(text: str) -> str | None:
    head = text[:4000]
    for m in LAB_RX.finditer(head):
        raw = next(g for g in m.groups() if g)
        if "\n" in raw.strip():
            continue
        s = clean_ws(raw).strip(" ,.")
        s = re.split(r"\.\s+(?=[A-Z])", s)[0].strip(" ,.")  # « Dr X. Le lab… » -> « Dr X »
        if re.fullmatch(r"(?:Prof(?:essor)?\.?|Dr\.?)\s+\S+(?:\s+\S+){0,2}", s):
            s = f"Équipe de {s}"
        if 6 < len(s) < 110 and not re.match(r"^(The\s+)?(Research|Our|This|Your|A|We)\s", s):
            return s
    return None


PI_RX = re.compile(r"(?:led by|headed by|directed by|supervision of|supervised by|under the supervision of|group of|lab of|laboratory of|von|dirigé par|sous la direction de)\s+"
                   r"((?:Prof(?:essor)?\.?\s*(?:Dr\.?\s*)?|Dr\.?\s*|PD\s+Dr\.?\s*)?[A-Z][\w\-’']+(?:\s+[A-Z]\.)?(?:\s+[A-Z][\w\-’']+){1,2})")


def find_pis(text: str) -> list[str]:
    out = []
    for m in PI_RX.finditer(text[:6000]):
        n = clean_ws(m.group(1)).strip(" ,.")
        if n and n not in out and not re.search(r"\b(University|Institute|Department|Swiss|National|Foundation|ETH|EPFL)\b", n):
            out.append(n)
    return out[:3]


def iso(d) -> str | None:
    if not d:
        return None
    if isinstance(d, (dt.date, dt.datetime)):
        return d.isoformat()[:10]
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(d))
    return m.group(1) if m else None


# ---------------------------------------------------------------- construction d'une offre

def pdf_title(text: str) -> str | None:
    """Intitulé d'une annonce PDF : première ligne évoquant un postdoc, prolongée si elle est coupée en fin de ligne."""
    lines = [l.strip() for l in text.split("\n")]
    for i, line in enumerate(lines):
        if re.search(r"post[- ]?doc|scientist|research associate", line, re.I) and 15 < len(line) < 200:
            t = line
            j = i + 1
            while j < len(lines) and lines[j] and len(t) < 160 and (
                    re.search(r"\b(and|of|in|for|the|to|with|on|et|de|des|und|von)$", t, re.I) or t.endswith(("-", "–", ","))):
                t += " " + lines[j]
                j += 1
            return clean_ws(t)
    return None


def dedupe_contacts(cs: list[dict]) -> list[dict]:
    """Supprime une entrée « nom cité sans e-mail » si la même personne figure déjà avec un e-mail."""
    def sur(n):
        parts = [p for p in re.sub(r"(Prof\.?|Dr\.?|PD|med\.)", " ", n or "").split() if len(p) > 1]
        return strip_accents(parts[-1]).lower() if parts else ""

    keys = {sur(c.get("name")) for c in cs if c.get("email") and c.get("name")}
    keys |= {strip_accents(c["email"].split("@")[0]).lower() for c in cs if c.get("email")}
    out, seen = [], set()
    for c in cs:
        if not c.get("email") and c.get("name"):
            s = sur(c["name"])
            if s and any(s == k or s in k for k in keys):
                continue
        key = c.get("email") or c.get("name")
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def fetch_detail(http: Http, item: dict, src: dict) -> dict:
    if item.get("detail_fetched"):
        return item
    if item.get("api_detail"):
        return workday_detail(http, item)
    if item.get("phenom"):
        return phenom_detail(http, item)
    if item.get("is_pdf"):
        item["text"] = pdf_text(http, item["url"])
        item["html"] = None
        item["clean_title"] = pdf_title(item["text"]) or item.get("clean_title")
        item["detail_fetched"] = True
        return item
    r = http.get(item["url"])
    if r.status_code in (404, 410):
        raise LookupError(f"HTTP {r.status_code}")
    if "offre-depubliee" in r.url or "offre-depublie" in r.url:
        raise LookupError("offre dépubliée")
    r.raise_for_status()
    html = r.text
    item["html"] = html
    item["final_url"] = r.url
    jl = jsonld_jobposting(html)
    item["jsonld"] = jl
    if jl and jl.get("description") and len(html_to_text(f"<div>{jl['description']}</div>", False)) > 400:
        body = html_to_text(f"<div>{jl['description']}</div>", prefer_main=False)
        item["text"] = body
    else:
        item["text"] = html_to_text(html)
    s = soup_of(html)
    h1 = s.find("h1")
    if jl and jl.get("title"):
        item["clean_title"] = clean_ws(jl["title"])
    elif h1 and len(h1.get_text(strip=True)) > 8:
        item["clean_title"] = clean_ws(h1.get_text(" ", strip=True))
    item["detail_fetched"] = True
    return item


def build_offer(item: dict, src: dict, verified_at: str) -> dict:
    text = item.get("text") or ""
    html = item.get("html") or ""
    jl = item.get("jsonld") or {}
    title = item.get("clean_title") or item["title"]
    if item.get("is_pdf"):
        title = pdf_title(text) or title
    org = ""
    if isinstance(jl.get("hiringOrganization"), dict):
        org = jl["hiringOrganization"].get("name", "")
    loc_txt = item.get("city") or ""
    if isinstance(jl.get("jobLocation"), (dict, list)):
        jlocs = jl["jobLocation"] if isinstance(jl["jobLocation"], list) else [jl["jobLocation"]]
        for L in jlocs:
            a = (L or {}).get("address") or {}
            if isinstance(a, dict):
                loc_txt += " " + " ".join(str(a.get(k, "")) for k in ("addressLocality", "addressRegion", "addressCountry"))
    if CTX["cc"] == "fr":
        return build_offer_fr(item, src, verified_at, title, org, loc_txt, text, html, jl)
    inst, inst_city, ila, iln = normalize_institution(org, src.get("institution", ""), title, text[:2500])
    if src.get("institution") and src["id"] in ("uzh", "unibe", "insel", "ethz", "epfl", "epfl_doc", "unige", "irb", "roche", "novartis", "csl", "epfl_edbb", "epfl_edms"):
        # l'institution du portail prime, sauf indication contraire plus précise dans l'annonce
        inst2, c2, la2, ln2 = normalize_institution(src["institution"])
        if inst not in ("SIAF – Swiss Institute of Allergy and Asthma Research (UZH)", "Hôpital universitaire de Zurich (USZ)",
                        "Biozentrum, Université de Bâle", "Ludwig Institute for Cancer Research Lausanne"):
            inst, inst_city, ila, iln = inst2 or src["institution"], c2, la2, ln2
    if not inst and org:
        inst = org
    geo = locate(loc_txt) if loc_txt.strip() else {"city": None}
    if geo["city"] is None and inst_city:
        geo = locate(inst_city)
    if geo["city"] is None:
        geo = locate("", text[:2000])
    if geo["city"] is None and inst_city:
        geo = locate(inst_city)
    lat, lng = geo["lat"], geo["lng"]
    if ila and (not geo["city"] or (inst_city and geo["city"] and strip_accents(geo["city"]).lower().startswith(strip_accents(inst_city)[:4].lower()))):
        lat, lng = ila, iln

    secs = split_sections(text)
    deadline, deadline_note = extract_deadline(text)
    if not deadline and jl.get("validThrough") and not deadline_note:
        deadline_note = f"Fin de publication indiquée par la source : {iso(jl['validThrough'])} (pas une date limite explicite)"
    start = extract_start(text) or (clean_ws(item["start_text"]) if item.get("start_text") else None)
    funded, funding = extract_funding(text)
    exp, level = extract_experience(text)
    contract = extract_contract(" ".join(filter(None, [item.get("employment_type"), item.get("pensum"), title, text[:3000]])))
    lang = item.get("lang") or detect_lang(text)
    lang = lang if lang in ("en", "fr", "de", "it") else detect_lang(text)
    contacts = extract_contacts(html, text, item.get("final_url") or item["url"], verified_at)
    named_pis = find_pis(text)
    for pi in named_pis:
        last = strip_accents(pi.split()[-1]).lower()
        if not any(c.get("name") and last in strip_accents(c["name"]).lower() for c in contacts):
            contacts.append({"name": pi, "role": "Responsable du projet / PI (cité dans l'annonce, e-mail non publié)",
                             "email": None, "phone": None, "linkedin": None, "institutional_page": None, "lab_page": None,
                             "source_url": item.get("final_url") or item["url"], "verified_at": verified_at,
                             "verified": True, "verification": "Nom cité dans l'annonce officielle"})
    apply_url = item.get("apply_url") or (jl.get("url") if isinstance(jl.get("url"), str) else None)
    if not apply_url:
        m = re.search(r"https?://[^\s\"'<>]*(?:apply|bewerb|postuler|application|candidat)[^\s\"'<>]*", html or text, re.I)
        apply_url = m.group(0) if m else None
    date_pub = iso(item.get("date_published")) or iso(jl.get("datePosted"))
    if not date_pub:
        m = re.search(r"(?:published|publié|publiziert|veröffentlicht|online since|date of publication)\s*:?\s*([^\n]{6,30})", text, re.I)
        if m:
            from .extract import find_dates
            ds = find_dates(m.group(1))
            if ds:
                date_pub = ds[0][1].isoformat()
    rel = immuno_relevance(title, text)
    desc = secs.get("intro") or text[:1500]
    o = {
        "title": title,
        "institution": inst or "Non disponible",
        "lab": item.get("lab") or find_lab(text),
        "city": geo["city"], "canton": geo["canton"], "canton_name": geo["canton_name"], "lat": lat, "lng": lng,
        "domains": rel["domains"],
        "relevance": rel,
        "description": desc[:2500],
        "missions": (secs.get("missions") or "")[:2500] or None,
        "requirements": (secs.get("requirements") or "")[:2500] or extract_degree(text),
        "degree": extract_degree(text),
        "experience": exp,
        "experience_level": level,
        "languages": extract_languages(text),
        "contract_type": contract,
        "duration": extract_duration(text),
        "salary": extract_salary(text),
        "funded": funded,
        "funding": funding,
        "date_published": date_pub,
        "deadline": deadline,
        "deadline_note": deadline_note,
        "start_date": start,
        "url": item.get("final_url") or item["url"],
        "apply_url": apply_url,
        "contacts": contacts,
        "lang": lang,
        "text_original": text[:12000],
        "swiss": geo["swiss"],
        "kind": "offre",
        "country": "ch",
        "currency": "CHF",
    }
    return o


def _common_fields(item, verified_at, title, text, html, jl) -> dict:
    """Champs communs aux deux pays (extraction littérale depuis la page)."""
    secs = split_sections(text)
    deadline, deadline_note = extract_deadline(text)
    if not deadline and jl.get("validThrough") and not deadline_note:
        deadline_note = f"Fin de publication indiquée par la source : {iso(jl['validThrough'])} (pas une date limite explicite)"
    start = extract_start(text) or (clean_ws(item["start_text"]) if item.get("start_text") else None)
    funded, funding = extract_funding(text)
    exp, level = extract_experience(text)
    contract = extract_contract(" ".join(filter(None, [item.get("employment_type"), item.get("pensum"), title, text[:3000]])))
    lang = item.get("lang") or detect_lang(text)
    lang = lang if lang in ("en", "fr", "de", "it") else detect_lang(text)
    contacts = extract_contacts(html, text, item.get("final_url") or item["url"], verified_at)
    for pi in find_pis(text):
        last = strip_accents(pi.split()[-1]).lower()
        if not any(c.get("name") and last in strip_accents(c["name"]).lower() for c in contacts):
            contacts.append({"name": pi, "role": "Responsable du projet / PI (cité dans l'annonce, e-mail non publié)",
                             "email": None, "phone": None, "linkedin": None, "institutional_page": None, "lab_page": None,
                             "source_url": item.get("final_url") or item["url"], "verified_at": verified_at,
                             "verified": True, "verification": "Nom cité dans l'annonce officielle"})
    apply_url = item.get("apply_url") or (jl.get("url") if isinstance(jl.get("url"), str) else None)
    if not apply_url:
        m = re.search(r"https?://[^\s\"'<>]*(?:apply|bewerb|postuler|application|candidat)[^\s\"'<>]*", html or text, re.I)
        apply_url = m.group(0) if m else None
    date_pub = iso(item.get("date_published")) or iso(jl.get("datePosted"))
    if not date_pub:
        m = re.search(r"(?:published|publié|publiée le|date de publication|mise en ligne|online since|date of publication)\s*:?\s*([^\n]{6,30})", text, re.I)
        if m:
            from .extract import find_dates
            ds = find_dates(m.group(1))
            if ds:
                date_pub = ds[0][1].isoformat()
    rel = immuno_relevance(title, text)
    return {
        "title": title, "domains": rel["domains"], "relevance": rel,
        "description": (secs.get("intro") or text[:1500])[:2500],
        "missions": (secs.get("missions") or "")[:2500] or None,
        "requirements": (secs.get("requirements") or "")[:2500] or extract_degree(text),
        "degree": extract_degree(text), "experience": exp, "experience_level": level,
        "languages": extract_languages(text), "contract_type": contract, "duration": extract_duration(text),
        "funded": funded, "funding": funding, "date_published": date_pub, "deadline": deadline,
        "deadline_note": deadline_note, "start_date": start, "url": item.get("final_url") or item["url"],
        "apply_url": apply_url, "contacts": contacts, "lang": lang, "text_original": text[:12000], "kind": "offre",
    }


def build_offer_fr(item, src, verified_at, title, org, loc_txt, text, html, jl) -> dict:
    o = _common_fields(item, verified_at, title, text, html, jl)
    inst, inst_city, ila, iln = normalize_institution_fr(src.get("institution", ""), org, title, text[:3000])
    if not inst and org:
        inst = org
    geo = locate_fr(loc_txt) if loc_txt.strip() else {"city": None}
    if geo.get("city") is None:
        geo = locate_fr("", title, text[:2500])
    if geo.get("city") is None and inst_city:
        geo = locate_fr(inst_city)
    lat, lng = geo.get("lat"), geo.get("lng")
    if ila and inst_city and geo.get("city") and strip_accents(geo["city"]).lower().startswith(strip_accents(inst_city)[:4].lower()):
        lat, lng = ila, iln
    fr = extract_fr_fields(text)
    funded = o["funded"]
    if fr.get("funding_status") == "financé" and funded is None:
        funded = True
    o.update({
        "institution": inst or "Non disponible",
        "lab": item.get("lab") or find_lab(text) or fr.get("unit_code"),
        "city": geo.get("city"), "department": geo.get("department"), "dept_code": geo.get("dept_code"),
        "region": geo.get("region"), "canton": None, "canton_name": None, "lat": lat, "lng": lng,
        "salary": extract_salary(text, "EUR"), "currency": "EUR", "country": "fr",
        "in_country": geo.get("in_country"), "funded": funded,
        "unit_code": fr.get("unit_code"), "documents": fr.get("documents"),
    })
    return o


# ---------------------------------------------------------------- stockage

KEY_FIELDS = ["title", "institution", "lab", "city", "deadline", "start_date", "salary", "funded", "duration",
              "contract_type", "description", "missions", "requirements", "apply_url"]


def content_hash(o: dict) -> str:
    return sha(json.dumps({k: o.get(k) for k in KEY_FIELDS}, sort_keys=True, ensure_ascii=False))


class Store:
    def __init__(self, con: sqlite3.Connection):
        self.con = con
        self.offers = {r["id"]: dict(r) for r in con.execute("SELECT * FROM offers")}
        for o in self.offers.values():
            o["obj"] = json.loads(o["data"])
        self.url_map = {r["url"]: r["offer_id"] for r in con.execute("SELECT url, offer_id FROM offer_sources")}

    def find_duplicate(self, o: dict) -> str | None:
        uid = re.search(r"/detail/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", o.get("url", ""))
        if uid:  # jobs.ch et jobup.ch publient la même annonce (même identifiant) en plusieurs langues
            for u, oid in self.url_map.items():
                if uid.group(1) in u and oid in self.offers:
                    return oid
        nt = norm_title(o["title"])
        dkey = nt + "|" + (o.get("institution") or "")
        for oid, row in self.offers.items():
            if row["dkey"] == dkey:
                return oid
        ref = re.search(r"\b([A-Z]{2,5}\d{3,4}-[A-Z]{3,8}\d?-\d{3})\b", o.get("url", "") + " " + (o.get("text_original") or "")[:3000])
        for oid, row in self.offers.items():
            other = row["obj"]
            # même référence d'offre (ex. CNRS « UPR3572-HELDUM-001 » relayée par plusieurs portails)
            if ref and ref.group(1) in (other.get("url", "") + " " + (other.get("text_original") or "")[:3000]):
                return oid
            same_inst = (other.get("institution") == o.get("institution")) or "Non disponible" in (other.get("institution"), o.get("institution"))
            ratio = difflib.SequenceMatcher(None, nt, norm_title(other["title"])).ratio()
            if (same_inst and ratio >= 0.88) or (len(nt) > 30 and ratio >= 0.95):
                return oid
        return None

    def add_source(self, oid: str, src_id: str, url: str, ts: str):
        self.con.execute(
            "INSERT INTO offer_sources(offer_id, source_id, url, first_seen, last_seen) VALUES(?,?,?,?,?) "
            "ON CONFLICT(url) DO UPDATE SET last_seen=excluded.last_seen", (oid, src_id, url, ts, ts))
        self.url_map[url] = oid

    def history(self, oid, change, details):
        self.con.execute("INSERT INTO offer_history(offer_id, ts, change, details) VALUES(?,?,?,?)",
                         (oid, now_iso(), change, json.dumps(details, ensure_ascii=False)))

    def upsert(self, o: dict, src_id: str, ts: str) -> tuple[str, bool]:
        """Insère ou met à jour. Renvoie (id, est_nouvelle)."""
        dup = self.find_duplicate(o)
        h = content_hash(o)
        if dup:
            row = self.offers[dup]
            old = row["obj"]
            # fusion : on garde les infos déjà connues si la nouvelle source est moins riche
            merged = dict(old)
            changes = {}
            for k, v in o.items():
                if k in ("contacts",):
                    known = {(c.get("email"), c.get("name")) for c in old.get("contacts", [])}
                    add = [c for c in v if (c.get("email"), c.get("name")) not in known]
                    if add:
                        merged["contacts"] = old.get("contacts", []) + add
                    continue
                if k in ("translation", "text_fr", "description_fr", "missions_fr", "requirements_fr", "title_fr"):
                    continue
                if v and v != old.get(k):
                    if k in KEY_FIELDS and old.get(k):
                        changes[k] = {"avant": str(old.get(k))[:200], "après": str(v)[:200]}
                    if not old.get(k) or src_id == old.get("primary_source"):
                        merged[k] = v
            merged.setdefault("sources", [])
            if src_id not in merged["sources"]:
                merged["sources"].append(src_id)
            nh = content_hash(merged)
            if nh != row["content_hash"]:
                if changes:
                    self.history(dup, "modification", changes)
                    merged["text_fr"] = None  # retraduire si le texte a changé
                row["content_hash"] = nh
                row["last_changed"] = ts
            row["obj"] = merged
            row["last_seen"] = ts
            row["last_verified"] = ts
            row["fail_count"] = 0
            if row["status"] in ("uncertain", "closed") and not o.get("status_hint"):
                self.history(dup, "réapparition", {"statut_précédent": row["status"]})
                row["status"] = "active"
            self._save(dup)
            return dup, False
        oid = sha(o["url"], 12)
        o["primary_source"] = src_id
        o["sources"] = [src_id]
        self.offers[oid] = {"id": oid, "dkey": norm_title(o["title"]) + "|" + (o.get("institution") or ""),
                            "status": "active", "obj": o, "content_hash": h, "first_seen": ts, "last_seen": ts,
                            "last_verified": ts, "last_changed": ts, "fail_count": 0}
        self.history(oid, "nouvelle offre", {"source": src_id, "url": o["url"]})
        self._save(oid)
        return oid, True

    def _save(self, oid):
        r = self.offers[oid]
        self.con.execute(
            "INSERT INTO offers(id,dkey,status,data,content_hash,first_seen,last_seen,last_verified,last_changed,fail_count) "
            "VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET dkey=excluded.dkey,status=excluded.status,"
            "data=excluded.data,content_hash=excluded.content_hash,last_seen=excluded.last_seen,"
            "last_verified=excluded.last_verified,last_changed=excluded.last_changed,fail_count=excluded.fail_count",
            (oid, r["dkey"], r["status"], json.dumps(r["obj"], ensure_ascii=False), r["content_hash"], r["first_seen"],
             r["last_seen"], r["last_verified"], r["last_changed"], r["fail_count"]))

    def set_status(self, oid, status, reason):
        r = self.offers[oid]
        if r["status"] != status:
            self.history(oid, f"statut → {status}", {"raison": reason, "avant": r["status"]})
            r["status"] = status
            r["obj"]["status_reason"] = reason
            self._save(oid)


# ---------------------------------------------------------------- traitement d'un item

def reject(con, item, reason, src_id):
    con.execute("INSERT OR REPLACE INTO rejected(url,title,reason,source_id,ts) VALUES(?,?,?,?,?)",
                (item["url"], item.get("clean_title") or item["title"], reason, src_id, now_iso()))


def recently_rejected(con, url) -> bool:
    r = con.execute("SELECT ts FROM rejected WHERE url=?", (url,)).fetchone()
    if not r:
        return False
    return (dt.datetime.fromisoformat(r["ts"]) > dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=REJECT_TTL_DAYS))


CLOSED_RX = re.compile(
    r"(position has been filled|this position is (now )?(closed|filled)|no longer accepting applications|applications? (are |is )?(now )?closed|"
    r"poste (a ete |est )?pourvu|candidatures? (sont |est )?(closes?|cloturees?)|offre (est )?(close|cloturee|pourvue|expiree)|"
    r"stelle ist (bereits )?besetzt|bewerbungsfrist ist abgelaufen)",
    re.I,
)


def offer_expired(o: dict, item: dict) -> str | None:
    """Offre expirée ou fermée : jamais publiée."""
    td = today().isoformat()
    if o.get("deadline") and o["deadline"] < td:
        return f"offre expirée (date limite {o['deadline']})"
    vt = iso((item.get("jsonld") or {}).get("validThrough"))
    if vt and vt < td:
        return f"offre expirée (fin de publication {vt})"
    if item.get("publication_end") and str(item["publication_end"])[:10] < td:
        return f"offre expirée (fin de publication {item['publication_end']})"
    if CLOSED_RX.search(strip_accents((item.get("text") or "")[:6000])):
        return "offre fermée ou poste pourvu (mention sur la page)"
    return None


def verification_issues(http: Http, o: dict, src_id: str | None = None) -> list[str]:
    """Contrôles avant publication : fraîcheur de l'annonce et fonctionnement du lien officiel de candidature.
    Renvoie la liste des réserves (l'offre est alors classée « À vérifier »)."""
    issues = []
    pub = o.get("date_published")
    # une annonce ancienne mais toujours listée sur le site officiel de l'établissement est considérée comme active
    if pub and not o.get("deadline") and (src_id in AGGREGATORS or src_id is None or src_id == "manuel"):
        try:
            age = (today() - dt.date.fromisoformat(pub[:10])).days
            if age > STALE_DAYS:
                issues.append(f"annonce publiée il y a {age} jours sans date limite : vérifier qu'elle est toujours active")
        except ValueError:
            pass
    au = o.get("apply_url")
    now = now_iso()
    if not au or not str(au).startswith("http"):
        # pas de lien distinct : la page officielle de l'offre (téléchargée avec succès) sert de lien de candidature
        o["apply_url"] = au if au and str(au).startswith("mailto:") else o["url"]
        o["apply_check"] = {"ok": True, "code": 200, "checked_at": now,
                            "how": "page officielle de l'offre consultée avec succès (candidature depuis cette page)"}
        return issues
    if au.split("#")[0] == o["url"].split("#")[0]:
        o["apply_check"] = {"ok": True, "code": 200, "checked_at": now, "how": "page officielle de l'offre consultée avec succès"}
        return issues
    try:
        r = http.get(au, allow_redirects=True, timeout=25, retries=1)
        code = r.status_code
        if code in (404, 410) or code >= 500:
            o["apply_check"] = {"ok": False, "code": code, "checked_at": now, "how": "lien de candidature testé"}
            issues.append(f"lien de candidature non fonctionnel (HTTP {code})")
        elif code in (401, 403, 429):
            o["apply_check"] = {"ok": None, "code": code, "checked_at": now,
                                "how": "le portail de candidature refuse les accès automatisés : lien non testable, page de l'offre valide"}
        else:
            o["apply_check"] = {"ok": True, "code": code, "checked_at": now, "how": "lien de candidature testé"}
    except Exception as e:  # robots.txt, réseau : on ne conclut pas à une panne
        o["apply_check"] = {"ok": None, "code": None, "checked_at": now,
                            "how": f"lien non testable automatiquement ({e.__class__.__name__}) ; page de l'offre valide"}
    return issues


def apply_review(store: "Store", oid: str, review: list[str], o: dict):
    """Classe l'offre dans « À vérifier » (statut uncertain) si une réserve subsiste, sinon la publie comme vérifiée."""
    row = store.offers[oid]
    obj = row["obj"]
    for k in ("job_level", "level_reason", "apply_check", "apply_url"):
        if o.get(k) is not None:
            obj[k] = o[k]
    had_review = bool(obj.get("review_reasons"))
    obj["review_reasons"] = review
    if review:
        store.set_status(oid, "uncertain", "À vérifier : " + " ; ".join(review))
    elif had_review and row["status"] == "uncertain":
        store.set_status(oid, "active", "Vérifications satisfaites")
    store._save(oid)


def purge_out_of_scope(con) -> int:
    """Supprime les offres hors périmètre (doctorats, programmes doctoraux, financements doctoraux).

    Au premier passage sous le périmètre « postdoc », TOUTES les offres enregistrées sont purgées (elles avaient été
    sélectionnées par l'ancien filtre « doctorat », qui rejetait les postdocs) ainsi que la liste des URL rejetées (les
    postdocs y figuraient comme « hors périmètre »). Les comptes, favoris valides et l'annuaire des laboratoires ne sont
    pas touchés ; la liste des offres supprimées est conservée dans la table « purged »."""
    cur = con.execute("SELECT value FROM meta WHERE key='scope'").fetchone()
    first = cur is None or cur["value"] != SCOPE
    ts = now_iso()
    ids = []
    for r in con.execute("SELECT id, status, data FROM offers").fetchall():
        d = json.loads(r["data"])
        if first:
            reason = "Offre de doctorat collectée sous l'ancien périmètre (purge du 2026-11-30)"
        elif is_phd_offer(d.get("title", "")) or d.get("kind") in ("programme", "financement"):
            reason = "Offre de doctorat, programme doctoral ou financement détecté"
        else:
            continue
        ids.append(r["id"])
        con.execute("INSERT OR REPLACE INTO purged(id,title,institution,status,reason,ts) VALUES(?,?,?,?,?,?)",
                    (r["id"], d.get("title"), d.get("institution"), r["status"], reason, ts))
    for oid in ids:
        for t, col in (("offers", "id"), ("offer_sources", "offer_id"), ("offer_history", "offer_id"), ("notifications", "offer_id")):
            con.execute(f"DELETE FROM {t} WHERE {col}=?", (oid,))
    if first:
        con.execute("DELETE FROM rejected")
        con.execute("DELETE FROM notifications")
        con.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('scope',?)", (SCOPE,))
        con.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('scope_since',?)", (ts,))
    con.commit()
    if ids:
        log.info("Purge : %d offre(s) hors périmètre supprimée(s)", len(ids))
    return len(ids)


RELEVANCE_VERIFIED = 20  # score immunologie (/40) minimal pour « Emplois vérifiés »
RELEVANCE_MIN = 10       # en dessous : hors immunologie (rejet)


def relevance_review(rel: dict) -> str | None:
    """'reject' (hors immunologie), un motif « À vérifier » (lien faible), ou None (thématique confirmée)."""
    if rel["relevant"] and rel["points"] >= RELEVANCE_VERIFIED:
        return None
    if rel["relevant"] or rel["points"] >= RELEVANCE_MIN:
        return f"lien avec l'immunologie à confirmer (score {rel['points']}/40)"
    return "reject"


def recheck_existing(con, store: "Store") -> int:
    """À chaque collecte, les offres déjà enregistrées sont re-classées avec les règles en vigueur : une offre devenue
    hors périmètre (doctorat, stage, poste non postdoctoral, hors du pays) est retirée ; une offre devenue ambiguë passe
    dans « À vérifier ». Garantit que l'erreur « offres de doctorat publiées » ne peut pas se reproduire."""
    removed = 0
    ts = now_iso()
    decisions = review_decisions()
    for oid, row in list(store.offers.items()):
        d = row["obj"]
        if row["status"] == "archived":
            continue
        if not apply_decision(con, store, oid, decisions):
            removed += 1
            continue
        if decision_for(con, oid, d, decisions):
            store._save(oid)
            continue
        loc_seg = " ".join(re.findall(r"/job/([^/]+)/", (d.get("url") or "") + " " + (d.get("apply_url") or "")))
        if CTX["cc"] == "ch" and loc_seg and NON_SWISS.search(strip_accents(loc_seg.replace("-", " "))):
            remove_offer(con, store, oid, f"Poste situé hors de Suisse ({loc_seg}) d'après l'URL officielle")
            removed += 1
            continue
        if d.get("title") and "&" in d["title"]:
            d["title"] = clean_ws(html_lib.unescape(d["title"]))
            store._save(oid)
        verdict, why = postdoc_status(d.get("title", ""), d.get("text_original") or "")
        rv = relevance_review(immuno_relevance(d.get("title", ""), d.get("text_original") or "")) if d.get("text_original") else None
        reason = None
        if is_phd_offer(d.get("title", "")) or d.get("kind") in ("programme", "financement"):
            reason = "Offre de doctorat, programme doctoral ou financement détecté"
        elif d.get("job_level") and not publishable(dict(d, job_level=LEVEL_OF.get(verdict, "à vérifier"))):
            reason = "Garde-fou : offre non publiable (doctorat)"
        elif verdict == "rejet":
            reason = f"Hors périmètre après re-vérification : {why}"
        elif rv == "reject" and d.get("primary_source") != "manuel":
            reason = "Hors immunologie après re-vérification"
        elif CTX["cc"] == "ch" and not d.get("canton"):
            reason = "Localisation en Suisse non confirmée"
        elif CTX["cc"] == "fr" and not d.get("city") and d.get("in_country") is not True:
            reason = "Localisation en France non confirmée"
        if reason:
            con.execute("INSERT OR REPLACE INTO purged(id,title,institution,status,reason,ts) VALUES(?,?,?,?,?,?)",
                        (oid, d.get("title"), d.get("institution"), row["status"], reason, ts))
            for t, col in (("offers", "id"), ("offer_sources", "offer_id"), ("offer_history", "offer_id"), ("notifications", "offer_id")):
                con.execute(f"DELETE FROM {t} WHERE {col}=?", (oid,))
            store.offers.pop(oid, None)
            store.url_map = {u: o for u, o in store.url_map.items() if o != oid}
            removed += 1
            continue
        before = list(d.get("review_reasons") or [])
        # le motif « niveau » précédent est remplacé par le verdict actuel (postdoc / emploi scientifique / à vérifier)
        reasons = [r for r in before if r != d.get("level_reason")]
        level = LEVEL_OF.get(verdict, "à vérifier")
        if verdict == "a_verifier":
            reasons = [why] + [r for r in reasons if r != why]
        if rv and rv != "reject" and not any(r.startswith("lien avec l'immunologie") for r in reasons):
            reasons.append(rv)
        if level != d.get("job_level") or why != d.get("level_reason") or reasons != before:
            d["job_level"], d["level_reason"] = level, why
            apply_review(store, oid, reasons, {})
            store._save(oid)
    con.commit()
    if removed:
        log.info("Re-vérification : %d offre(s) retirée(s) (hors périmètre)", removed)
    return removed


def process_item(http, con, store: Store, item, src, run_id, stats, ts) -> str | None:
    url = item["url"]
    if url in store.url_map:
        oid = store.url_map[url]
        row = store.offers.get(oid)
        if row is None:
            return None
        store.add_source(oid, src["id"], url, ts)
        row["last_seen"] = ts
        # re-vérification complète au plus toutes les REVERIFY_HOURS heures
        lv = dt.datetime.fromisoformat(row["last_verified"])
        if dt.datetime.now(dt.timezone.utc) - lv < dt.timedelta(hours=REVERIFY_HOURS):
            store._save(oid)
            return oid
    elif recently_rejected(con, url):
        return None
    dec = cached_decisions().get(url)
    if dec and dec["decision"] == "exclure":
        reject(con, item, f"Revue individuelle : {dec['reason']}", src["id"])
        return None
    verdict, why = postdoc_status(item["title"], "")
    # rejet immédiat sur l'intitulé : doctorat, stage/formation/bourse, poste permanent ou technique
    if verdict == "rejet" and not why.startswith(("pas un emploi postdoctoral", "doctorat non exigé")):
        reject(con, item, why, src["id"])
        return None
    try:
        fetch_detail(http, item, src)
    except LookupError as e:
        reject(con, item, f"page indisponible ({e})", src["id"])
        return None
    except Exception as e:
        con.execute("INSERT INTO errors(run_id,ts,source_id,url,message) VALUES(?,?,?,?,?)",
                    (run_id, now_iso(), src["id"], url, f"Détail : {e!r}"[:500]))
        return None
    title = clean_ws(html_lib.unescape(item.get("clean_title") or item["title"]))
    item["clean_title"] = title
    verdict, why = postdoc_status(title, item.get("text", ""))
    if verdict == "rejet":
        reject(con, item, why, src["id"])
        return None
    review = [why] if verdict == "a_verifier" else []
    rel = immuno_relevance(title, item.get("text", ""))
    rv = relevance_review(rel)
    if rv == "reject":
        reject(con, item, f"hors immunologie (score {rel['points']}/40)", src["id"])
        return None
    if rv:
        review.append(rv)
    o = build_offer(item, src, ts)
    expired = offer_expired(o, item)
    if expired:
        reject(con, item, expired, src["id"])
        return None
    review += verification_issues(http, o, src["id"])
    if CTX["cc"] == "fr":
        # France : on écarte les offres situées ailleurs (le tableau de la SFI publie aussi le Québec, la Belgique…)
        head = strip_accents(" ".join([item.get("city") or "", str(item.get("country") or ""), title, (item.get("text") or "")[:1500]]))
        if item.get("country") and item["country"] != "France":
            reject(con, item, "hors de France", src["id"])
            return None
        if not o.get("city") and NON_FR.search(head):
            reject(con, item, "hors de France", src["id"])
            return None
        if not o.get("city") and o.get("in_country") is not True:
            reject(con, item, "localisation en France non confirmée", src["id"])
            return None
    else:
        blob = " ".join([o.get("city") or "", item.get("city") or "", str(item.get("country") or "")])
        if o["swiss"] is not True and (NON_SWISS.search(strip_accents(blob)) or (item.get("country") and item["country"] != "Switzerland")):
            reject(con, item, "hors de Suisse", src["id"])
            return None
        if NON_SWISS.search(strip_accents(item.get("city") or "")) and not o.get("canton"):
            reject(con, item, "hors de Suisse", src["id"])
            return None
        if not o.get("canton"):
            # les agrégateurs internationaux (jobs.ac.uk, Nature) mêlent d'autres pays : la Suisse doit être confirmée
            reject(con, item, "localisation en Suisse non confirmée", src["id"])
            return None
    o["job_level"] = LEVEL_OF.get(verdict, "à vérifier")
    o["level_reason"] = why
    oid, is_new = store.upsert(o, src["id"], ts)
    store.add_source(oid, src["id"], url, ts)
    apply_review(store, oid, review, o)
    if not apply_decision(con, store, oid, cached_decisions()):
        return None
    stats["candidates"] += 1
    if is_new:
        stats["new"] += 1
    return oid


# ---------------------------------------------------------------- re-vérification / statuts

def reverify(http, con, store: Store, seen: set, run_id, ts, healthy: set | None = None):
    td = today()
    for oid, row in list(store.offers.items()):
        o = row["obj"]
        if row["status"] == "archived":
            continue
        dl = o.get("deadline")
        if dl and dl < td.isoformat():
            if row["status"] != "expired":
                store.set_status(oid, "expired", f"Date limite dépassée ({dl})")
            exp_since = (td - dt.date.fromisoformat(dl)).days
            if exp_since > 30:
                store.set_status(oid, "archived", "Expirée depuis plus de 30 jours")
            continue
        if o.get("status_hint") == "uncertain":
            continue
        if oid in seen:
            if row["status"] not in ("active",) and not o.get("review_reasons"):
                store.set_status(oid, "active", "Présente dans les sources")
            continue
        lv = dt.datetime.fromisoformat(row["last_verified"])
        if dt.datetime.now(dt.timezone.utc) - lv < dt.timedelta(hours=REVERIFY_HOURS):
            continue
        # plus listée : on vérifie la page de l'annonce
        try:
            r = http.get(o["url"], allow_redirects=True)
            code = r.status_code
        except Exception as e:
            code = None
            con.execute("INSERT INTO errors(run_id,ts,source_id,url,message) VALUES(?,?,?,?,?)",
                        (run_id, now_iso(), "verification", o["url"], repr(e)[:300]))
        if code in (404, 410) or (code == 200 and ("offre-depubliee" in r.url or re.search(r"(no longer available|nicht mehr verf|plus disponible|expired|abgelaufen|n'est plus|position has been filled|stelle ist besetzt|a été dépubliée|offre (est )?(close|clôturée|pourvue)|cette offre n'est plus)", r.text[:20000], re.I))):
            row["fail_count"] = (row.get("fail_count") or 0) + 1
            if row["fail_count"] >= 2 or o.get("primary_source") == "manuel":
                store.set_status(oid, "closed", f"Annonce retirée de la source (HTTP {code})")
                store.set_status(oid, "archived", "Offre fermée ou pourvue")
            else:
                store.set_status(oid, "uncertain", f"Annonce introuvable (HTTP {code}) — nouvelle vérification prévue")
        elif code == 200:
            row["last_verified"] = ts
            row["fail_count"] = 0
            if row["status"] == "uncertain" and o.get("primary_source") != "manuel":
                pass
            elif o.get("primary_source") not in ("manuel",) and row["status"] == "active":
                # une source bloquée / vide lors de ce passage ne prouve pas que l'offre a disparu
                if healthy is None or any(s in healthy for s in o.get("sources", [])):
                    store.set_status(oid, "uncertain", "Page toujours en ligne mais plus listée sur le portail source")
            store._save(oid)
        elif code in (401, 403, 429) or code is None:
            pass  # accès refusé ou réseau : on ne conclut rien
        else:
            store.set_status(oid, "uncertain", f"Vérification impossible (HTTP {code})")


# ---------------------------------------------------------------- offres ajoutées manuellement (recherche web)

def manual_items() -> list[dict]:
    if not manual_path().exists():
        return []
    return json.loads(manual_path().read_text(encoding="utf-8"))


def process_manual(http, con, store, run_id, ts, seen, stats):
    """Offres trouvées par recherche web hors des portails surveillés : on re-télécharge la page officielle à chaque
    vérification ; les champs saisis manuellement (vérifiés à la main sur la source) complètent l'extraction."""
    for m in manual_items():
        url = m["url"]
        oid = store.url_map.get(url)
        if oid and oid in store.offers:
            row = store.offers[oid]
            lv = dt.datetime.fromisoformat(row["last_verified"])
            if dt.datetime.now(dt.timezone.utc) - lv < dt.timedelta(hours=REVERIFY_HOURS):
                seen.add(oid)
                row["obj"]["status_hint"] = m.get("status_hint")
                if m.get("status_hint") == "uncertain" and row["status"] == "active":
                    store.set_status(oid, "uncertain", m.get("status_reason") or "Statut à confirmer")
                continue
        item = {"title": m["title"], "url": url, "is_pdf": url.lower().endswith(".pdf"), "lab": m.get("lab"),
                "city": m.get("city")}
        src = {"id": "manuel", "institution": m.get("institution", "")}
        try:
            fetch_detail(http, item, src)
        except Exception as e:
            con.execute("INSERT INTO errors(run_id,ts,source_id,url,message) VALUES(?,?,?,?,?)",
                        (run_id, now_iso(), "manuel", url, f"Vérification : {e!r}"[:400]))
            if oid:
                store.set_status(oid, "uncertain", f"Page officielle injoignable ({e.__class__.__name__})")
            continue
        title = m.get("title") or item.get("clean_title") or item["title"]
        verdict, why = postdoc_status(title, (item.get("text") or "") + "\n" + json.dumps(m.get("fields") or {}, ensure_ascii=False))
        if verdict == "rejet":
            con.execute("INSERT INTO errors(run_id,ts,source_id,url,message) VALUES(?,?,?,?,?)",
                        (run_id, now_iso(), "manuel", url, f"Offre manuelle écartée : {why}"[:400]))
            if oid:
                store.set_status(oid, "archived", f"Hors périmètre : {why}")
            continue
        o = build_offer(item, src, ts)
        for k, v in (m.get("fields") or {}).items():
            o[k] = v
        expired = offer_expired(o, item)
        if expired:
            if oid:
                store.set_status(oid, "expired", expired)
            continue
        review = [why] if verdict == "a_verifier" else []
        review += [r for r in (m.get("review") or [])]
        review += verification_issues(http, o)
        o["job_level"] = LEVEL_OF.get(verdict, "à vérifier")
        o["level_reason"] = why
        o["title"] = title
        o["kind"] = "offre"
        o["primary_source"] = "manuel"
        o["found_via"] = m.get("found_via")
        o["manual_note"] = m.get("note")
        o["relevance"] = immuno_relevance(o["title"], (item.get("text") or "") + " " + (m.get("fields", {}).get("description") or ""))
        o["domains"] = m.get("domains") or o["relevance"]["domains"]
        if m.get("institution"):
            o["institution"] = m["institution"]
        oid2, is_new = store.upsert(o, "manuel", ts)
        store.add_source(oid2, "manuel", url, ts)
        for k in ("domains", "institution", "found_via", "manual_note", "title"):
            store.offers[oid2]["obj"][k] = o.get(k)
        for k, v in (m.get("fields") or {}).items():
            store.offers[oid2]["obj"][k] = v
        apply_review(store, oid2, review, o)
        seen.add(oid2)
        stats["candidates"] += 1
        stats["new"] += int(is_new)


# ---------------------------------------------------------------- traduction

def translate_pending(con, store: Store, budget_s: float = 900):
    from .translate import translate

    t0 = time.time()
    for oid, row in store.offers.items():
        o = row["obj"]
        if row["status"] == "archived" or o.get("lang") == "fr":
            if o.get("lang") == "fr" and not o.get("text_fr"):
                o["text_fr"] = o.get("text_original")
                o["title_fr"] = o["title"]
                o["translation"] = "original en français"
                store._save(oid)
            continue
        if o.get("text_fr") and o.get("translation_hash") == sha(o.get("text_original", "")):
            continue
        if time.time() - t0 > budget_s:
            break
        src = o.get("lang", "en")
        txt = o.get("text_original") or ""
        h = sha(src + txt)
        cached = con.execute("SELECT fr FROM translations WHERE h=?", (h,)).fetchone()
        fr = cached["fr"] if cached else translate(txt[:8000], src)
        if fr is None:
            return
        if not cached:
            con.execute("INSERT OR REPLACE INTO translations(h,lang,fr,ts) VALUES(?,?,?,?)", (h, src, fr, now_iso()))
        o["text_fr"] = fr
        if o.get("primary_source") == "manuel" and re.search(r"[àéèêç]| : |doctora[lt]", o["title"]):
            o["title_fr"] = o["title"]  # intitulé déjà rédigé en français
        else:
            tf = translate(o["title"], src) or o["title"]
            # sigles (IRB, EPFL, PhD, UZH…) altérés par la traduction automatique -> on garde l'intitulé original
            acr = set(re.findall(r"\b[A-Z]{2,}[a-z]?\b", o["title"])) - {"PHD"}
            o["title_fr"] = tf if all(a in tf for a in acr - {"PhD"}) else o["title"]
        o["translation"] = "Traduction automatique hors-ligne (Argos Translate) — se référer au texte original en cas de doute"
        o["translation_hash"] = sha(txt)
        store._save(oid)
        con.commit()


# ---------------------------------------------------------------- notifications

def make_notifications(con, store: Store, threshold: int):
    td = today()
    for oid, row in store.offers.items():
        o = row["obj"]
        if row["status"] != "active":
            continue
        sc = (o.get("score") or {}).get("total", 0)
        fs = row["first_seen"][:10]
        if (td - dt.date.fromisoformat(fs)).days <= 1 and sc >= threshold:
            nid = f"new-{oid}"
            con.execute("INSERT OR IGNORE INTO notifications(id,ts,type,offer_id,title,body,score) VALUES(?,?,?,?,?,?,?)",
                        (nid, now_iso(), "new", oid, f"Nouvelle offre : {o['title'][:120]}",
                         f"{o.get('institution')} — {o.get('city') or ''} — score {sc}/100", sc))
        dl = o.get("deadline")
        if dl:
            left = (dt.date.fromisoformat(dl) - td).days
            for lim in (7, 2):
                if 0 <= left <= lim:
                    nid = f"dl{lim}-{oid}"
                    con.execute("INSERT OR IGNORE INTO notifications(id,ts,type,offer_id,title,body,score) VALUES(?,?,?,?,?,?,?)",
                                (nid, now_iso(), "deadline", oid, f"Date limite dans {left} jour(s)",
                                 f"{o['title'][:120]} — {o.get('institution')} (limite : {dl})", sc))
                    break


# ---------------------------------------------------------------- exécution

def run(trigger: str = "manuel", only: list[str] | None = None, do_translate: bool = True, threshold: int = 50, country: str = "ch") -> dict:
    CTX["cc"] = country
    con = db()
    purged = purge_out_of_scope(con)
    http = Http()
    ts = now_iso()
    cur = con.execute("INSERT INTO runs(started, trigger) VALUES(?,?)", (ts, trigger))
    run_id = cur.lastrowid
    con.commit()
    store = Store(con)
    totals_recheck = recheck_existing(con, store)
    seen: set[str] = set()
    healthy: set[str] = {"manuel"}  # sources ayant réellement renvoyé des annonces lors de ce passage
    totals = {"sources_ok": 0, "sources_ko": 0, "items": 0, "candidates": 0, "new": 0, "purged": purged, "rechecked_removed": totals_recheck}
    in_ci = bool(os.environ.get("GITHUB_ACTIONS"))
    for src in sources_for(country):
        if only and src["id"] not in only:
            continue
        if in_ci and src.get("pc_only"):
            # API Workday : HTTP 429 systématique depuis les serveurs GitHub -> collectée par l'ordinateur (tâche
            # horaire) ; on ne la sollicite pas inutilement et ses offres ne sont pas considérées comme disparues
            log.info("Source %-10s : collectée depuis l'ordinateur (refusée aux serveurs GitHub)", src["id"])
            con.execute("INSERT INTO source_status(run_id,source_id,ok,items,candidates,new,error,duration,ts,state,detail) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (run_id, src["id"], None, None, 0, 0, None, 0, now_iso(), "ordinateur",
                                                          src.get("pc_reason") or "Refusée aux serveurs GitHub (HTTP 429) : collectée par la tâche horaire de l'ordinateur"))
            continue
        t0 = time.time()
        stats = {"candidates": 0, "new": 0}
        err = None
        items = []
        try:
            items = ADAPTERS[src["type"]](http, src)
            for it in items:
                try:
                    oid = process_item(http, con, store, it, src, run_id, stats, ts)
                    if oid:
                        seen.add(oid)
                except Exception as e:
                    con.execute("INSERT INTO errors(run_id,ts,source_id,url,message) VALUES(?,?,?,?,?)",
                                (run_id, now_iso(), src["id"], it.get("url"), repr(e)[:500]))
                    log.warning("Item %s : %r", it.get("url"), e)
            totals["sources_ok"] += 1
        except SourceBlocked as e:
            err = f"Source bloquée : {e}"
        except Exception as e:
            err = f"{e.__class__.__name__}: {e}"[:500]
            log.debug(traceback.format_exc())
        if err:
            totals["sources_ko"] += 1
            con.execute("INSERT INTO errors(run_id,ts,source_id,url,message) VALUES(?,?,?,?,?)",
                        (run_id, now_iso(), src["id"], src.get("url") or src.get("home"), err))
            log.warning("Source %s en échec : %s", src["id"], err)
        if err is None and items:
            healthy.add(src["id"])
        totals["items"] += len(items)
        totals["candidates"] += stats["candidates"]
        totals["new"] += stats["new"]
        diag = src.pop("_diag", None)
        if err:
            state, detail = "inaccessible", err
        elif items:
            state, detail = "ok", f"{len(items)} annonce(s) candidate(s) lue(s)"
        elif diag is not None and diag["links"] == 0:
            state, detail = "aucune_annonce", ("Page consultée mais aucune annonce listée (recherche vide ou page modifiée) : "
                                               + " | ".join(diag["empty_pages"]))[:500]
        else:
            state, detail = "aucune_offre", "Source consultée : annonces présentes, mais aucune ne correspond au périmètre"
        con.execute("INSERT INTO source_status(run_id,source_id,ok,items,candidates,new,error,duration,ts,state,detail) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (run_id, src["id"], int(err is None), len(items), stats["candidates"], stats["new"], err,
                     round(time.time() - t0, 1), now_iso(), state, detail))
        con.commit()
        log.info("Source %-10s : %3d items, %2d retenues, %2d nouvelles [%s] %s", src["id"], len(items), stats["candidates"],
                 stats["new"], state, ("— " + err) if err else ("— " + detail if state == "aucune_annonce" else ""))
    if not only or "manuel" in only:
        t0 = time.time()
        stats = {"candidates": 0, "new": 0}
        process_manual(http, con, store, run_id, ts, seen, stats)
        con.execute("INSERT INTO source_status(run_id,source_id,ok,items,candidates,new,error,duration,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                    (run_id, "manuel", 1, len(manual_items()), stats["candidates"], stats["new"], None, round(time.time() - t0, 1), now_iso()))
        totals["new"] += stats["new"]
        con.commit()
    if not only:
        reverify(http, con, store, seen, run_id, ts, healthy)
    con.commit()
    # contacts des laboratoires (annuaire) : rapprochement par nom de PI
    try:
        from .labs import attach_lab_contacts
        attach_lab_contacts(con, store)
    except Exception as e:
        log.warning("Rapprochement labos : %r", e)
    for oid, row in store.offers.items():
        o = row["obj"]
        o["first_seen"] = row["first_seen"]
        o["contacts"] = dedupe_contacts(o.get("contacts") or [])
        o["score"] = scoring.compute(o)
        store._save(oid)
    con.commit()
    if do_translate:
        translate_pending(con, store)
    make_notifications(con, store, threshold)
    totals["requests"] = http.requests_count
    con.execute("UPDATE runs SET finished=?, stats=? WHERE id=?", (now_iso(), json.dumps(totals), run_id))
    con.commit()
    from .export import export_all

    export_all(con, country)
    try:
        from .notify import dispatch

        dispatch(con, country)
    except Exception as e:
        log.warning("Notifications : %r", e)
    con.close()
    log.info("Collecte terminée : %s", totals)
    return totals
