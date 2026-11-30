"""Registre des sources surveillées et adaptateurs de collecte.

Chaque adaptateur renvoie une liste d'« items bruts » : dict(title, url, [text], [html], [hints...]).
Le pipeline décide ensuite s'il faut télécharger la page de détail, filtrer, enrichir.

Règles : uniquement des pages publiques autorisées par robots.txt, délai entre requêtes, aucune tentative de
contournement d'une protection anti-bot. Les sources bloquées sont documentées dans le rapport des sources."""
from __future__ import annotations

import io
import json
import re
from urllib.parse import urljoin, quote_plus

from bs4 import BeautifulSoup

from .classify import listing_candidate
from .common import Http, clean_ws, looks_blocked
from .extract import html_to_text, strip_accents


class SourceBlocked(Exception):
    pass


def _check(r, url):
    why = looks_blocked(r)
    if why:
        raise SourceBlocked(why)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code} sur {url}")


# ---------------------------------------------------------------- adaptateurs

def html_list(http: Http, src: dict) -> list[dict]:
    """Page(s) de liste HTML : on garde les liens dont l'intitulé évoque un postdoc ou un poste de chercheur."""
    items, seen = [], set()
    urls = src["urls"] if "urls" in src else [src["url"]]
    link_rx = re.compile(src["link"], re.I)
    diag = src["_diag"] = {"pages": 0, "links": 0, "empty_pages": []}
    for u in urls:
        pages = [u]
        for p in range(src.get("pages", 1) - 1):
            pages.append(src["page_fmt"].format(url=u, n=p + 1, row=(p + 1) * src.get("page_size", 25)))
        for pu in pages:
            r = http.post(pu, data=src["post"]) if src.get("post") else http.get(pu)
            _check(r, pu)
            s = BeautifulSoup(r.text, "lxml")
            diag["pages"] += 1
            found = 0
            for a in s.find_all("a", href=True):
                href = a["href"].strip()
                if not link_rx.search(href):
                    continue
                full = urljoin(pu, href).split("#")[0]
                title = clean_ws(a.get_text(" ", strip=True))
                if src.get("title_sel"):
                    t2 = a.select_one(src["title_sel"])
                    if t2:
                        title = clean_ws(t2.get_text(" ", strip=True))
                if len(title) < 8:
                    continue
                found += 1
                diag["links"] += 1
                if full in seen:
                    continue
                seen.add(full)
                if src.get("prefilter", True) and not listing_candidate(title):
                    continue
                items.append({"title": title[:300], "url": full, "listing_text": title})
            if found == 0:
                if len(diag["empty_pages"]) < 3:
                    t = s.title.get_text(" ", strip=True)[:80] if s.title else ""
                    diag["empty_pages"].append(f"HTTP {r.status_code}, {len(r.text)} octets, titre « {t} », URL finale {r.url[:120]}")
                break
    return items


