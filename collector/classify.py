"""Classification : doctorat ou non, pertinence immunologie, domaines, localisation suisse."""
from __future__ import annotations

import re

from .extract import strip_accents

# ---------------------------------------------------------------- doctorat

PHD_RE = re.compile(
    r"(\bph\.?\s?d\b|\bphd\b|(?<![a-z-])doctoral|doctorant|doctorante|doktorand|doktorat|doktorierende|dottorand|dottorato|"
    r"doctorate|md[- /]?ph\.?d|predoc|assistant[\w·\-]*\s+doctorant|assistant-e doctorant|assistant\(e\) doctorant|"
    r"(?<![a-z-])doctorat\b|\bthese\b|\bthesis\b|contrat doctoral|\bcifre\b)",
    re.I,
)
STRONG_PHD = re.compile(
    r"(ph\.?\s?d\.?[- ]?(student|candidate|position|researcher|fellow|project|studentship|stelle|opportunit|positions)|(?<![a-z-])doctoral (student|candidate|position|researcher|assistant|fellow)|"
    r"doktorand|(?<![a-z-])doctorant|dottorand|(?<![a-z-])doctoral/postdoctoral|phd/postdoc|phd or postdoc|md[- /]?phd|phd program|"
    r"offre de these|sujet de these|\bthese\b|contrat doctoral|(?<![a-z-])doctorat\b)",
    re.I,
)
NOT_PHD_TITLE = re.compile(
    r"(post[- ]?doc|postdoctoral|post-doctoral|oberassist|professor|professur|professeur|tenure|technician|technicien|"
    r"laborant|scientist|engineer|ingenieur|manager|lecturer|intern\b|internship|praktik|stage\b|stagiaire|"
    r"assistant professor|research associate|senior|head of|director|leiter|chef de|bioinformatician|study nurse|"
    r"master thesis|masterarbeit|travail de master|bachelor|alternance|apprenti|stage de master|stage m2|"
    r"charge de recherche|maitre de conferences|praticien|\binterne\b)",
    re.I,
)


def phd_status(title: str, text: str = "") -> tuple[bool, str]:
    """(est_un_doctorat, raison)."""
    t = strip_accents(title)
    if STRONG_PHD.search(t):
        return True, "intitulé de doctorat"
    if NOT_PHD_TITLE.search(t):
        return False, "intitulé de postdoc / autre poste"
    if PHD_RE.search(t):
        return True, "intitulé contenant PhD/doctorat"
    # titres neutres : on regarde le début du texte
    head = strip_accents(text[:1500])
    if re.search(r"(phd student|doctoral student|doctoral candidate|doktorand|doctorant|phd candidate|phd position)", head, re.I) \
            and not re.search(r"(postdoc|post-doc|postdoctoral)", head[:400], re.I):
        return True, "annonce décrivant un poste de doctorant"
    return False, "pas un poste de doctorat"


# ---------------------------------------------------------------- immunologie

CORE = [
    r"immunolog", r"\bimmun", r"immuno", r"t[- ]cell", r"b[- ]cell", r"lymphocyt", r"antibod", r"antikorper", r"anticorps",
    r"vaccin", r"impf", r"autoimmun", r"inflamm", r"entzund", r"cytokin", r"zytokin", r"macrophag", r"dendritic", r"dendritiq",
    r"microglia", r"allerg", r"car[- ]?t\b", r"neutrophil", r"\bmhc\b", r"antigen", r"\bnk cell", r"interferon",
    r"thymus", r"thymic", r"germinal cent", r"plasma cell", r"monocyt", r"mast cell", r"innate", r"adaptive immun",
    r"host defen", r"atopic", r"asthma", r"lymph node", r"tolerance", r"immunotherap", r"checkpoint",
    r"lymphocytes? [tb]\b", r"cellules? (t|b|nk|dendritiques|presentatrices)\b", r"auto-immun", r"immunite",
    r"reponse immun", r"cellules? myeloides?", r"inflammasome",
]
INFECT = [
    r"infect", r"pathogen", r"\bviral", r"\bvirus", r"virolog", r"bacteri", r"parasit", r"malaria", r"tubercul",
    r"\bhiv\b", r"influenza", r"sepsis", r"antimicrob", r"microbiot", r"microbiome", r"host-microbe", r"host-pathogen",
    r"plasmodium", r"leishmania", r"trypanosom", r"fung", r"mycobact",
]
CORE_RX = [re.compile(p, re.I) for p in CORE]
INF_RX = [re.compile(p, re.I) for p in INFECT]

