"""Annuaire des laboratoires d'immunologie.

labs_seed.json contient des laboratoires identifiés par recherche (nom, PI, page officielle). À chaque vérification,
la page officielle est re-téléchargée : le laboratoire n'est marqué « vérifié » que si le nom du responsable y figure,
et seuls les e-mails/téléphones présents LITTÉRALEMENT sur ces pages sont retenus."""
from __future__ import annotations

import json
import logging
import re

from .classify import locate, normalize_institution
from .common import ROOT, Http, now_iso
from .extract import EMAIL_RE, PHONE_RE, BAD_EMAIL, html_to_text, name_for_email, strip_accents, _deobfuscate

log = logging.getLogger(__name__)
SEED = ROOT / "collector" / "labs_seed.json"


def _surname(pi: str) -> str:
    parts = [p for p in re.sub(r"(Prof\.?|Dr\.?|PD|MD|PhD|med\.)", " ", pi).split() if len(p) > 1]
    return strip_accents(parts[-1]).lower() if parts else ""


def _full_text(html: str) -> str:
    from bs4 import BeautifulSoup

    t = html_to_text(html, prefer_main=False)
    if len(t) < 300:  # certains gabarits (ex. unibe.ch) échappent à l'extraction « propre »
        s = BeautifulSoup(html, "lxml")
        for x in s(["script", "style", "noscript"]):
            x.decompose()
        t = re.sub(r"[ \t]+", " ", s.get_text("\n"))
        t = re.sub(r"\n\s*\n+", "\n", t)
    title = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
    return ((title.group(1).strip() + "\n") if title else "") + t


def _extract(html: str, url: str, pi: str, ts: str) -> tuple[bool, list[dict], str]:
    text = _deobfuscate(_full_text(html))
    sur = _surname(pi)
    pi_found = bool(sur) and sur in strip_accents(text).lower()
    contacts = []
    emails = [m.group(1) for m in re.finditer(r"mailto:([^\"'?>\s]+)", html, re.I)] + EMAIL_RE.findall(text)
    seen = set()
    for e in emails:
        e = e.strip(".,;:()<> ").lower()
        if e in seen or not EMAIL_RE.fullmatch(e) or BAD_EMAIL.search(e):
            continue
        seen.add(e)
        name = name_for_email(e, text)
        local = e.split("@")[0]
        is_pi = bool(sur) and len(sur) > 2 and (sur[:5] in strip_accents(local).lower().replace(".", "") or (name and sur in strip_accents(name).lower()))
        role = "Responsable du laboratoire / PI" if is_pi else ("Secrétariat / contact du laboratoire" if not name else "Membre / contact du laboratoire")
        phone = None
        i = text.lower().find(e)
        if i >= 0:
            pm = PHONE_RE.search(text[max(0, i - 200): i + 200])
            phone = pm.group(0) if pm else None
        full_pi = pi if (pi and len(pi.split()) > 1) else None
        contacts.append({"name": (name or full_pi) if is_pi else name, "role": role, "email": e, "phone": phone,
                         "linkedin": None, "institutional_page": url if is_pi else None, "lab_page": url,
                         "source_url": url, "verified_at": ts, "verified": True,
                         "verification": "Adresse relevée telle quelle sur la page officielle"})
    li = re.search(r"https?://(?:[a-z]{2,3}\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+", html)
    if li:
        for c in contacts:
            if (c.get("role") or "").startswith("Responsable"):
                c["linkedin"] = li.group(0)
                break
    return pi_found, contacts, text


def _page_contacts(http: Http, url: str, pi: str, ts: str) -> tuple[bool, list[dict], str | None, str | None]:
    """Renvoie (pi_trouvé, contacts, erreur, nom_de_labo_lu_sur_la_page)."""
    from urllib.parse import urljoin, urlparse
    from bs4 import BeautifulSoup

    r = http.get(url)
    if r.status_code >= 400:
        return False, [], f"HTTP {r.status_code}", None
    html = r.text
    pi_found, contacts, text = _extract(html, url, pi, ts)
    heading = None
    m = re.search(r"Welcome to the ([A-Z][\w\-]+(?: [A-Z][\w\-]+)?) [Ll]ab", text) or re.search(r"^([A-Z][\w\-]+(?:[ -][A-Z][\w\-]+)?) Lab(?![a-z])", text, re.M)
    if m:
        heading = m.group(1)
    sur = _surname(pi or heading or "")
    # e-mail du responsable absent : on suit au plus deux liens « membres / équipe / contact » du même site
    if not any((c.get("role") or "").startswith("Responsable") for c in contacts):
        s = BeautifulSoup(html, "lxml")
        host = urlparse(r.url).netloc
        nxt = []
        for a in s.find_all("a", href=True):
            lab = a.get_text(" ", strip=True).lower()
            u2 = urljoin(r.url, a["href"]).split("#")[0]
            if urlparse(u2).netloc == host and u2 != r.url and re.search(r"(group members|members|team|people|staff|contact|équipe|mitarbeit)", lab):
                if u2 not in nxt:
                    nxt.append(u2)
        for u2 in nxt[:2]:
            try:
                r2 = http.get(u2)
                if r2.status_code < 400:
                    f2, c2, _ = _extract(r2.text, u2, pi or heading or "", ts)
                    pi_found |= f2
                    known = {c["email"] for c in contacts}
                    contacts += [c for c in c2 if c["email"] not in known]
            except Exception:
                pass
    if heading and not pi:
        pi_found = True
    contacts.sort(key=lambda c: (c["role"] != "Responsable du laboratoire / PI",))
    return pi_found, contacts[:5], None, heading