def prospective(http: Http, src: dict) -> list[dict]:
    """API publique JSON de l'ATS prospective.ch (UZH, Université de Berne, Inselspital…)."""
    items, off = [], 0
    while True:
        u = f"https://ohws.prospective.ch/public/v1/medium/{src['medium']}/jobs?lang=en&offset={off}&limit=100"
        r = http.get(u)
        _check(r, u)
        d = r.json()
        jobs = d.get("jobs", [])
        for j in jobs:
            title = clean_ws(j.get("title", ""))
            if not listing_candidate(title):
                continue
            z = j.get("szas", {}) or {}
            parts = []
            for k, lab in [("sza_introduction", ""), ("sza_tasks", "Tasks"), ("sza_requirements", "Your profile"),
                           ("sza_education", "Education"), ("sza_benefits", "We offer"), ("sza_benefits_2", ""),
                           ("sza_benefits_3", ""), ("sza_benefits_4", ""), ("sza_application", "Application"),
                           ("sza_starting_date", "Starting date"), ("sza_email", "Contact")]:
                v = z.get(k)
                if v:
                    v = html_to_text(f"<div>{v}</div>", prefer_main=False) if "<" in str(v) else str(v)
                    parts.append((lab + ":\n" if lab else "") + v)
            attrs = j.get("attributes", {}) or {}
            dept = "; ".join(sum([v for k, v in attrs.items() if k.startswith("70")], []))
            text = clean_ws("\n\n".join(parts))
            items.append({
                "title": title,
                "url": (j.get("links") or {}).get("directlink") or f"https://ohws.prospective.ch/public/v1/jobs/{j.get('viewkey')}",
                "text": text,
                "html": "<div>" + " ".join(str(z.get(k, "")) for k in z) + "</div>",
                "date_published": (j.get("start_date") or "")[:10] or None,
                "publication_end": (j.get("end_date") or "")[:10] or None,
                "city": z.get("sza_location.city"),
                "lab": dept or None,
                "start_text": z.get("sza_starting_date"),
                "pensum": z.get("sza_pensum"),
                "employment_type": z.get("sza_employment_type"),
                "lang": j.get("language"),
                "detail_fetched": True,
            })
        off += 100
        if off >= d.get("total", 0) or not jobs:
            break
    return items


def workday(http: Http, src: dict) -> list[dict]:
    """API JSON publique des sites carrière Workday (Roche, Novartis, CSL Behring)."""
    base = f"https://{src['tenant']}.{src['wd']}.myworkdayjobs.com"
    api = f"{base}/wday/cxs/{src['tenant']}/{src['site']}"
    items, seen = [], set()
    for q in src.get("queries", ["Postdoctoral"]):
        off = 0
        while off < 200:
            r = http.post(api + "/jobs", json={"appliedFacets": {}, "limit": 20, "offset": off, "searchText": q},
                          headers={"Accept": "application/json", "Content-Type": "application/json"})
            _check(r, api)
            d = r.json()
            posts = d.get("jobPostings", [])
            for p in posts:
                path = p.get("externalPath")
                if not path or path in seen:
                    continue
                seen.add(path)
                title = clean_ws(p.get("title", ""))
                loc = p.get("locationsText", "") or ""
                if not listing_candidate(title):
                    continue
                items.append({"title": title, "url": f"{base}/{src['site']}{path}", "api_detail": api + path,
                              "city": loc, "listing_text": title + " " + loc})
            off += 20
            if off >= d.get("total", 0) or not posts:
                break
    return items


def workday_detail(http: Http, item: dict) -> dict:
    r = http.get(item["api_detail"], headers={"Accept": "application/json"})
    _check(r, item["api_detail"])
    info = r.json().get("jobPostingInfo", {})
    html = info.get("jobDescription", "")
    loc = " ".join([info.get("location", "")] + (info.get("additionalLocations") or []))
    item.update({
        "html": html,
        "text": html_to_text(f"<div>{html}</div>", prefer_main=False),
        "date_published": info.get("startDate"),
        "city": loc or item.get("city"),
        "apply_url": info.get("externalUrl"),
        "country": (info.get("country") or {}).get("descriptor"),
        "detail_fetched": True,
    })
    return item


PHENOM_DDO = re.compile(r"phApp\.ddo\s*=\s*(\{.*?\});\s*phApp", re.S)


def _phenom_ddo(text: str) -> dict:
    m = PHENOM_DDO.search(text)
    return json.loads(m.group(1)) if m else {}


