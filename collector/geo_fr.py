"""Géographie et établissements français (localisation des offres et laboratoires en France)."""
from __future__ import annotations

import re

from .extract import strip_accents

# ville -> (nom affiché, code département, département, région, lat, lng)
CITIES_FR = {
    "paris": ("Paris", "75", "Paris", "Île-de-France", 48.8566, 2.3522),
    "villejuif": ("Villejuif", "94", "Val-de-Marne", "Île-de-France", 48.7944, 2.3639),
    "creteil": ("Créteil", "94", "Val-de-Marne", "Île-de-France", 48.7904, 2.4556),
    "orsay": ("Orsay", "91", "Essonne", "Île-de-France", 48.6990, 2.1870),
    "gif-sur-yvette": ("Gif-sur-Yvette", "91", "Essonne", "Île-de-France", 48.7018, 2.1340),
    "saclay": ("Saclay", "91", "Essonne", "Île-de-France", 48.7307, 2.1700),
    "evry": ("Évry", "91", "Essonne", "Île-de-France", 48.6290, 2.4410),
    "fontenay-aux-roses": ("Fontenay-aux-Roses", "92", "Hauts-de-Seine", "Île-de-France", 48.7900, 2.2870),
    "clamart": ("Clamart", "92", "Hauts-de-Seine", "Île-de-France", 48.8000, 2.2660),
    "le kremlin-bicetre": ("Le Kremlin-Bicêtre", "94", "Val-de-Marne", "Île-de-France", 48.8100, 2.3580),
    "kremlin-bicetre": ("Le Kremlin-Bicêtre", "94", "Val-de-Marne", "Île-de-France", 48.8100, 2.3580),
    "bobigny": ("Bobigny", "93", "Seine-Saint-Denis", "Île-de-France", 48.9100, 2.4400),
    "versailles": ("Versailles", "78", "Yvelines", "Île-de-France", 48.8049, 2.1204),
    "jouy-en-josas": ("Jouy-en-Josas", "78", "Yvelines", "Île-de-France", 48.7650, 2.1660),
    "marcy-l'etoile": ("Marcy-l'Étoile", "69", "Rhône", "Auvergne-Rhône-Alpes", 45.7820, 4.7150),
    "marseille": ("Marseille", "13", "Bouches-du-Rhône", "Provence-Alpes-Côte d'Azur", 43.2965, 5.3698),
    "nice": ("Nice", "06", "Alpes-Maritimes", "Provence-Alpes-Côte d'Azur", 43.7102, 7.2620),
    "sophia antipolis": ("Sophia Antipolis", "06", "Alpes-Maritimes", "Provence-Alpes-Côte d'Azur", 43.6163, 7.0552),
    "valbonne": ("Valbonne", "06", "Alpes-Maritimes", "Provence-Alpes-Côte d'Azur", 43.6410, 7.0090),
    "lyon": ("Lyon", "69", "Rhône", "Auvergne-Rhône-Alpes", 45.7640, 4.8357),
    "villeurbanne": ("Villeurbanne", "69", "Rhône", "Auvergne-Rhône-Alpes", 45.7719, 4.8902),
    "bron": ("Bron", "69", "Rhône", "Auvergne-Rhône-Alpes", 45.7380, 4.9130),
    "pierre-benite": ("Pierre-Bénite", "69", "Rhône", "Auvergne-Rhône-Alpes", 45.7030, 4.8240),
    "grenoble": ("Grenoble", "38", "Isère", "Auvergne-Rhône-Alpes", 45.1885, 5.7245),
    "la tronche": ("La Tronche", "38", "Isère", "Auvergne-Rhône-Alpes", 45.2050, 5.7460),
    "clermont-ferrand": ("Clermont-Ferrand", "63", "Puy-de-Dôme", "Auvergne-Rhône-Alpes", 45.7772, 3.0870),
    "saint-etienne": ("Saint-Étienne", "42", "Loire", "Auvergne-Rhône-Alpes", 45.4397, 4.3872),
    "toulouse": ("Toulouse", "31", "Haute-Garonne", "Occitanie", 43.6047, 1.4442),
    "montpellier": ("Montpellier", "34", "Hérault", "Occitanie", 43.6108, 3.8767),
    "nimes": ("Nîmes", "30", "Gard", "Occitanie", 43.8367, 4.3601),
    "bordeaux": ("Bordeaux", "33", "Gironde", "Nouvelle-Aquitaine", 44.8378, -0.5792),
    "pessac": ("Pessac", "33", "Gironde", "Nouvelle-Aquitaine", 44.8067, -0.6311),
    "talence": ("Talence", "33", "Gironde", "Nouvelle-Aquitaine", 44.8000, -0.5900),
    "limoges": ("Limoges", "87", "Haute-Vienne", "Nouvelle-Aquitaine", 45.8336, 1.2611),
    "poitiers": ("Poitiers", "86", "Vienne", "Nouvelle-Aquitaine", 46.5802, 0.3404),
    "la rochelle": ("La Rochelle", "17", "Charente-Maritime", "Nouvelle-Aquitaine", 46.1603, -1.1511),
    "strasbourg": ("Strasbourg", "67", "Bas-Rhin", "Grand Est", 48.5734, 7.7521),
    "illkirch": ("Illkirch-Graffenstaden", "67", "Bas-Rhin", "Grand Est", 48.5290, 7.7140),
    "illkirch-graffenstaden": ("Illkirch-Graffenstaden", "67", "Bas-Rhin", "Grand Est", 48.5290, 7.7140),
    "nancy": ("Nancy", "54", "Meurthe-et-Moselle", "Grand Est", 48.6921, 6.1844),
    "vandoeuvre-les-nancy": ("Vandœuvre-lès-Nancy", "54", "Meurthe-et-Moselle", "Grand Est", 48.6570, 6.1700),
    "metz": ("Metz", "57", "Moselle", "Grand Est", 49.1193, 6.1757),
    "reims": ("Reims", "51", "Marne", "Grand Est", 49.2583, 4.0317),
    "mulhouse": ("Mulhouse", "68", "Haut-Rhin", "Grand Est", 47.7508, 7.3359),
    "lille": ("Lille", "59", "Nord", "Hauts-de-France", 50.6292, 3.0573),
    "loos": ("Loos", "59", "Nord", "Hauts-de-France", 50.6100, 3.0170),
    "amiens": ("Amiens", "80", "Somme", "Hauts-de-France", 49.8941, 2.2958),
    "nantes": ("Nantes", "44", "Loire-Atlantique", "Pays de la Loire", 47.2184, -1.5536),
    "angers": ("Angers", "49", "Maine-et-Loire", "Pays de la Loire", 47.4784, -0.5632),
    "rennes": ("Rennes", "35", "Ille-et-Vilaine", "Bretagne", 48.1173, -1.6778),
    "brest": ("Brest", "29", "Finistère", "Bretagne", 48.3904, -4.4861),
    "tours": ("Tours", "37", "Indre-et-Loire", "Centre-Val de Loire", 47.3941, 0.6848),
    "nouzilly": ("Nouzilly", "37", "Indre-et-Loire", "Centre-Val de Loire", 47.5450, 0.7480),
    "orleans": ("Orléans", "45", "Loiret", "Centre-Val de Loire", 47.9030, 1.9093),
    "dijon": ("Dijon", "21", "Côte-d'Or", "Bourgogne-Franche-Comté", 47.3220, 5.0415),
    "besancon": ("Besançon", "25", "Doubs", "Bourgogne-Franche-Comté", 47.2378, 6.0241),
    "caen": ("Caen", "14", "Calvados", "Normandie", 49.1829, -0.3707),
    "rouen": ("Rouen", "76", "Seine-Maritime", "Normandie", 49.4432, 1.0999),
    "le havre": ("Le Havre", "76", "Seine-Maritime", "Normandie", 49.4944, 0.1079),
    "ajaccio": ("Ajaccio", "2A", "Corse-du-Sud", "Corse", 41.9192, 8.7386),
    "corte": ("Corte", "2B", "Haute-Corse", "Corse", 42.3060, 9.1500),
    "pointe-a-pitre": ("Pointe-à-Pitre", "971", "Guadeloupe", "Guadeloupe", 16.2410, -61.5330),
    "cayenne": ("Cayenne", "973", "Guyane", "Guyane", 4.9224, -52.3135),
    "saint-denis (reunion)": ("Saint-Denis (La Réunion)", "974", "La Réunion", "La Réunion", -20.8823, 55.4504),
    "montpellier cedex": ("Montpellier", "34", "Hérault", "Occitanie", 43.6108, 3.8767),
}
REGIONS_FR = sorted({v[3] for v in CITIES_FR.values()})