DOMAINS = [
    ("Immunologie fondamentale et clinique", r"immunolog|immune system|systeme immunitaire|immunsystem"),
    ("Immunologie moléculaire et cellulaire", r"t[- ]cell|b[- ]cell|lymphocyt|macrophag|dendritic|nk cell|neutrophil|cytokin|antigen|tcr\b|thym|germinal|plasma cell|monocyt|innate|mast cell|antibod"),
    ("Immuno-oncologie / immunologie tumorale", r"tumou?r immun|cancer immun|immuno-?oncolog|tumou?r microenvironment|anti-?tumou?r|tumou?r-infiltrat|onco-?immun|leukemia|leukaemia|lymphoma|cancer neuroimmun"),
    ("Immunothérapie", r"immunotherap|car[- ]?t\b|checkpoint|bispecific|cancer vaccine|adoptive (cell|t)"),
    ("Neuro-immunologie", r"neuro-?immun|microglia|neuroinflamm|multiple sclerosis|brain immun|nervous system.*immun"),
    ("Maladies auto-immunes", r"autoimmun|auto-immun|lupus|rheumat|type 1 diabetes|multiple sclerosis|psoriasis|inflammatory bowel|\bibd\b|celiac|autoreactive"),
    ("Maladies infectieuses", r"infect|pathogen|virus|viral|bacteri|tubercul|malaria|parasit|\bhiv\b|influenza|sepsis|antimicrob|trypanosom|plasmodium"),
    ("Microbiologie et immunologie", r"microbiol|microbiot|microbiome|host-microbe|host-pathogen|commensal"),
    ("Vaccinologie", r"vaccin"),
    ("Inflammation", r"inflamm|inflammasome|entzund"),
    ("Allergologie et asthme", r"allerg|asthma|atopic|eczema|dermatitis"),
    ("Biologie cellulaire et moléculaire (immunologie)", r"signal(l)?ing|transcription|epigenet|single-cell|crispr|metabolism|proteomic|molecular mechanism"),
    ("Immunologie translationnelle", r"translational|patient|clinical|human samples|cohort|biomarker|md[- ]?phd"),
    ("Thérapie cellulaire et génique", r"cell therap|gene therap|car[- ]?t\b|gene editing|engineered (t )?cells"),
]
DOMAINS_RX = [(n, re.compile(p, re.I)) for n, p in DOMAINS]


def immuno_relevance(title: str, text: str) -> dict:
    t = strip_accents(title).lower()
    b = strip_accents(text).lower()
    title_core = [p.pattern for p in CORE_RX if p.search(t)]
    title_inf = [p.pattern for p in INF_RX if p.search(t)]
    body_core = [p.pattern for p in CORE_RX if p.search(b)]
    body_inf = [p.pattern for p in INF_RX if p.search(b)]
    pts = 0
    if re.search(r"immunolog", t):
        pts = 32
    elif title_core:
        pts = 26
    elif title_inf:
        pts = 16
    pts += min(12, 2 * len(set(body_core) - set(title_core)))
    pts += min(6, len(set(body_inf) - set(title_inf)))
    pts = min(40, pts)
    domains = [n for n, rx in DOMAINS_RX if rx.search(t + " " + b[:8000])]
    if not any(d for d in domains if d != "Biologie cellulaire et moléculaire (immunologie)" and d != "Immunologie translationnelle"):
        domains = [d for d in domains if d not in ("Biologie cellulaire et moléculaire (immunologie)", "Immunologie translationnelle")]
    def _term(x: str) -> str:
        x = x.replace("[- ]?", "-").replace("[- ]", "-").replace("\\b", "")
        return re.sub(r"[\\^$?]", "", x)

    terms = sorted({_term(x) for x in title_core + body_core + title_inf + body_inf})
    n_body_core = len(set(body_core))
    relevant = pts >= 14 and (bool(title_core) or n_body_core >= 4 or (bool(title_inf) and n_body_core >= 2))
    return {"points": pts, "relevant": relevant, "domains": domains[:6], "terms": terms[:15],
            "title_hit": bool(title_core or title_inf)}


