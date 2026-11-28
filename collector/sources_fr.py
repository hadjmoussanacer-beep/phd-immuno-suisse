"""Sources surveillées pour la FRANCE (registre indépendant de la Suisse).

Uniquement des pages publiques autorisées par robots.txt ; aucune protection n'est contournée."""
from __future__ import annotations

from urllib.parse import quote_plus

CSP_TERMS = ["doctorant immunologie", "doctorat immunologie", "thèse immunologie", "doctorant immunité",
             "doctorant infection", "doctorant inflammation", "doctorant vaccin", "doctorant lymphocytes",
             "doctorant immunothérapie", "contrat doctoral immunologie", "PhD immunology"]
FT_TERMS = ["doctorant immunologie", "thèse immunologie", "doctorant immunothérapie", "thèse CIFRE immunologie",
            "doctorant infectiologie"]
INSERM_TERMS = ["doctorant", "thèse", "phd", "doctoral"]

SOURCES_FR: list[dict] = [
    {"id": "fr_csp", "name": "Choisir le service public (CNRS, Inserm, universités…)", "type": "html_list",
     "urls": [f"https://choisirleservicepublic.gouv.fr/nos-offres/filtres/mot-cles/{quote_plus(t)}/" for t in CSP_TERMS],
     "link": r"/offre-emploi/", "home": "https://choisirleservicepublic.gouv.fr/nos-offres/"},
    {"id": "fr_sfi", "name": "Société Française d'Immunologie – offres de thèse", "type": "html_list",
     "urls": ["https://immunology.fr/en/offres-demploi/?type=PhD", "https://immunology.fr/fr/offres-demploi/?type=PhD"],
     "link": r"immunology\.fr/(en|fr)/job/", "prefilter": False, "home": "https://immunology.fr/en/offres-demploi/?type=PhD"},
    {"id": "fr_cnrs", "name": "Portail emploi CNRS (dernières offres « Doctorant »)", "type": "html_list",
     "urls": ["https://emploi.cnrs.fr/", "https://emploi.cnrs.fr/Bassins/Alsace/Offres.aspx"],
     "link": r"/Offres/Doctorant/[^/]+/Default\.aspx$", "prefilter": False, "home": "https://emploi.cnrs.fr/Offres/Recherche.aspx",
     "institution": "CNRS"},
    {"id": "fr_inserm", "name": "Inserm – offres d'emploi (softy.pro)", "type": "html_list",
     "urls": [f"https://inserm.softy.pro/offers?keywords={quote_plus(t)}" for t in INSERM_TERMS],
     "link": r"/offers/\d+$", "home": "https://pro.inserm.fr/rubriques/nous-rejoindre/offres-demploi", "institution": "Inserm"},
    {"id": "fr_pasteur", "name": "Institut Pasteur – offres d'emploi (Talentsoft)", "type": "html_list",
     "url": "https://institutpasteur-recrute.talent-soft.com/offre-de-emploi/liste-toutes-offres.aspx?all=1",
     "link": r"/offre-de-emploi/emploi-", "pages": 8, "page_fmt": "{url}&page={n}",
     "home": "https://institutpasteur-recrute.talent-soft.com/", "institution": "Institut Pasteur"},
    {"id": "fr_gustave", "name": "Gustave Roussy – offres d'emploi", "type": "html_list",
     "url": "https://www.gustaveroussy.fr/offres-emploi", "link": r"/offres-emploi/[a-z\-]+/", "pages": 4,
     "page_fmt": "{url}?page={n}", "home": "https://www.gustaveroussy.fr/offres-emploi", "institution": "Gustave Roussy"},
    {"id": "fr_ciml", "name": "CIML Marseille – offres", "type": "html_list",
     "urls": ["https://www.ciml.univ-mrs.fr/", "https://ciml.univ-mrs.fr/en/"], "link": r"/(en|fr)/job/",
     "home": "https://www.ciml.univ-mrs.fr/", "institution": "Centre d'Immunologie de Marseille-Luminy (CIML)"},
    {"id": "fr_igmm", "name": "IGMM Montpellier – emplois", "type": "html_list",
     "url": "https://www.igmm.cnrs.fr/emplois-stages/", "link": r"/jobs/", "home": "https://www.igmm.cnrs.fr/emplois-stages/",
     "institution": "Institut de Génétique Moléculaire de Montpellier (IGMM)"},
    {"id": "fr_nature", "name": "Nature Careers – France", "type": "html_list",
     "urls": ["https://www.nature.com/naturecareers/jobs/france/immunology", "https://www.nature.com/naturecareers/jobs/france/phd"],
     "link": r"/naturecareers/job/\d+", "home": "https://www.nature.com/naturecareers/jobs/france/"},
    {"id": "fr_francetravail", "name": "France Travail", "type": "html_list",
     "urls": [f"https://candidat.francetravail.fr/offres/recherche?motsCles={quote_plus(t)}" for t in FT_TERMS],
     "link": r"/offres/recherche/detail/\w+$", "prefilter": False, "home": "https://candidat.francetravail.fr/offres/recherche"},
    {"id": "fr_sanofi", "name": "Sanofi – Careers (Workday)", "type": "workday", "tenant": "sanofi", "wd": "wd3",
     "site": "SanofiCareers", "queries": ["PhD", "thèse", "CIFRE", "doctorant", "doctoral"], "home": "https://www.sanofi.com/fr/carrieres",
     "institution": "Sanofi", "country_filter": "France"},
]