# motif -> (établissement canonique, clé ville, lat, lng)
INSTITUTIONS_FR = [
    (r"institut pasteur(?! de lille)", "Institut Pasteur", "paris", 48.8403, 2.3105),
    (r"institut pasteur de lille", "Institut Pasteur de Lille", "lille", 50.6260, 3.0620),
    (r"institut curie|curie institute", "Institut Curie", "paris", 48.8442, 2.3442),
    (r"gustave roussy", "Gustave Roussy", "villejuif", 48.7944, 2.3497),
    (r"institut imagine|imagine institute", "Institut Imagine", "paris", 48.8454, 2.3155),
    (r"institut cochin|cochin institute", "Institut Cochin", "paris", 48.8378, 2.3402),
    (r"\bciml\b|centre d'immunologie de marseille", "Centre d'Immunologie de Marseille-Luminy (CIML)", "marseille", 43.2318, 5.4396),
    (r"\bcrcl\b|centre de recherche en cancerologie de lyon", "Centre de Recherche en Cancérologie de Lyon (CRCL)", "lyon", 45.7330, 4.8830),
    (r"\bciri\b|centre international de recherche en infectiologie", "Centre International de Recherche en Infectiologie (CIRI)", "lyon", 45.7290, 4.8290),
    (r"\bircm\b|institut de recherche en cancerologie de montpellier", "Institut de Recherche en Cancérologie de Montpellier (IRCM)", "montpellier", 43.6310, 3.8530),
    (r"\bigmm\b|institut de genetique moleculaire de montpellier", "Institut de Génétique Moléculaire de Montpellier (IGMM)", "montpellier", 43.6380, 3.8620),
    (r"\birim\b|institut de recherche en infectiologie de montpellier", "Institut de Recherche en Infectiologie de Montpellier (IRIM)", "montpellier", 43.6380, 3.8620),
    (r"\bipbs\b|institut de pharmacologie et de biologie structurale", "Institut de Pharmacologie et de Biologie Structurale (IPBS)", "toulouse", 43.5620, 1.4630),
    (r"infinity|institut toulousain des maladies infectieuses", "Infinity – Institut Toulousain des Maladies Infectieuses et Inflammatoires", "toulouse", 43.6080, 1.4010),
    (r"\bcrct\b|centre de recherche en cancerologie de toulouse", "Centre de Recherche en Cancérologie de Toulouse (CRCT)", "toulouse", 43.5570, 1.3880),
    (r"\bibmc\b|i2ct|upr ?3572", "IBMC – Immunologie, Immunopathologie et Chimie Thérapeutique (Strasbourg)", "strasbourg", 48.5800, 7.7640),
    (r"\bigbmc\b", "IGBMC (Illkirch)", "illkirch", 48.5290, 7.7140),
    (r"\bimcbio\b", "IMCBio – Université de Strasbourg", "strasbourg", 48.5800, 7.7640),
    (r"\bcr2ti\b|center for research in transplantation", "CR2TI – Nantes", "nantes", 47.2110, -1.5530),
    (r"\bciil\b|center for infection and immunity of lille", "CIIL – Institut Pasteur de Lille", "lille", 50.6260, 3.0620),
    (r"\bcribl\b", "CRIBL – Université de Limoges", "limoges", 45.8180, 1.2270),
    (r"\bc3m\b|centre mediterraneen de medecine moleculaire", "C3M – Nice", "nice", 43.7040, 7.2780),
    (r"\bircan\b", "IRCAN – Nice", "nice", 43.7040, 7.2780),
    (r"immunoconcept", "ImmunoConcEpT – Bordeaux", "bordeaux", 44.8270, -0.6040),
    (r"\bcimi\b", "CIMI-Paris", "paris", 48.8380, 2.3640),
    (r"\binem\b|necker enfants malades", "Institut Necker Enfants Malades", "paris", 48.8460, 2.3150),
    (r"universite paris cite|universite de paris cite|paris cite university", "Université Paris Cité", "paris", 48.8270, 2.3820),
    (r"sorbonne universite", "Sorbonne Université", "paris", 48.8460, 2.3560),
    (r"universite paris-saclay|paris-saclay", "Université Paris-Saclay", "orsay", 48.7110, 2.1700),
    (r"universite psl|\bpsl\b", "Université PSL", "paris", 48.8460, 2.3440),
    (r"universite de montpellier", "Université de Montpellier", "montpellier", 43.6320, 3.8650),
    (r"universite de strasbourg|\bunistra\b", "Université de Strasbourg", "strasbourg", 48.5800, 7.7640),
    (r"universite de bordeaux", "Université de Bordeaux", "bordeaux", 44.8270, -0.6040),
    (r"universite (claude bernard )?lyon ?1|universite de lyon", "Université Claude Bernard Lyon 1", "lyon", 45.7800, 4.8650),
    (r"aix-marseille universite|aix marseille universite|\bamu\b", "Aix-Marseille Université", "marseille", 43.2318, 5.4396),
    (r"universite (de )?toulouse|universite paul sabatier", "Université de Toulouse", "toulouse", 43.5620, 1.4690),
    (r"universite de lille", "Université de Lille", "lille", 50.6100, 3.1400),
    (r"universite grenoble alpes", "Université Grenoble Alpes", "grenoble", 45.1930, 5.7680),
    (r"nantes universite|universite de nantes", "Nantes Université", "nantes", 47.2110, -1.5530),
    (r"universite de rennes", "Université de Rennes", "rennes", 48.1150, -1.6380),
    (r"universite de lorraine", "Université de Lorraine", "nancy", 48.6570, 6.1700),
    (r"universite cote d'azur", "Université Côte d'Azur", "nice", 43.7040, 7.2780),
    (r"universite de tours", "Université de Tours", "tours", 47.3600, 0.7020),
    (r"universite d'orleans", "Université d'Orléans", "orleans", 47.8440, 1.9330),
    (r"universite de limoges", "Université de Limoges", "limoges", 45.8180, 1.2270),
    (r"\bap-hp\b|assistance publique", "AP-HP", "paris", 48.8360, 2.3460),
    (r"hospices civils de lyon", "Hospices Civils de Lyon", "lyon", 45.7420, 4.8270),
    (r"\bchu\b de montpellier", "CHU de Montpellier", "montpellier", 43.6310, 3.8530),
    (r"\bchu\b de bordeaux", "CHU de Bordeaux", "bordeaux", 44.8270, -0.6040),
    (r"\bchu\b de toulouse", "CHU de Toulouse", "toulouse", 43.5570, 1.3880),
    (r"\bchu\b de lille", "CHU de Lille", "lille", 50.6100, 3.0330),
    (r"\binrae\b", "INRAE", "jouy-en-josas", 48.7650, 2.1660),
    (r"\bcea\b", "CEA", "fontenay-aux-roses", 48.7900, 2.2870),
    (r"\bird\b|institut de recherche pour le developpement", "IRD", "marseille", 43.2965, 5.3698),
    (r"sanofi", "Sanofi", "paris", 48.8400, 2.3000),
    (r"servier", "Servier", "orleans", 47.9030, 1.9093),
    (r"pierre fabre", "Pierre Fabre", "toulouse", 43.6047, 1.4442),
    (r"biomerieux", "bioMérieux", "marcy-l'etoile", 45.7820, 4.7150),
    (r"innate pharma", "Innate Pharma", "marseille", 43.2318, 5.4396),
    (r"transgene", "Transgene", "illkirch", 48.5290, 7.7140),
    (r"\binserm\b", "Inserm", "paris", 48.8240, 2.3600),
    (r"\bcnrs\b", "CNRS", "paris", 48.8480, 2.2640),
]
INST_RX_FR = [(re.compile(p, re.I), n, c, la, ln) for p, n, c, la, ln in INSTITUTIONS_FR]

