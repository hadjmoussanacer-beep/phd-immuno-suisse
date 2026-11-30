"""Sources surveillées pour la FRANCE (registre indépendant de la Suisse) : emplois POSTDOCTORAUX en immunologie.

Uniquement des pages publiques autorisées par robots.txt ; aucune protection n'est contournée."""
from __future__ import annotations

from urllib.parse import quote_plus

CSP_TERMS = ["post-doctorant immunologie", "postdoctorant immunologie", "post-doctorat immunologie", "postdoc immunologie",
             "chercheur contractuel immunologie", "post-doctorant immunothérapie", "post-doctorant inflammation",
             "post-doctorant infectiologie", "post-doctorant lymphocytes", "post-doctorant cancer immunité",
             "postdoctoral researcher immunology", "chercheur postdoctoral immunologie"]
FT_TERMS = ["post-doctorant immunologie", "postdoctorant immunologie", "chercheur contractuel immunologie",
            "post-doctorant immunothérapie", "post-doctorant infectiologie"]
INSERM_TERMS = ["post-doctorant", "postdoctorant", "postdoc", "chercheur contractuel"]
JOBSACUK_TERMS = ["postdoctoral immunology", "postdoc immunology", "immunology", "immunotherapy", "inflammation"]
CNRS_BASSINS = ["Alsace", "Aquitaine", "Alpes", "Bretagne-Pays-de-Loire", "Centre-Est", "Centre-Limousin-Poitou-Charentes",
                "Cote-d-Azur", "Hauts-de-France", "Ile-de-France", "Normandie", "Occitanie-Est", "Occitanie-Ouest",
                "Provence-Corse", "Rhone-Auvergne"]

SOURCES_FR: list[dict] = [
    {"id": "fr_csp", "name": "Choisir le service public (CNRS, Inserm, universités, CHU…)", "type": "html_list",
     "urls": [f"https://choisirleservicepublic.gouv.fr/nos-offres/filtres/mot-cles/{quote_plus(t)}/" for t in CSP_TERMS],
     "link": r"/offre-emploi/", "home": "https://choisirleservicepublic.gouv.fr/nos-offres/"},
    {"id": "fr_sfi", "name": "Société Française d'Immunologie – offres de postdoc", "type": "html_list",
     "urls": ["https://immunology.fr/en/offres-demploi/?type=Postdoc", "https://immunology.fr/fr/offres-demploi/?type=Postdoc",
              "https://immunology.fr/en/offres-demploi/"],
     "link": r"immunology\.fr/(en|fr)/job/", "home": "https://immunology.fr/en/offres-demploi/?type=Postdoc"},
    {"id": "fr_cnrs", "name": "Portail emploi CNRS – CDD chercheurs (tous les bassins)", "type": "html_list",
     "urls": [f"https://emploi.cnrs.fr/Bassins/{b}/Offres.aspx" for b in CNRS_BASSINS],
     "link": r"/Offres/CDD/[^/]+/Default\.aspx$", "home": "https://emploi.cnrs.fr/Offres/Recherche.aspx",
     "institution": "CNRS"},
    {"id": "fr_inserm", "name": "Inserm – offres d'emploi (softy.pro)", "type": "html_list",
     "urls": [f"https://inserm.softy.pro/offers?keywords={quote_plus(t)}" for t in INSERM_TERMS],
     "link": r"/offers/\d+$", "home": "https://pro.inserm.fr/rubriques/nous-rejoindre/offres-demploi", "institution": "Inserm"},
    {"id": "fr_pasteur", "name": "Institut Pasteur – offres d'emploi (Talentsoft)", "type": "html_list",
     "url": "https://institutpasteur-recrute.talent-soft.com/offre-de-emploi/liste-toutes-offres.aspx?all=1",
     "link": r"/offre-de-emploi/emploi-", "pages": 8, "page_fmt": "{url}&page={n}",
     "home": "https://institutpasteur-recrute.talent-soft.com/", "institution": "Institut Pasteur"},
    {"id": "fr_pasteur_research", "name": "Institut Pasteur – offres des unités de recherche (research.pasteur.fr)", "type": "html_list",
     "url": "https://research.pasteur.fr/en/jobs/", "link": r"/en/job/", "home": "https://research.pasteur.fr/en/jobs/",
     "institution": "Institut Pasteur"},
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
     "urls": ["https://www.nature.com/naturecareers/jobs/france/immunology", "https://www.nature.com/naturecareers/jobs/france/postdoctoral"],
     "link": r"/naturecareers/job/\d+", "prefilter": False, "home": "https://www.nature.com/naturecareers/jobs/france/"},
    {"id": "fr_jobsacuk", "name": "jobs.ac.uk – France", "type": "html_list",
     "urls": [f"https://www.jobs.ac.uk/search/?keywords={quote_plus(t)}&location=France" for t in JOBSACUK_TERMS],
     "link": r"^/job/[A-Z]{3}\d+", "home": "https://www.jobs.ac.uk/search/?keywords=postdoctoral+immunology&location=France"},
    {"id": "fr_francetravail", "name": "France Travail", "type": "html_list",
     "urls": [f"https://candidat.francetravail.fr/offres/recherche?motsCles={quote_plus(t)}" for t in FT_TERMS],
     "link": r"/offres/recherche/detail/\w+$", "prefilter": False, "home": "https://candidat.francetravail.fr/offres/recherche"},
    {"id": "fr_sanofi", "name": "Sanofi – Careers (Workday)", "type": "workday", "tenant": "sanofi", "wd": "wd3",
     "site": "SanofiCareers", "queries": ["Postdoctoral", "Postdoc", "Post-doctorant"], "home": "https://www.sanofi.com/fr/carrieres",
     "institution": "Sanofi", "country_filter": "France"},
]