# ---------------------------------------------------------------- géographie

CANTONS = {
    "ZH": "Zurich", "BE": "Berne", "LU": "Lucerne", "UR": "Uri", "SZ": "Schwytz", "OW": "Obwald", "NW": "Nidwald",
    "GL": "Glaris", "ZG": "Zoug", "FR": "Fribourg", "SO": "Soleure", "BS": "Bâle-Ville", "BL": "Bâle-Campagne",
    "SH": "Schaffhouse", "AR": "Appenzell Rh.-Ext.", "AI": "Appenzell Rh.-Int.", "SG": "Saint-Gall", "GR": "Grisons",
    "AG": "Argovie", "TG": "Thurgovie", "TI": "Tessin", "VD": "Vaud", "VS": "Valais", "NE": "Neuchâtel", "GE": "Genève",
    "JU": "Jura",
}

# ville -> (nom affiché, canton, lat, lng)
CITIES = {
    "zurich": ("Zurich", "ZH", 47.3769, 8.5417), "zuerich": ("Zurich", "ZH", 47.3769, 8.5417),
    "basel": ("Bâle", "BS", 47.5596, 7.5886), "bale": ("Bâle", "BS", 47.5596, 7.5886), "basle": ("Bâle", "BS", 47.5596, 7.5886),
    "bern": ("Berne", "BE", 46.9480, 7.4474), "berne": ("Berne", "BE", 46.9480, 7.4474),
    "lausanne": ("Lausanne", "VD", 46.5197, 6.6323), "epalinges": ("Epalinges", "VD", 46.5480, 6.6630),
    "ecublens": ("Ecublens (EPFL)", "VD", 46.5191, 6.5668),
    "geneva": ("Genève", "GE", 46.2044, 6.1432), "geneve": ("Genève", "GE", 46.2044, 6.1432), "genf": ("Genève", "GE", 46.2044, 6.1432),
    "plan-les-ouates": ("Plan-les-Ouates", "GE", 46.1670, 6.1170),
    "fribourg": ("Fribourg", "FR", 46.8065, 7.1620), "freiburg": ("Fribourg", "FR", 46.8065, 7.1620),
    "neuchatel": ("Neuchâtel", "NE", 46.9900, 6.9293),
    "lugano": ("Lugano", "TI", 46.0037, 8.9511), "bellinzona": ("Bellinzona", "TI", 46.1946, 9.0244),
    "davos": ("Davos", "GR", 46.8027, 9.8360), "chur": ("Coire", "GR", 46.8508, 9.5320),
    "st. gallen": ("Saint-Gall", "SG", 47.4245, 9.3767), "st gallen": ("Saint-Gall", "SG", 47.4245, 9.3767),
    "luzern": ("Lucerne", "LU", 47.0502, 8.3093), "lucerne": ("Lucerne", "LU", 47.0502, 8.3093),
    "allschwil": ("Allschwil", "BL", 47.5507, 7.5360), "kaiseraugst": ("Kaiseraugst", "AG", 47.5380, 7.7300),
    "schlieren": ("Schlieren", "ZH", 47.3960, 8.4470), "wadenswil": ("Wädenswil", "ZH", 47.2290, 8.6720),
    "winterthur": ("Winterthur", "ZH", 47.4988, 8.7237), "dubendorf": ("Dübendorf", "ZH", 47.3970, 8.6180),
    "otelfingen": ("Otelfingen", "ZH", 47.4590, 8.3920),
    "sion": ("Sion", "VS", 46.2330, 7.3600), "visp": ("Viège", "VS", 46.2946, 7.8780),
    "mittelhausern": ("Mittelhäusern", "BE", 46.8760, 7.3690), "aarau": ("Aarau", "AG", 47.3900, 8.0450),
    "zug": ("Zoug", "ZG", 47.1662, 8.5155), "rotkreuz": ("Rotkreuz", "ZG", 47.1420, 8.4310),
    "villigen": ("Villigen (PSI)", "AG", 47.5380, 8.2290), "vevey": ("Vevey", "VD", 46.4628, 6.8419),
    "aubonne": ("Aubonne", "VD", 46.4950, 6.3900), "monthey": ("Monthey", "VS", 46.2550, 6.9540),
    "liestal": ("Liestal", "BL", 47.4840, 7.7340), "wadenswil ": ("Wädenswil", "ZH", 47.2290, 8.6720),
}