def seed_path(cc: str = "ch"):
    return ROOT / "collector" / ("labs_seed.json" if cc == "ch" else f"labs_seed_{cc}.json")


def verify_labs(cc: str = "ch"):
    from .pipeline import CTX, db

    CTX["cc"] = cc
    seed_file = seed_path(cc)
    if not seed_file.exists():
        return
    seed = json.loads(seed_file.read_text(encoding="utf-8"))
    con = db(cc)
    http = Http()
    ts = now_iso()
    ok = 0
    for L in seed:
        lab = dict(L)
        if cc == "fr":
            from .geo_fr import locate_fr, normalize_institution_fr
            inst, city, la, ln = normalize_institution_fr(L.get("institution", ""))
            geo = locate_fr(L.get("city") or city or "")
            lab.update({"institution": L.get("institution") or inst, "city": geo.get("city") or L.get("city"),
                        "dept_name": geo.get("department"), "dept_code": geo.get("dept_code"), "region": geo.get("region"),
                        "canton": None, "canton_name": None,
                        "lat": L.get("lat") or la or geo.get("lat"), "lng": L.get("lng") or ln or geo.get("lng")})
        else:
            inst, city, la, ln = normalize_institution(L.get("institution", ""))
            geo = locate(L.get("city") or city)
            lab.update({"institution": inst or L.get("institution"), "city": geo["city"], "canton": geo["canton"],
                        "canton_name": geo["canton_name"], "lat": L.get("lat") or la or geo["lat"], "lng": L.get("lng") or ln or geo["lng"]})
        contacts, errs, found_any = [], [], False
        lab["pi"] = L.get("pi")
        for u in [L.get("url"), L.get("pi_page")]:
            if not u:
                continue
            try:
                found, cs, err, heading = _page_contacts(http, u, L.get("pi") or "", ts)
                if heading and not lab.get("pi"):
                    lab["pi"] = f"{heading} (nom indiqué sur la page du laboratoire)"
                    lab["pi_from_page"] = True
                found_any |= found
                if err:
                    errs.append(f"{u} : {err}")
                for c in cs:
                    if c["email"] not in {x["email"] for x in contacts}:
                        contacts.append(c)
            except Exception as e:
                errs.append(f"{u} : {e.__class__.__name__}")
        lab["contacts"] = contacts
        lab["pi_confirmed"] = found_any
        lab["verification"] = ("Responsable confirmé sur la page officielle" if found_any else
                               "Responsable non retrouvé sur la page (à vérifier)") + (f" — erreurs : {'; '.join(errs)}" if errs else "")
        lab["status"] = "vérifié" if found_any and not errs else ("incertain" if found_any or contacts else "injoignable")
        ok += found_any
        con.execute("INSERT INTO labs(id,data,last_verified) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data, last_verified=excluded.last_verified",
                    (L["id"], json.dumps(lab, ensure_ascii=False), ts))
        con.commit()
    log.info("Laboratoires vérifiés : %d/%d", ok, len(seed))
    con.close()


def attach_lab_contacts(con, store):
    """Complète les offres : si un PI cité dans l'offre correspond à un laboratoire de l'annuaire, on ajoute
    ses coordonnées vérifiées (avec la source)."""
    labs = [json.loads(r["data"]) for r in con.execute("SELECT data FROM labs")]
    idx = []
    for L in labs:
        s = _surname(L.get("pi") or "")
        if s and len(s) > 3:
            idx.append((s, L))
    for oid, row in store.offers.items():
        o = row["obj"]
        blob = strip_accents(" ".join([o.get("title") or "", o.get("lab") or "", (o.get("text_original") or "")[:5000]])).lower()
        matched = []
        for s, L in idx:
            if re.search(rf"\b{re.escape(s)}\b", blob) and (L.get("institution") == o.get("institution") or (o.get("city") and o.get("city") == L.get("city"))):
                matched.append(L)
        o["lab_ids"] = [L["id"] for L in matched]
        known = {c.get("email") for c in o.get("contacts", []) if c.get("email")}
        for L in matched:
            for c in L.get("contacts", []):
                if c.get("email") and c["email"] not in known and (c.get("role") or "").startswith("Responsable"):
                    c2 = dict(c)
                    c2["verification"] = f"Coordonnées relevées sur la page officielle du laboratoire ({L['name']})"
                    o.setdefault("contacts", []).append(c2)
                    known.add(c["email"])
                    # retire l'entrée « PI sans e-mail » correspondante
                    o["contacts"] = [x for x in o["contacts"] if not (not x.get("email") and x.get("name") and _surname(x["name"]) == _surname(L.get("pi") or ""))]