def phenom(http: Http, src: dict) -> list[dict]:
    """Sites carrière Phenom (careers.roche.com…) : pages de recherche publiques, données intégrées au HTML (phApp.ddo).
    Alternative autorisée (robots.txt) à l'API Workday, qui refuse les serveurs de GitHub (HTTP 429)."""
    items, seen = [], set()
    for q in src["queries"]:
        for start in range(0, src.get("max", 50), 10):
            u = f"{src['base']}/search-results?keywords={quote_plus(q)}&from={start}&s=1"
            r = http.get(u)
            _check(r, u)
            data = (_phenom_ddo(r.text).get("eagerLoadRefineSearch") or {})
            jobs = (data.get("data") or {}).get("jobs") or []
            for j in jobs:
                jid = j.get("jobId")
                if not jid or jid in seen:
                    continue
                seen.add(jid)
                if src.get("country_filter") and j.get("country") != src["country_filter"]:
                    continue
                title = clean_ws(j.get("title", ""))
                if not listing_candidate(title):
                    continue
                items.append({"title": title, "url": f"{src['base']}/job/{jid}", "phenom": True,
                              "city": j.get("location") or j.get("city"), "country": j.get("country"),
                              "date_published": (j.get("postedDate") or "")[:10] or None,
                              "apply_url": j.get("applyUrl"), "listing_text": title})
            if start + 10 >= (data.get("totalHits") or 0) or not jobs:
                break
    return items


def phenom_detail(http: Http, item: dict) -> dict:
    r = http.get(item["url"])
    if r.status_code in (404, 410):
        raise LookupError(f"HTTP {r.status_code}")
    _check(r, item["url"])
    job = ((_phenom_ddo(r.text).get("jobDetail") or {}).get("data") or {}).get("job") or {}
    if not job:
        raise LookupError("annonce absente de la page (offre retirée ?)")
    html = job.get("description") or ""
    item.update({
        "html": f"<div>{html}</div>",
        "text": html_to_text(f"<div>{html}</div>", prefer_main=False),
        "clean_title": clean_ws(job.get("title") or item["title"]),
        "city": job.get("location") or job.get("address") or item.get("city"),
        "country": job.get("country") or item.get("country"),
        "date_published": (job.get("postedDate") or "")[:10] or item.get("date_published"),
        "publication_end": (job.get("postingEndDate") or "")[:10] or None,
        "apply_url": job.get("applyUrl") or item.get("apply_url"),
        "detail_fetched": True,
    })
    return item


def pdf_links(http: Http, src: dict) -> list[dict]:
    """Page listant des annonces sous forme de PDF (ex. IRB Bellinzona)."""
    r = http.get(src["url"])
    _check(r, src["url"])
    s = BeautifulSoup(r.text, "lxml")
    out = []
    for a in s.find_all("a", href=True):
        href = urljoin(src["url"], a["href"])
        if not href.lower().endswith(".pdf"):
            continue
        name = href.rsplit("/", 1)[-1]
        if not re.search(src.get("pdf_filter", r"post[-_ ]?doc"), name, re.I):
            continue
        out.append({"title": name, "url": href, "is_pdf": True, "listing_page": src["url"]})
    return out


def pdf_text(http: Http, url: str) -> str:
    from pypdf import PdfReader

    r = http.get(url)
    _check(r, url)
    rd = PdfReader(io.BytesIO(r.content))
    return clean_ws("\n".join((p.extract_text() or "") for p in rd.pages[:6]))