SOURCES_NOT_COLLECTED_FR: list[dict] = [
    {"id": "euraxess_fr", "name": "EURAXESS France", "home": "https://euraxess.ec.europa.eu/jobs/search?keywords=postdoc%20immunology&f%5B0%5D=job_country%3A783",
     "reason": "HTTP 403 pour les clients automatisés ; non contourné. Exploitée par recherche web ciblée : chaque offre retenue est re-vérifiée sur la page officielle.",
     "advice": "Consulter manuellement (mots-clés « postdoc immunology », pays France) ; alerte e-mail disponible."},
    {"id": "abg", "name": "ABG – Association Bernard Gregory (offres pour docteurs)", "home": "https://emploi.abg.asso.fr/fr/candidatOffres",
     "reason": "Résultats de recherche chargés en JavaScript, absents du HTML ; pas d'API publique.",
     "advice": "Source majeure pour les postdocs en France : consulter manuellement (type « Emploi », mot-clé immunologie) ; alerte e-mail possible."},
    {"id": "academicpositions_fr", "name": "Academic Positions (France)", "home": "https://academicpositions.com/find-jobs/immunology/france/postdoc",
     "reason": "Protection anti-bot Cloudflare ; non contourné. Exploitée par recherche web ciblée.", "advice": "Consulter manuellement ; alerte e-mail."},
    {"id": "linkedin_fr", "name": "LinkedIn Jobs (France)", "home": "https://www.linkedin.com/jobs/search/?keywords=postdoctoral%20immunology&location=France",
     "reason": "Conditions d'utilisation interdisant la collecte automatisée.", "advice": "Créer une alerte LinkedIn « Postdoctoral immunology – France »."},
    {"id": "indeed_fr", "name": "Indeed France", "home": "https://fr.indeed.com/q-post-doctorant-immunologie-emplois.html",
     "reason": "HTTP 403 pour les clients automatisés.", "advice": "Consulter manuellement."},
    {"id": "crcl", "name": "CRCL Lyon (Centre de recherche en cancérologie)", "home": "https://www.crcl.fr/",
     "reason": "HTTP 403 pour les clients automatisés.", "advice": "Consulter manuellement (immuno-oncologie)."},
    {"id": "ciri", "name": "CIRI Lyon (Centre international de recherche en infectiologie)", "home": "https://ciri.ens-lyon.fr/",
     "reason": "Pas de page d'offres structurée ; offres relayées par le CNRS, l'Inserm et la SFI (surveillés).", "advice": "Consulter manuellement."},
    {"id": "curie", "name": "Institut Curie – carrières", "home": "https://institut-curie.org/carrieres",
     "reason": "Portail carrière dynamique (JavaScript) sans API publique.", "advice": "Consulter manuellement (immunologie tumorale)."},
    {"id": "ircm", "name": "IRCM Montpellier", "home": "https://www.ircm.fr/",
     "reason": "Serveur fermant la connexion aux clients automatisés.", "advice": "Consulter manuellement."},
    {"id": "industrie_fr", "name": "Servier, bioMérieux, Pierre Fabre, Innate Pharma, Transgene, Ipsen", "home": "https://www.innate-pharma.com/careers",
     "reason": "Portails carrière dynamiques sans API publique identifiée.",
     "advice": "Consulter manuellement (postes « Scientist » / « Post-doctoral fellow » en immuno-oncologie)."},
]