NON_FR = re.compile(
    r"\b(switzerland|suisse|schweiz|germany|allemagne|deutschland|belgique|belgium|canada|quebec|montreal|"
    r"sherbrooke|usa|united states|united kingdom|royaume-uni|spain|espagne|italy|italie|luxembourg|"
    r"netherlands|pays-bas|maroc|morocco|tunisie|algerie|senegal|cote d'ivoire)\b",
    re.I,
)


# codes d'unités -> établissement (prioritaires : plus fiables qu'un nom cité au détour du texte)
UNIT_CODES = {
    "5089": "ipbs", "3572": "i2ct", "7280": "ciml", "1104": "ciml", "8104": "institut cochin", "1016": "institut cochin",
    "932": "institut curie", "1015": "gustave roussy", "1356": "gustave roussy", "9004": "irim", "1111": "ciri",
    "5308": "ciri", "1291": "infinity", "1037": "crct", "1064": "cr2ti", "1065": "c3m", "7276": "cribl", "1262": "cribl",
    "1163": "institut imagine", "1151": "necker enfants malades", "5164": "immunoconcept", "7284": "ircan",
}


def normalize_institution_fr(*texts: str):
    blob = strip_accents(" ".join(t for t in texts if t))
    m = re.search(r"\b(?:UMR|UPR|U|UMRS|INSERM U|UAR|UMR-S|UMR CNRS)[ -]?S?[ -]?(\d{3,4})\b", blob)
    if m and m.group(1) in UNIT_CODES:
        key = UNIT_CODES[m.group(1)]
        for rx, name, city, la, ln in INST_RX_FR:
            if rx.search(key):
                return name, city, la, ln
    # priorité au début du texte (intitulé, en-tête) puis au reste
    for part in (blob[:700], blob):
        for rx, name, city, la, ln in INST_RX_FR:
            if rx.search(part):
                return name, city, la, ln
    return None, None, None, None


def locate_fr(city_text: str | None, *texts: str) -> dict:
    def mk(v, k):
        name, dc, dn, reg, la, ln = v
        return {"city": name, "dept_code": dc, "department": dn, "region": reg, "canton": None,
                "canton_name": None, "lat": la, "lng": ln, "in_country": True}

    cand = strip_accents(city_text or "").lower()
    for key, v in sorted(CITIES_FR.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"(?<![a-z]){re.escape(key)}(?![a-z])", cand):
            return mk(v, key)
    blob = strip_accents(" ".join(t for t in texts if t)).lower()[:3000]
    for key, v in sorted(CITIES_FR.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"(?<![a-z]){re.escape(key)}(?![a-z])", blob):
            return mk(v, key)
    # département sous forme « (75) » ou code postal
    m = re.search(r"\b(\d{2})\d{3}\b", cand + " " + blob)
    in_country = bool(re.search(r"\bfrance\b", cand + " " + blob))
    return {"city": None, "dept_code": None, "department": None, "region": None, "canton": None, "canton_name": None,
            "lat": None, "lng": None, "in_country": in_country or None, "postal_hint": m.group(1) if m else None}