def page_sections(http: Http, src: dict) -> list[dict]:
    """Page unique listant plusieurs projets (ex. postes ouverts des écoles doctorales EPFL).
    Le texte est découpé en sections ; chaque section évoquant un doctorat devient un item (lien vers la page + ancre)."""
    from .classify import immuno_relevance

    r = http.get(src["url"])
    _check(r, src["url"])
    text = html_to_text(r.text)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    starts = []
    for i, l in enumerate(lines):
        short = len(l) <= 140 and not l.endswith(".")
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        titled = short and len(l) <= 120 and l[:1].isupper() and len(nxt) > 200 and not l.endswith(":") and not l.startswith("•")
        if short and (re.search(r"(ph\.?\s?d|doctoral|position|project\s*:|graduate student)", l, re.I) or re.fullmatch(r"[A-Z][A-Za-z0-9]{1,7}", l)) or titled:
            starts.append(i)
        elif len(l) > 200 and re.match(r"(The|Our|We are looking|At the|In the) ", l) and i and len(lines[i - 1]) > 200:
            starts.append(i)  # nouveau paragraphe de présentation d'un autre laboratoire
    out = []
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        title = lines[i]
        lab = None
        if re.fullmatch(r"[A-Z][A-Za-z0-9]{1,7}", title):
            if end - i < 2:
                continue
            lab = title
            title = lines[i + 1] if len(lines[i + 1]) <= 140 else f"Projet(s) de doctorat – laboratoire {lab}"
        if k > 0 and re.fullmatch(r"[A-Z][A-Za-z0-9]{1,7}", lines[i - 1] if i else ""):
            lab = lines[i - 1]
        body = "\n".join(lines[i: end])
        if len(body) < 250:
            continue
        rel = immuno_relevance(title, body)
        if not rel["relevant"]:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", strip_accents(title).lower()).strip("-")[:60]
        out.append({"title": title, "url": f"{src['url']}#{slug}",
                    "text": body + "\n\n" + src.get("context", ""), "html": None, "lab": (f"{lab} ({src.get('lab_suffix', '')})".replace(" ()", "") if lab else None),
                    "detail_fetched": True, "page_url": src["url"]})
    return out


ADAPTERS = {"page_sections": page_sections, "html_list": html_list, "prospective": prospective, "workday": workday,
            "pdf_links": pdf_links, "phenom": phenom}

# ---------------------------------------------------------------- registre

# jobs.ch / jobup.ch : la recherche à plusieurs mots renvoie souvent 0 résultat -> termes simples, l'immunologie
# est ensuite vérifiée sur la page de l'annonce (score de pertinence)
JOBS_CH_TERMS = ["postdoc", "postdoctoral", "post-doc", "postdoktorand", "immunology", "immunologie",
                 "immunologe", "research scientist", "scientist immunology", "wissenschaftler immunologie"]
MYSCIENCE_TERMS = ["postdoc immunology", "postdoctoral immunology", "postdoc immune", "postdoc T cell",
                   "postdoc cancer immunology", "postdoc infection", "postdoc inflammation", "postdoc vaccine",
                   "postdoc antibody", "postdoc autoimmune", "Postdoktorand Immunologie", "Postdoc Immunologie",
                   "research scientist immunology", "scientist immunology", "research fellow immunology",
                   "junior scientist immunology", "Wissenschaftler Immunologie", "chercheur immunologie",
                   "scientist immuno-oncology", "scientist vaccine"]
JOBSACUK_TERMS = ["postdoctoral immunology", "postdoc immunology", "immunology", "immunotherapy", "inflammation",
                  "research scientist immunology", "research fellow immunology"]