SOURCES_NOT_COLLECTED_FR: list[dict] = [
    {"id": "adum", "name": "ADUM (offres de thèse des écoles doctorales)", "home": "https://adum.fr/as/ed/proposition.pl",
     "reason": "Le fichier robots.txt d'ADUM interdit l'accès automatisé aux pages d'offres : non collecté.",
     "advice": "Source majeure pour les contrats doctoraux : consulter manuellement (recherche « immunologie »), surtout de mars à juin."},
    {"id": "abg", "name": "ABG – Association Bernard Gregory", "home": "https://emploi.abg.asso.fr/fr/candidatOffres",
     "reason": "Résultats de recherche chargés en JavaScript, absents du HTML ; pas d'API publique.",
     "advice": "Consulter manuellement (type d'offre « Sujet de thèse », mot-clé immunologie) ; alerte e-mail possible."},
    {"id": "anrt", "name": "ANRT – offres CIFRE", "home": "https://offres-et-candidatures-cifre.anrt.asso.fr/",
     "reason": "Offres consultables après connexion (espace membre) : non collectées.",
     "advice": "Créer un compte candidat ANRT pour voir les offres CIFRE."},
    {"id": "euraxess_fr", "name": "EURAXESS France", "home": "https://euraxess.ec.europa.eu/jobs/search?keywords=immunology&f%5B0%5D=job_country%3A783",
     "reason": "HTTP 403 pour les clients automatisés.", "advice": "Consulter manuellement."},
    {"id": "academicpositions_fr", "name": "Academic Positions (France)", "home": "https://academicpositions.fr/jobs/position/phd/field/immunology",
     "reason": "Protection anti-bot Cloudflare.", "advice": "Consulter manuellement."},
    {"id": "findaphd_fr", "name": "FindAPhD (France)", "home": "https://www.findaphd.com/phds/france/?Keywords=immunology",
     "reason": "Protection anti-bot Cloudflare.", "advice": "Consulter manuellement."},
    {"id": "linkedin_fr", "name": "LinkedIn Jobs (France)", "home": "https://www.linkedin.com/jobs/search/?keywords=th%C3%A8se%20immunologie&location=France",
     "reason": "Conditions d'utilisation interdisant la collecte automatisée.", "advice": "Créer une alerte LinkedIn."},
    {"id": "indeed_fr", "name": "Indeed France", "home": "https://fr.indeed.com/q-these-immunologie-emplois.html",
     "reason": "HTTP 403 pour les clients automatisés.", "advice": "Consulter manuellement."},
    {"id": "crcl", "name": "CRCL Lyon", "home": "https://www.crcl.fr/", "reason": "HTTP 403 pour les clients automatisés.", "advice": "Consulter manuellement."},
    {"id": "ircm", "name": "IRCM Montpellier", "home": "https://www.ircm.fr/", "reason": "Serveur fermant la connexion aux clients automatisés.", "advice": "Consulter manuellement."},
    {"id": "campusfrance", "name": "Campus France", "home": "https://www.campusfrance.org/fr/comment-financer-doctorat-France",
     "reason": "Pages d'information (pas d'offres nominatives).", "advice": "Utile pour les bourses des étudiants internationaux."},
    {"id": "servier_biomerieux", "name": "Servier, bioMérieux, Pierre Fabre, Innate Pharma, Transgene", "home": "https://www.servier.com/carrieres/",
     "reason": "Portails carrière dynamiques sans API publique identifiée (Workday non joignable avec un nom de site public connu).",
     "advice": "Consulter manuellement ; les thèses CIFRE de ces entreprises passent souvent par l'ANRT ou ABG."},
]
