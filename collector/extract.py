"""Extraction d'informations à partir des pages d'annonces.

Principe : on n'extrait QUE ce qui figure dans le texte source. Rien n'est deviné ; un champ non trouvé reste None
et s'affiche « Non disponible » dans l'interface."""
from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata

from bs4 import BeautifulSoup

from .common import clean_ws

# ---------------------------------------------------------------- texte

def soup_of(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def html_to_text(html: str, prefer_main: bool = True) -> str:
    s = soup_of(html)
    for tag in s(["script", "style", "noscript", "svg", "iframe", "form", "button"]):
        tag.decompose()
    root = None
    if prefer_main:
        for sel in ["main", "article", "[role=main]", "#content", ".content", "#main"]:
            root = s.select_one(sel)
            if root and len(root.get_text(strip=True)) > 300:
                break
            root = None
    root = root or s.body or s
    for tag in root.select("nav, header, footer, .cookie, #cookie, .breadcrumb"):
        tag.decompose()
    for br in root.find_all("br"):
        br.replace_with("\n")
    for blk in root.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr", "section", "dt", "dd"]):
        blk.insert_before("\n")
        blk.insert_after("\n")
    for li in root.find_all("li"):
        li.insert(0, "• ")
    for inl in root.find_all(["span", "strong", "b", "label", "dt", "td", "th"]):
        inl.insert_after(" ")
    return clean_ws(root.get_text(""))


def jsonld_jobposting(html: str) -> dict | None:
    s = soup_of(html)
    for sc in s.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(sc.string or sc.get_text() or "{}")
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items:
            if isinstance(it, dict) and str(it.get("@type", "")).lower() == "jobposting":
                return it
    return None


def strip_keep_len(s: str) -> str:
    """Comme strip_accents mais conserve la longueur (positions alignées sur le texte d'origine)."""
    return "".join((unicodedata.normalize("NFKD", c)[:1] or c) for c in s)


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


# ---------------------------------------------------------------- langue

_STOP = {
    "en": " the and of to in for with you we our is are will be ",
    "fr": " le la les et des du une pour avec vous nous est sont dans au ",
    "de": " der die das und mit für sie wir ist sind ein eine im zu auf ",
    "it": " il lo la gli e di per con sono una nel della che ",
}


def detect_lang(text: str) -> str:
    words = re.findall(r"[a-zäöüàâçéèêëîïôûù]+", text.lower()[:6000])
    if not words:
        return "en"
    scores = {}
    for lang, sw in _STOP.items():
        st = set(sw.split())
        scores[lang] = sum(1 for w in words if w in st)
    return max(scores, key=scores.get)


# ---------------------------------------------------------------- dates

MONTHS = {
    # en
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10,
    "nov": 11, "dec": 12,
    # fr
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "aout": 8,
    "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
    # de
    "januar": 1, "februar": 2, "marz": 3, "maerz": 3, "juni": 6, "juli": 7, "oktober": 10, "dezember": 12,
    # it
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6, "luglio": 7, "agosto": 8,
    "settembre": 9, "ottobre": 10, "dicembre": 12,
}
_MON_RE = "|".join(sorted(MONTHS, key=len, reverse=True))

DATE_PATTERNS = [
    (re.compile(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)"), "ymd"),
    (re.compile(r"(?<![\d.])(\d{1,2})[./](\d{1,2})[./](\d{4})(?!\d)"), "dmy"),
    (re.compile(r"(?<![\d.])(\d{1,2})[./](\d{1,2})[./](\d{2})(?![\d.])"), "dmy2"),
    (re.compile(rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th|er|\.)?\s+(?:of\s+)?({_MON_RE})\.?,?\s+(\d{{4}})\b", re.I), "dMy"),
    (re.compile(rf"\b({_MON_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I), "Mdy"),
    (re.compile(rf"\b({_MON_RE})\s+(\d{{4}})\b", re.I), "My"),
]


def _mk(y, m, d) -> dt.date | None:
    try:
        y = int(y)
        if y < 100:
            y += 2000
        return dt.date(y, int(m), int(d))
    except Exception:
        return None


def find_dates(text: str) -> list[tuple[int, dt.date, bool]]:
    """Renvoie [(position, date, jour_précis)]."""
    out = []
    low = strip_accents(text)
    for rx, kind in DATE_PATTERNS:
        for m in rx.finditer(low):
            g = m.groups()
            d = None
            precise = True
            if kind == "ymd":
                d = _mk(g[0], g[1], g[2])
            elif kind in ("dmy", "dmy2"):
                d = _mk(g[2], g[1], g[0])
            elif kind == "dMy":
                d = _mk(g[2], MONTHS.get(g[1].lower()), g[0])
            elif kind == "Mdy":
                d = _mk(g[2], MONTHS.get(g[0].lower()), g[1])
            elif kind == "My":
                d = _mk(g[1], MONTHS.get(g[0].lower()), 1)
                precise = False
            if d and 2015 <= d.year <= 2035:
                out.append((m.start(), d, precise))
    out.sort(key=lambda x: x[0])
    return out


DEADLINE_KW = re.compile(
    r"(application deadline|deadline|closing date|apply (?:by|before|until)|applications? (?:should|must) be (?:submitted|received|sent) (?:by|before|until)|"
    r"review of applications|bewerbungsfrist|bewerbungsschluss|eingabefrist|bewerbungen bis|bis zum|"
    r"delai de (?:postulation|candidature)|date limite|delai|postuler (?:jusqu'au|avant)|candidatures? (?:jusqu'au|avant)|"
    r"scadenza|termine (?:per|di) (?:la )?candidatur|entro il)",
    re.I,
)
START_KW = re.compile(
    r"(starting date|start date|job start|start(?:s|ing)? (?:on|in|from)|expected start|to start|commencement|"
    r"stellenantritt|eintrittsdatum|eintritt|arbeitsbeginn|beginn|antritt|"
    r"entree en fonction|date d'entree|debut du contrat|date de debut|prise de (?:poste|fonction)|"
    r"inizio|data di inizio|entrata in servizio)",
    re.I,
)
ROLLING = re.compile(
    r"(until (?:the position is )?filled|open until filled|rolling basis|bis die stelle besetzt|jusqu'a ce que le poste soit pourvu|"
    r"no official deadline|fino ad assegnazione)",
    re.I,
)
ASAP = re.compile(r"(as soon as possible|asap|nach vereinbarung|by agreement|by arrangement|upon agreement|a convenir|de suite|sofort|des que possible|nach absprache)", re.I)


def date_near(text: str, kw: re.Pattern, window: int = 160, prefer_future: bool = False) -> tuple[dt.date | None, str | None]:
    low = strip_accents(text)
    dates = find_dates(text)
    best = None
    for m in kw.finditer(low):
        for pos, d, precise in dates:
            if m.start() - 10 <= pos <= m.end() + window:
                snippet = clean_ws(text[max(0, m.start() - 20): min(len(text), pos + 25)])
                best = best or (d, snippet)
                if prefer_future and d >= dt.date.today():
                    return d, snippet
                break
        if best and not prefer_future:
            return best
    return best if best else (None, None)


def extract_deadline(text: str) -> tuple[str | None, str | None]:
    d, snip = date_near(text, DEADLINE_KW)
    if d:
        return d.isoformat(), snip
    m = ROLLING.search(strip_accents(text))
    if m:
        return None, "Candidatures examinées jusqu'à ce que le poste soit pourvu (pas de date limite fixe)"
    return None, None


def extract_start(text: str) -> str | None:
    d, snip = date_near(text, START_KW, window=120)
    if d:
        return d.isoformat()
    low = strip_accents(text)
    m = START_KW.search(low)
    if m:
        seg = low[m.end(): m.end() + 80]
        a = ASAP.search(seg)
        if a:
            return "Dès que possible / à convenir"
    return None


# ---------------------------------------------------------------- salaire / durée / contrat

SAL_RE = re.compile(
    r"(?:CHF|Fr\.|SFr\.?)\s*([0-9][0-9'’ ,.]{3,9})(?:\s*(?:-|–|to|bis|à|a)\s*(?:CHF\s*)?([0-9][0-9'’ ,.]{3,9}))?"
    r"|([0-9][0-9'’ ,.]{3,9})\s*(?:CHF|Fr\.)",
    re.I,
)


def _num(s: str | None) -> float | None:
    if not s:
        return None
    s = s.strip().rstrip(".-, ")
    s = re.sub(r"[,.]-+$", "", s)  # « 2 300.- »
    # décimales (« 2 300,00 » ou « 2,300.50 ») : on ignore la partie après le séparateur décimal
    m = re.match(r"^(.*\d)[,.](\d{1,2})$", s)
    if m:
        s = m.group(1)
    s = re.sub(r"[’' ,  ]", "", s)
    s = re.sub(r"\.(\d{3})", r"\1", s)
    s = s.rstrip(".-")
    try:
        return float(s)
    except ValueError:
        return None


SAL_RE_EUR = re.compile(
    r"(?:€|EUR|euros?)\s*([0-9][0-9'’ ,.]{2,9})(?:\s*(?:-|–|to|à|a)\s*(?:€\s*)?([0-9][0-9'’ ,.]{2,9}))?"
    r"|([0-9][0-9'’  ,.]{2,9})\s*(?:€|EUR\b|euros?\b)",
    re.I,
)


def extract_salary(text: str, currency: str = "CHF") -> dict | None:
    rx = SAL_RE_EUR if currency == "EUR" else SAL_RE
    for m in rx.finditer(text):
        a = _num((m.group(1) or m.group(3) or "").replace(" ", ""))
        b = _num((m.group(2) or "").replace(" ", "")) if m.group(2) else None
        if not a:
            continue
        if currency == "EUR" and a < 1000:
            continue
        ctx = strip_accents(text[max(0, m.start() - 120): m.end() + 80]).lower()
        if not re.search(r"salar|lohn|gehalt|remuner|traitement|stipend|stipendio|paid|vergut|income|per (year|annum|month)|brutto|gross|brut", ctx):
            continue
        lo, hi = a, b or a
        period = None
        if re.search(r"per month|monthly|par mois|mensuel|pro monat|monatlich|al mese|/month", ctx):
            period = "mois"
        elif re.search(r"per year|per annum|annual|par an|annuel|pro jahr|jahrlich|all'anno|/year|p\.a\.", ctx):
            period = "an"
        elif 20000 <= lo <= 150000:
            period = "an"
        elif 1500 <= lo <= 12000:
            period = "mois"
        if not period:
            continue
        snippet = clean_ws(text[max(0, m.start() - 60): m.end() + 40])
        if period == "an":
            return {"annual_min": lo, "annual_max": hi, "monthly_min": round(lo / 12), "monthly_max": round(hi / 12),
                    "monthly_computed": True, "text": snippet, "currency": currency}
        return {"monthly_min": lo, "monthly_max": hi, "annual_min": lo * 12, "annual_max": hi * 12,
                "annual_computed": True, "text": snippet, "currency": currency}
    return None


# ---------------------------------------------------------------- champs propres aux thèses françaises

_NAME = r"((?:Pr\.?|Prof\.?|Professeur[e]?|Dr\.?|Docteur|M\.|Mme)?\s*[A-ZÉÈÀ][\w\-’']+(?:\s+[A-ZÉÈÀ][\w\-’']+){1,2})"


def extract_fr_fields(text: str) -> dict:
    """Champs spécifiques aux offres françaises, uniquement s'ils figurent dans le texte."""
    low = strip_keep_len(text)  # positions alignées sur le texte d'origine
    out: dict = {}
    m = re.search(r"(?:ecole doctorale|doctoral school|\bED\b)\s*(?:n[°o]\s*)?:?\s*(\d{2,3})\b(?:\s*[-–:]?\s*([A-Z][\w\- ]{2,60}))?", low, re.I)
    if m:
        out["doctoral_school"] = clean_ws(text[m.start(): m.end()])[:120]
    m = re.search(r"\b(UMR[ -]?S?|UMR-S|UPR|UAR|ERL|U|INSERM U)\s?-?(\d{3,4})\b", text)
    if m:
        out["unit_code"] = clean_ws(m.group(0))
    # mots-clés insensibles à la casse, mais le nom doit commencer par des majuscules (pas de faux positifs)
    m = re.search(r"(?i:(?:directeur|directrice|direction)\s+de\s+these)\s*(?:\(\w+\))?\s*:?\s*" + _NAME, low)
    if m:
        out["thesis_director"] = clean_ws(text[m.start(1): m.end(1)])
    m = re.search(r"(?i:co-?directeur|co-?directrice|co-?direction|co-?encadr\w*)\s*(?i:de\s+these)?\s*:?\s*" + _NAME, low)
    if m:
        out["thesis_codirector"] = clean_ws(text[m.start(1): m.end(1)])
    types = []
    for lab, pat in [("Contrat doctoral public", r"contrat doctoral|doctoral contract|cdd doctorant"),
                     ("Thèse CIFRE", r"\bcifre\b"), ("Financement ANR", r"\banr\b|agence nationale de la recherche"),
                     ("Financement européen", r"\berc\b|horizon europe|marie (sk|curie)|msca|european research council|union europeenne|eu-funded"),
                     ("Financement industriel", r"financement industriel|industrial (funding|partner)|cifre|entreprise partenaire"),
                     ("Fondation / association", r"fondation pour la recherche medicale|\bfrm\b|ligue contre le cancer|arc foundation|fondation arc|anrs")]:
        if re.search(pat, low, re.I) and lab not in types:
            types.append(lab)
    out["funding_types"] = types
    if re.search(r"(financement a obtenir|sous reserve (de|d'obtention du) financement|concours de l'ecole doctorale|candidature au concours|funding (is )?not (yet )?(secured|guaranteed)|subject to funding)", low, re.I):
        out["funding_status"] = "à obtenir"
    elif types or re.search(r"(finance|funded|financement (assure|acquis|obtenu))", low, re.I):
        out["funding_status"] = "financé"
    else:
        out["funding_status"] = "non précisé"
    m = re.search(r"(?:documents?|pieces?|dossier)\s+(?:a fournir|requis|de candidature|demandes?|necessaires)\s*:?(.{20,400})", low, re.I | re.S)
    if m:
        out["documents"] = clean_ws(text[m.start(1): m.start(1) + 400]).split("\n\n")[0][:400]
    m = re.search(r"(?:conditions d'admission|profil (recherche|du candidat)|candidate profile|admission requirements)\s*:?(.{20,400})", low, re.I | re.S)
    if m:
        out["admission"] = clean_ws(text[m.start(2) if m.lastindex and m.lastindex >= 2 else m.start(1): m.end()])[:400]
    return out


NUMWORD = {"two": 2, "three": 3, "four": 4, "five": 5, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5,
           "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "fuenf": 5, "tre": 3, "quattro": 4, "due": 2}


def extract_duration(text: str) -> str | None:
    low = strip_accents(text).lower()
    m = re.search(r"(?<![\d.,])(\d(?:[.,]5)?|two|three|four|five|deux|trois|quatre|cinq|zwei|drei|vier|funf|tre|quattro)[\s-]*(?:\(\d\)\s*)?(?:-|\s)?(years?|year-|ans?|annees|jahre?n?|jahres|anni)\b", low)
    if m:
        n = m.group(1)
        n = NUMWORD.get(n, n)
        try:
            v = float(str(n).replace(",", "."))
        except ValueError:
            return None
        if 2 <= v <= 6:
            return f"{str(v).rstrip('0').rstrip('.')} ans"
    m = re.search(r"\b(\d{2})\s*(months|mois|monate|mesi)\b", low)
    if m and 24 <= int(m.group(1)) <= 60:
        return f"{m.group(1)} mois"
    return None


def extract_contract(text: str) -> str | None:
    low = strip_accents(text).lower()
    parts = []
    if re.search(r"fixed[- ]term|temporary|befristet|zeitlich begrenzt|duree determinee|\bcdd\b|tempo determinato|temporaire", low):
        parts.append("CDD (durée déterminée)")
    elif re.search(r"permanent|unbefristet|duree indeterminee|\bcdi\b", low):
        parts.append("CDI")
    m = re.search(r"\b(\d{2,3})\s?(?:-|–)?\s?(\d{2,3})?\s?%", text)
    if m and 20 <= int(m.group(1)) <= 100:
        parts.append(f"taux {m.group(1)}{'–' + m.group(2) if m.group(2) else ''} %")
    if re.search(r"industrial phd|industrie", low):
        parts.append("doctorat industriel")
    return ", ".join(parts) or None


FUNDING_RE = re.compile(
    r"(fully[- ]funded|funded by|funding (?:is|has been) (?:secured|provided|available)|financ[ée]+ par|finanziert|"
    r"snsf|snf|\bfns\b|swiss national science foundation|fonds national suisse|schweizerischer nationalfonds|"
    r"erc grant|european research council|horizon europe|marie sk[lł]odowska|msca|innosuisse|"
    r"salary (?:is|will be) (?:according|based)|according to (?:the )?(?:snsf|snf|eth|epfl|university) (?:guidelines|regulations|scale|rates)|"
    r"lohn nach|gemass den richtlinien|selon (?:le|les) bareme|competitive salary)",
    re.I,
)


def extract_funding(text: str) -> tuple[bool | None, str | None]:
    low = strip_accents(text)
    hits = []
    for m in FUNDING_RE.finditer(low):
        hits.append(clean_ws(text[max(0, m.start() - 50): m.end() + 70]))
        if len(hits) >= 2:
            break
    if hits:
        return True, " … ".join(hits)
    if re.search(r"(no paid positions|not funded|unfunded|self[- ]funded|own funding|sans financement|no salary)", low, re.I):
        return False, "Annonce indiquant l'absence de financement / financement personnel requis"
    return None, None


LANG_PAT = {
    "Anglais": r"english|anglais|englisch|inglese",
    "Français": r"french|francais|franzosisch|franzoesisch|francese",
    "Allemand": r"german|allemand|deutsch|tedesco",
    "Italien": r"italian|italien|italienisch|italiano",
}


def extract_languages(text: str) -> list[str]:
    low = strip_accents(text).lower()
    out = []
    for name, pat in LANG_PAT.items():
        for m in re.finditer(pat, low):
            ctx = low[max(0, m.start() - 90): m.end() + 90]
            if re.search(r"(fluen|proficien|skills|knowledge|command|speak|written|spoken|language|kenntnis|sprach|maitrise|langue|courant|parl|lingua|conoscenza|excellent|good|very good|working)", ctx):
                out.append(name)
                break
    return out


EXP_RE = re.compile(
    r"([^.\n]{0,140}(?:experience (?:in|with)|hands-on|prior experience|previous experience|erfahrung (?:in|mit)|experience en|experience dans|esperienza)[^.\n]{0,160})",
    re.I,
)


def extract_experience(text: str) -> tuple[str | None, str]:
    """Renvoie (extrait, niveau). niveau ∈ {débutant (Master), expérience souhaitée, expérience exigée, non précisé}."""
    low = strip_accents(text)
    m = EXP_RE.search(low)
    snippet = clean_ws(text[m.start(): m.end()]) if m else None
    level = "non précisé"
    if snippet:
        s = snippet.lower()
        if re.search(r"(required|must|essential|zwingend|erforderlich|exige|indispensable|necessaria)", s):
            level = "expérience exigée"
        else:
            level = "expérience souhaitée"
    elif re.search(r"(master'?s? degree|msc|master|diplome de master|masterabschluss|laurea magistrale)", low, re.I):
        level = "débutant (Master)"
    return snippet, level


DEGREE_RE = re.compile(
    r"([^.\n]{0,80}(?:master'?s?|msc|m\.sc|md\b|medical degree|diploma|degree in|diplome|masterabschluss|studium|laurea)[^.\n]{0,160})",
    re.I,
)


def extract_degree(text: str) -> str | None:
    m = DEGREE_RE.search(text)
    return clean_ws(m.group(1)) if m else None


# ---------------------------------------------------------------- sections

HEADINGS = {
    "missions": r"(your tasks|tasks|responsibilities|your responsibilities|your role|what you will do|the project|project description|research project|job description|your mission|missions?|activites|vos taches|taches|description du poste|ihre aufgaben|aufgaben|projekt|ihr aufgabengebiet|compiti|mansioni|descrizione)",
    "requirements": r"(your profile|profile|requirements|qualifications|we are looking for|we expect|what you bring|the ideal candidate|candidate profile|ihr profil|anforderungen|was sie mitbringen|profil|profil recherche|votre profil|competences|exigences|requisiti|profilo)",
    "offer": r"(we offer|what we offer|our offer|wir bieten|unser angebot|nous offrons|nous vous offrons|offriamo)",
    "application": r"(how to apply|application|applications|bewerbung|ihre bewerbung|postuler|candidature|dossier de candidature|candidatura|contact)",
}


def split_sections(text: str) -> dict[str, str]:
    lines = [l.strip() for l in text.split("\n")]
    cur = "intro"
    out: dict[str, list[str]] = {"intro": []}
    for l in lines:
        if not l:
            continue
        key = None
        bare = strip_accents(l.strip("•:-– ").lower())
        if len(bare) <= 45:
            for k, pat in HEADINGS.items():
                if re.fullmatch(pat + r"\s*:?", bare):
                    key = k
                    break
        if key:
            cur = key
            out.setdefault(cur, [])
            continue
        out.setdefault(cur, []).append(l)
    return {k: "\n".join(v).strip() for k, v in out.items() if v}


# ---------------------------------------------------------------- contacts

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+41|0041|\b0)\s?\(?0?\)?\s?\d{2}\s?\d{3}\s?\d{2}\s?\d{2}\b")
GENERIC_LOCAL = re.compile(r"^(info|jobs?|hr|rh|recruit\w*|career\w*|personal\w*|bewerbung\w*|admin\w*|secretar\w*|office|contact|phd|doctora\w*|graduate\w*|recrutement|emploi\w*|candidature\w*|noreply|no-reply|webmaster|datenschutz|privacy|dpo|media|press)$", re.I)
BAD_EMAIL = re.compile(r"(\.png|\.jpg|\.gif|\.svg|example\.|sentry|wixpress|@2x|domain\.com|email\.com)$", re.I)
TITLE_NAME = re.compile(r"((?:Prof\.?|Professor|Professeure?|Dr\.?|PD Dr\.?|Prof\. Dr\.?|Mr\.?|Ms\.?|Mme|M\.|Frau|Herr)\s+(?:[A-ZÄÖÜÉÈ][\w\-’'.]+\s?){1,4})")


def _deobfuscate(text: str) -> str:
    t = re.sub(r"\s*[\[\(]\s*(?:at|arobase|ät)\s*[\]\)]\s*", "@", text, flags=re.I)
    t = re.sub(r"\s*[\[\(]\s*(?:dot|point|punkt)\s*[\]\)]\s*", ".", t, flags=re.I)
    return t


def name_for_email(email: str, text: str) -> str | None:
    local = email.split("@")[0].lower()
    parts = [p for p in re.split(r"[._\-]", local) if len(p) >= 2 and not p.isdigit()]
    plain = strip_keep_len(text)
    if len(parts) >= 2:
        # cherche la séquence « Prénom Nom » (ou « Nom Prénom ») dans le texte, insensible à la casse/accents
        for a, b in ((parts[0], parts[-1]), (parts[-1], parts[0])):
            m = re.search(rf"\b({a}[\w\-]*)\s+((?:[A-Z]\.\s*)?(?:[\w\-]+\s+)?{b}[\w\-]*)\b", plain, re.I)
            if m and m.group(1)[0].isupper():
                start, end = m.span()
                return clean_ws(text[start:end])
    # sinon : titre + nom dans les 160 caractères qui précèdent l'adresse
    i = text.find(email)
    if i > 0:
        ctx = text[max(0, i - 160): i]
        ms = list(TITLE_NAME.finditer(ctx))
        if ms:
            n = ms[-1].group(1).strip(" ,(")
            last = strip_accents(n.split()[-1]).lower()
            if parts and (last.startswith(parts[-1][:4]) or parts[0].startswith(last[:4]) or last[:4] in local):
                return clean_ws(n)
    return None


def infer_role(email: str, text: str) -> str:
    local = email.split("@")[0]
    i = text.find(email)
    ctx = strip_accents(text[max(0, i - 220): i + 60]).lower() if i >= 0 else ""
    if GENERIC_LOCAL.match(local) or re.search(r"human resources|ressources humaines|personalabteilung|personaldienst|\bhr\b|recruit", ctx):
        if re.search(r"phd|doctora|graduate|program", local + ctx):
            return "Coordination du programme doctoral (adresse indiquée dans l'annonce)"
        return "Candidatures / recrutement (adresse indiquée dans l'annonce)"
    if re.search(r"coordinat", ctx):
        return "Coordinateur·rice (selon l'annonce)"
    if re.search(r"(group leader|principal investigator|\bpi\b|head of|lab(?:oratory)? (?:head|leader)|laborleit|gruppenleit|chef|director|directeur|leiter|professor|prof\.)", ctx):
        return "Responsable du laboratoire / PI (selon l'annonce)"
    return "Contact indiqué dans l'annonce"


def extract_contacts(html: str | None, text: str, source_url: str, verified_at: str) -> list[dict]:
    """Contacts dont l'adresse figure littéralement sur la page source (vérifiés par construction)."""
    found: dict[str, dict] = {}
    raw = _deobfuscate(text)
    emails = []
    if html:
        for m in re.finditer(r"mailto:([^\"'?>\s]+)", html, re.I):
            emails.append(m.group(1))
    emails += EMAIL_RE.findall(raw)
    for e in emails:
        e = e.strip(".,;:()<> ").lower()
        if not EMAIL_RE.fullmatch(e) or BAD_EMAIL.search(e) or e in found:
            continue
        name = name_for_email(e, raw)
        phone = None
        i = raw.lower().find(e)
        if i >= 0:
            pm = PHONE_RE.search(raw[max(0, i - 200): i + 200])
            if pm:
                phone = clean_ws(pm.group(0))
        found[e] = {
            "name": name,
            "role": infer_role(e, raw),
            "email": e,
            "phone": phone,
            "linkedin": None,
            "institutional_page": None,
            "lab_page": None,
            "source_url": source_url,
            "verified_at": verified_at,
            "verified": True,
            "verification": "Adresse relevée telle quelle sur la page officielle de l'annonce",
        }
    return list(found.values())[:6]