SOURCES: list[dict] = [
    # ---- Universités / hôpitaux (ATS prospective.ch, API JSON publique)
    {"id": "uzh", "name": "Université de Zurich – portail emplois", "type": "prospective", "medium": "1002007",
     "home": "https://www.uzh.ch/en/explore/work/jobs.html", "institution": "Université de Zurich (UZH)"},
    {"id": "unibe", "name": "Université de Berne – postes vacants", "type": "prospective", "medium": "1001892",
     "home": "https://karriere.unibe.ch/offene_stellen/index_ger.html", "institution": "Université de Berne"},
    {"id": "insel", "name": "Insel Gruppe (Inselspital Berne) – emplois", "type": "prospective", "medium": "1000666",
     "home": "https://jobs.inselgruppe.ch/", "institution": "Inselspital – Hôpital universitaire de Berne"},
    # ---- Pages de liste HTML
    {"id": "ethz", "name": "ETH Zurich – Jobs", "type": "html_list", "url": "https://jobs.ethz.ch/",
     "link": r"/job/view/", "home": "https://jobs.ethz.ch/", "institution": "ETH Zurich"},
    {"id": "epfl", "name": "EPFL – Careers (recherche « postdoc »)", "type": "html_list",
     "url": "https://careers.epfl.ch/search/?q=postdoc&locale=en_US", "link": r"^/job/", "pages": 6,
     "page_fmt": "{url}&startrow={row}", "page_size": 25, "home": "https://careers.epfl.ch/", "institution": "EPFL"},
    {"id": "epfl_sci", "name": "EPFL – Careers (recherche « scientist »)", "type": "html_list",
     "url": "https://careers.epfl.ch/search/?q=scientist&locale=en_US", "link": r"^/job/", "pages": 2,
     "page_fmt": "{url}&startrow={row}", "page_size": 25, "home": "https://careers.epfl.ch/", "institution": "EPFL"},
    {"id": "epfl_imm", "name": "EPFL – Careers (recherche « immunology »)", "type": "html_list",
     "url": "https://careers.epfl.ch/search/?q=immunology&locale=en_US", "link": r"^/job/", "pages": 2,
     "page_fmt": "{url}&startrow={row}", "page_size": 25, "home": "https://careers.epfl.ch/", "institution": "EPFL"},
    {"id": "unibas", "name": "Université de Bâle – Stellenmarkt (inclut Swiss TPH, DBM, Biozentrum)", "type": "html_list",
     "url": "https://jobs.unibas.ch/?lang=en", "link": r"/offene-stellen/", "post": {"offset": "0", "limit": "300", "lang": "en"}, "home": "https://jobs.unibas.ch/",
     "institution": "Université de Bâle"},
    {"id": "unige", "name": "Université de Genève – postes académiques", "type": "html_list",
     "url": "https://jobs.unige.ch/www/wd_portal.search_results?p_web_site_id=1&p_category_id=1&p_suppress_params_on_error=N&p_show_results=Y&p_form_type=CHECKBOX&p1=51&p1_val=Any&p2=46&p2_val=50&p_text=&p_save_search=N",
     "link": r"wd_portal\.show_job", "home": "https://jobs.unige.ch/", "institution": "Université de Genève (UNIGE)",
     "prefilter": False},
    {"id": "irb", "name": "IRB Bellinzona – Join the team", "type": "pdf_links", "url": "https://irb.usi.ch/join-the-team/",
     "pdf_filter": r"post[-_ ]?doc|scientist", "home": "https://irb.usi.ch/join-the-team/",
     "institution": "Institute for Research in Biomedicine (IRB), Bellinzona"},
    # ---- Agrégateurs
    {"id": "myscience", "name": "myScience.ch – emplois académiques", "type": "html_list",
     "urls": [f"https://www.myscience.ch/en/jobs?ctrl=1&r=all+regions&d=all+fields&q={quote_plus(t)}" for t in MYSCIENCE_TERMS],
     "link": r"/jobs/id\d+", "home": "https://www.myscience.ch/en/jobs",
     # depuis GitHub, myScience redirige vers une vérification anti-robot (/verify) : collecte par l'ordinateur
     "pc_only": True, "pc_reason": "Redirige les serveurs GitHub vers une vérification anti-robot (non contournée) : collectée par la tâche horaire de l'ordinateur"},
    {"id": "jobsch", "name": "jobs.ch", "type": "html_list",
     "urls": [f"https://www.jobs.ch/en/vacancies/?term={quote_plus(t)}" for t in JOBS_CH_TERMS],
     "link": r"/vacancies/detail/", "title_sel": None, "home": "https://www.jobs.ch/"},
    {"id": "jobup", "name": "jobup.ch (Suisse romande)", "type": "html_list",
     "urls": [f"https://www.jobup.ch/fr/emplois/?term={quote_plus(t)}" for t in ["postdoc", "postdoctoral", "post-doctorant", "immunologie",
                                                                                     "immunology", "chercheur", "scientist"]],
     "link": r"/emplois/detail/", "home": "https://www.jobup.ch/"},
    {"id": "nature", "name": "Nature Careers – Suisse", "type": "html_list",
     "urls": ["https://www.nature.com/naturecareers/jobs/switzerland/immunology",
              "https://www.nature.com/naturecareers/jobs/switzerland/postdoc",
              "https://www.nature.com/naturecareers/jobs/switzerland/scientist"],
     "link": r"/naturecareers/job/\d+", "prefilter": False, "home": "https://www.nature.com/naturecareers/jobs/switzerland/"},
    {"id": "jobsacuk", "name": "jobs.ac.uk – Suisse", "type": "html_list",
     "urls": [f"https://www.jobs.ac.uk/search/?keywords={quote_plus(t)}&location=Switzerland" for t in JOBSACUK_TERMS],
     "link": r"^/job/[A-Z]{3}\d+", "home": "https://www.jobs.ac.uk/search/?keywords=postdoctoral+immunology&location=Switzerland",
     "country_check": "Switzerland"},
    # ---- Industrie (API Workday publique)
    # Roche et Novartis : sites carrière officiels (pages publiques autorisées), accessibles depuis GitHub Actions,
    # contrairement à l'API Workday (HTTP 429 depuis les serveurs GitHub) -> collecte sans dépendre de l'ordinateur
    {"id": "roche", "name": "Roche – careers.roche.com", "type": "phenom", "base": "https://careers.roche.com/global/en",
     "queries": ["postdoctoral", "postdoc", "post doctorate", "scientist immunology", "research scientist", "scientist"],
     "max": 60, "home": "https://careers.roche.com/", "institution": "Roche", "country_filter": "Switzerland"},
    {"id": "novartis", "name": "Novartis – novartis.com/careers", "type": "html_list",
     "urls": [f"https://www.novartis.com/careers/career-search?search_api_fulltext={quote_plus(t)}&country%5B0%5D=LOC_CH"
              for t in ["postdoc", "postdoctoral", "scientist immunology", "research scientist", "immunology", "scientist"]],
     "link": r"/careers/career-search/job/details/req-", "home": "https://www.novartis.com/careers/career-search",
     "institution": "Novartis"},
    {"id": "csl", "name": "CSL Behring – Careers (Workday ; collecte depuis l'ordinateur)", "type": "workday", "tenant": "csl",
     "wd": "wd1", "site": "CSL_External", "queries": ["Postdoctoral", "Postdoc", "Scientist"], "home": "https://www.cslbehring.com/careers",
     "institution": "CSL Behring", "country_filter": "Switzerland", "pc_only": True},
]