# motif -> (établissement canonique, clé ville, lat, lng)
INSTITUTIONS = [
    (r"\beth\b|eth zurich|eth zürich|ethz", "ETH Zurich", "zurich", 47.3763, 8.5476),
    (r"\bepfl\b|ecole polytechnique federale de lausanne", "EPFL", "ecublens", 46.5191, 6.5668),
    (r"university hospital zurich|universitatsspital zurich|\busz\b", "Hôpital universitaire de Zurich (USZ)", "zurich", 47.3770, 8.5508),
    (r"\bsiaf\b|swiss institute of allergy", "SIAF – Swiss Institute of Allergy and Asthma Research (UZH)", "davos", 46.8013, 9.8253),
    (r"ck-care|christine kuhne", "CK-CARE (Davos)", "davos", 46.8013, 9.8253),
    (r"university of zurich|universitat zurich|\buzh\b", "Université de Zurich (UZH)", "zurich", 47.3744, 8.5486),
    (r"swiss tph|swiss tropical|tropen- und public health", "Swiss Tropical and Public Health Institute (Swiss TPH)", "allschwil", 47.5536, 7.5363),
    (r"friedrich miescher|\bfmi\b", "Friedrich Miescher Institute (FMI)", "basel", 47.5713, 7.5704),
    (r"biozentrum", "Biozentrum, Université de Bâle", "basel", 47.5677, 7.5810),
    (r"university hospital basel|universitatsspital basel|\busb\b", "Hôpital universitaire de Bâle (USB)", "basel", 47.5620, 7.5833),
    (r"university of basel|universitat basel|unibas", "Université de Bâle", "basel", 47.5584, 7.5833),
    (r"inselspital|insel gruppe|inselgruppe", "Inselspital – Hôpital universitaire de Berne", "bern", 46.9470, 7.4250),
    (r"university of bern|universitat bern|unibe", "Université de Berne", "bern", 46.9506, 7.4381),
    (r"ludwig", "Ludwig Institute for Cancer Research Lausanne", "lausanne", 46.5262, 6.6430),
    (r"isrec", "ISREC (EPFL)", "ecublens", 46.5191, 6.5668),
    (r"\bchuv\b|centre hospitalier universitaire vaudois|lausanne university hospital", "CHUV – Centre hospitalier universitaire vaudois", "lausanne", 46.5253, 6.6420),
    (r"university of lausanne|universite de lausanne|\bunil\b", "Université de Lausanne (UNIL)", "lausanne", 46.5225, 6.5794),
    (r"\bhug\b|hopitaux universitaires de geneve|geneva university hospitals", "Hôpitaux universitaires de Genève (HUG)", "geneve", 46.1934, 6.1488),
    (r"university of geneva|universite de geneve|\bunige\b", "Université de Genève (UNIGE)", "geneve", 46.1993, 6.1450),
    (r"university of fribourg|universite de fribourg|universitat freiburg|unifr", "Université de Fribourg", "fribourg", 46.7933, 7.1557),
    (r"university of neuchatel|universite de neuchatel|unine", "Université de Neuchâtel", "neuchatel", 46.9932, 6.9381),
    (r"institute for research in biomedicine|\birb\b", "Institute for Research in Biomedicine (IRB), Bellinzona", "bellinzona", 46.1880, 9.0240),
    (r"institute of oncology research|\bior\b", "Institute of Oncology Research (IOR), Bellinzona", "bellinzona", 46.1880, 9.0240),
    (r"universita della svizzera italiana|\busi\b|università della svizzera", "Università della Svizzera italiana (USI)", "lugano", 46.0110, 8.9580),
    (r"kantonsspital st\.? ?gallen|\bkssg\b|hoch health ostschweiz", "HOCH Health Ostschweiz / Kantonsspital St. Gallen", "st. gallen", 47.4320, 9.3880),
    (r"roche", "Roche", "basel", 47.5594, 7.6060),
    (r"novartis", "Novartis", "basel", 47.5713, 7.5704),
    (r"lonza", "Lonza", "basel", 47.5500, 7.5900),
    (r"csl behring|\bcsl\b", "CSL Behring", "bern", 46.9630, 7.4650),
    (r"merck", "Merck", "aubonne", 46.4950, 6.3900),
    (r"philochem|philogen", "Philochem AG", "otelfingen", 47.4590, 8.3920),
    (r"paul scherrer|\bpsi\b", "Institut Paul Scherrer (PSI)", "villigen", 47.5380, 8.2290),
    (r"institute of virology and immunology|\bivi\b", "Institut de virologie et d'immunologie (IVI)", "mittelhausern", 46.8760, 7.3690),
    (r"zhaw|zurich university of applied sciences", "ZHAW", "wadenswil", 47.2290, 8.6720),
    (r"life science zurich graduate school", "Life Science Zurich Graduate School (UZH/ETH)", "zurich", 47.3744, 8.5486),
]
INST_RX = [(re.compile(p, re.I), n, c, la, ln) for p, n, c, la, ln in INSTITUTIONS]