# Sources consultées mais non collectables automatiquement (documentées dans le rapport et l'interface)
SOURCES_NOT_COLLECTED: list[dict] = [
    {"id": "euraxess", "name": "EURAXESS (Suisse)", "home": "https://euraxess.ec.europa.eu/jobs/search?keywords=postdoc%20immunology&f%5B0%5D=job_country%3A790",
     "reason": "HTTP 403 pour les clients automatisés ; non contourné. Exploitée par recherche web ciblée : chaque offre retenue est re-vérifiée sur la page officielle de l'employeur.",
     "advice": "Consulter manuellement (mots-clés « postdoc immunology », pays Suisse) ; alerte e-mail disponible."},
    {"id": "academicpositions", "name": "Academic Positions", "home": "https://academicpositions.com/find-jobs/immunology/switzerland/postdoc",
     "reason": "Protection anti-bot Cloudflare : accès automatisé refusé ; non contourné. Exploitée par recherche web ciblée.",
     "advice": "Consulter manuellement ; créer une alerte e-mail « Postdoc – Immunology – Switzerland »."},
    {"id": "linkedin", "name": "LinkedIn Jobs", "home": "https://www.linkedin.com/jobs/search/?keywords=postdoctoral%20immunology&location=Switzerland",
     "reason": "Conditions d'utilisation interdisant la collecte automatisée ; contenu derrière connexion.",
     "advice": "Créer une alerte d'emploi LinkedIn « Postdoctoral immunology – Switzerland »."},
    {"id": "indeed", "name": "Indeed Suisse", "home": "https://ch.indeed.com/q-postdoc-immunology-jobs.html",
     "reason": "HTTP 403 pour les clients automatisés ; conditions d'utilisation interdisant le scraping.",
     "advice": "Consulter manuellement."},
    {"id": "nature_rss", "name": "Nature Careers – flux RSS", "home": "https://www.nature.com/naturecareers/jobsrss/",
     "reason": "Flux RSS interdit aux robots par robots.txt ; seules les pages HTML autorisées sont consultées.",
     "advice": "—"},
    {"id": "unil", "name": "Université de Lausanne (SuccessFactors)", "home": "https://career5.successfactors.eu/career?company=universitdP",
     "reason": "robots.txt interdit l'accès automatisé ; postes UNIL/CHUV souvent relayés par jobs.ch, jobup.ch et myScience (surveillés).",
     "advice": "Consulter manuellement (Faculté de biologie et de médecine, département d'oncologie / immunobiologie)."},
    {"id": "chuv", "name": "CHUV – recrutement", "home": "https://recrutement.chuv.ch/home.html",
     "reason": "Liste des offres chargée dynamiquement (JavaScript) ; offres relayées par jobs.ch / jobup.ch (surveillés).",
     "advice": "Consulter manuellement."},
    {"id": "hug", "name": "HUG – emplois", "home": "https://www.hug.ch/",
     "reason": "Portail emploi dynamique ; offres relayées par jobs.ch / jobup.ch (surveillés).", "advice": "Consulter manuellement."},
    {"id": "usz", "name": "Hôpital universitaire de Zurich (SuccessFactors)", "home": "https://www.usz.ch/jobs/",
     "reason": "Portail SuccessFactors dynamique ; postes de recherche UZH/USZ généralement publiés via le portail UZH (surveillé).",
     "advice": "Consulter manuellement."},
    {"id": "usb", "name": "Hôpital universitaire de Bâle (SuccessFactors)", "home": "https://jobs.unispital-basel.ch/",
     "reason": "Portail SuccessFactors dynamique ; postes de recherche DBM publiés sur jobs.unibas.ch (surveillé).",
     "advice": "Consulter manuellement."},
    {"id": "ludwig", "name": "Ludwig Institute for Cancer Research Lausanne", "home": "https://www.ludwigcancerresearch.org/about-ludwig/careers/",
     "reason": "Portail carrière dynamique sans API publique.", "advice": "Consulter manuellement (immunologie tumorale)."},
    {"id": "swisstph", "name": "Swiss TPH – jobs (Umantis)", "home": "https://jobs.swisstph.ch/",
     "reason": "Portail Umantis dynamique ; les postes Swiss TPH sont aussi publiés sur jobs.unibas.ch (surveillé).",
     "advice": "—"},
    {"id": "fmi", "name": "Friedrich Miescher Institute (FMI), Bâle", "home": "https://www.fmi.ch/education-careers/positions/",
     "reason": "Postes chargés dynamiquement (JavaScript), absents du HTML ; aucune API publique.",
     "advice": "Consulter manuellement ; les postes FMI sont aussi relayés par myScience et Nature Careers (surveillés)."},
    {"id": "merck", "name": "Merck – carrières", "home": "https://careers.merckgroup.com/",
     "reason": "Plateforme Phenom dynamique sans API publique.", "advice": "Consulter manuellement (postdocs industriels rares en Suisse)."},
    {"id": "lonza", "name": "Lonza – carrières", "home": "https://www.lonza.com/careers",
     "reason": "Portail dynamique sans API publique identifiée.", "advice": "Consulter manuellement."},
]