def normalize_institution(*texts: str) -> tuple[str | None, str | None, float | None, float | None]:
    blob = strip_accents(" ".join(t for t in texts if t))
    for rx, name, city, la, ln in INST_RX:
        if rx.search(blob):
            return name, city, la, ln
    return None, None, None, None


def locate(city_text: str | None, *texts: str) -> dict:
    """Renvoie {city, canton, canton_name, lat, lng, swiss: bool|None}."""
    cand = strip_accents((city_text or "")).lower()
    for key, (name, can, la, ln) in CITIES.items():
        if key and re.search(rf"\b{re.escape(key.strip())}\b", cand):
            return {"city": name, "canton": can, "canton_name": CANTONS[can], "lat": la, "lng": ln, "swiss": True}
    blob = strip_accents(" ".join(t for t in texts if t)).lower()[:3000]
    for key, (name, can, la, ln) in CITIES.items():
        if re.search(rf"\b{re.escape(key.strip())}\b", blob):
            return {"city": name, "canton": can, "canton_name": CANTONS[can], "lat": la, "lng": ln, "swiss": True}
    swiss = None
    if re.search(r"switzerland|schweiz|suisse|svizzera", cand + " " + blob):
        swiss = True
    return {"city": None, "canton": None, "canton_name": None, "lat": None, "lng": None, "swiss": swiss}


NON_SWISS = re.compile(
    r"\b(germany|deutschland|allemagne|france|austria|osterreich|italy|italia|usa|united states|uk|united kingdom|"
    r"cambridge|boston|london|munich|munchen|berlin|paris|lyon|vienna|wien|milano|singapore|china|shanghai|"
    r"penzberg|mannheim|south san francisco|basking ridge|east hanover|welwyn|freiburg im breisgau|"
    r"mulhouse|strasbourg|konstanz|lorrach|heidelberg)\b",
    re.I,
)
