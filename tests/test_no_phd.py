"""Garde-fous permanents : AUCUNE offre de doctorat ne doit jamais apparaître sur le site.

Ces tests tournent à chaque collecte (GitHub Actions, avant la compilation et le déploiement du site) : si une offre de
doctorat se glissait dans les données exportées, le déploiement serait bloqué.

Ils utilisent volontairement une liste de motifs INDÉPENDANTE du classifieur (collector/classify.py), afin qu'une
régression du classifieur ne puisse pas se « valider elle-même »."""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from collector.classify import is_phd_offer, listing_candidate, postdoc_status, publishable  # noqa: E402

JOB = "We offer a competitive salary, full-time employment. PhD in immunology required."

# motifs indépendants : intitulés de postes consistant à PRÉPARER un doctorat
PHD_TITLE = re.compile(
    r"(\bph\.?\s?d\.?\s*(student|candidate|position|studentship|project|program|fellowship|scholarship|stelle)|"
    r"doctoral (student|candidate|researcher|position|program|school|fellow)|(?<![a-z-])doctorante?s?\b|"
    r"(?<!post)(?<!post-)doktorand|doktoratsstelle|promotionsstelle|dottorand|contrat doctoral|\bcifre\b|"
    r"(offre|sujet|proposition) de these|these de doctorat|^these\b|\bthese (en|cifre)\b|(?<![a-z-])doctorat\b|"
    r"early[- ]stage researcher|predoc|pre-doc)",
    re.I,
)
POSTDOC_WORD = re.compile(r"post[- ]?(doc|dok)", re.I)


def _norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn")


def _is_phd_title(t: str) -> bool:
    t = _norm(t)
    return bool(PHD_TITLE.search(t)) and not POSTDOC_WORD.search(t)


PHD_TITLES = [
    # anglais
    "PhD Student in Immunology", "PhD Candidate – Tumour Immunology (100%)", "PhD position in T cell biology",
    "Fully funded PhD studentship in inflammation", "PhD project: B cell memory", "Doctoral Student – Infection Biology",
    "Doctoral Candidate in Autoimmunity", "Doctoral researcher in vaccinology", "International PhD Program in Immunology",
    "MD-PhD program 2027", "Early Stage Researcher (ESR 4) – MSCA Doctoral Network", "Predoctoral fellow immunology",
    "Graduate PhD fellowship in immunotherapy",
    # français
    "Doctorant(e) en immunologie (H/F)", "Contrat doctoral – lymphocytes T", "Thèse CIFRE en immunothérapie",
    "Offre de thèse : macrophages et inflammation", "Sujet de thèse – immunologie tumorale", "Doctorat en immunologie",
    "Thèse de doctorat en infectiologie", "Proposition de thèse ED 157",
    # allemand / italien
    "Doktorand/in Immunologie", "Doktorandin (100%) Infektionsbiologie", "Doktoratsstelle Immunologie",
    "Promotionsstelle Entzündung", "Dottorando in immunologia",
]


def test_phd_titles_never_published():
    for t in PHD_TITLES:
        verdict, why = postdoc_status(t, JOB)
        assert verdict == "rejet", (t, verdict, why)
        assert not listing_candidate(t), t
        assert not publishable({"title": t, "job_level": "postdoc"}), t
        assert _is_phd_title(t), t  # le motif indépendant reconnaît aussi ces intitulés


def test_neutral_title_preparing_a_phd_rejected():
    # intitulé neutre, mais l'annonce consiste à préparer un doctorat
    for t, txt in [
        ("Research Scientist – Immunology", "You will have the opportunity to pursue a PhD in immunology. " + JOB),
        ("Wissenschaftliche/r Mitarbeiter/in Immunologie", "Möglichkeit zur Promotion. Befristet. Gehalt nach Tarif."),
        ("Research Associate, T cells", "The successful candidate will enrol in the PhD program of the university. Salary."),
        ("Chercheur en immunologie", "Le candidat préparera une thèse dans le cadre d'un contrat de 3 ans. Salaire."),
    ]:
        assert postdoc_status(t, txt)[0] == "rejet", t


def test_postdoc_and_scientist_jobs_kept():
    assert postdoc_status("Postdoctoral Researcher in T cell immunology", JOB)[0] == "postdoc"
    assert postdoc_status("Postdoktorand/in Immunologie", "Abgeschlossene Promotion. Befristet 2 Jahre. Gehalt.")[0] == "postdoc"
    assert postdoc_status("Post-doctorant(e) en immunologie (H/F)", "CDD 24 mois, salaire selon grille. Doctorat requis.")[0] == "postdoc"
    for t, txt in [
        ("Research Scientist, Immunology", JOB + " Permanent position."),
        ("Junior Scientist Immuno-oncology (CDI)", "Titulaire d'un doctorat en immunologie. CDI, salaire attractif."),
        ("Research Fellow in Immunology", "You hold a PhD in immunology. Salary grade 7."),
        ("Chargé(e) de recherche en immunologie (CDI)", "Doctorat en immunologie exigé. Rémunération selon grille."),
        ("Wissenschaftler/in Immunologie", "Abgeschlossene Promotion in Immunologie. Unbefristete Anstellung, Gehalt."),
    ]:
        assert postdoc_status(t, txt)[0] == "scientifique", t
        assert publishable({"title": t, "job_level": "scientifique"}), t


def test_phd_required_never_a_reason_to_reject():
    assert postdoc_status("Postdoctoral Fellow (PhD required)", JOB)[0] == "postdoc"
    assert not is_phd_offer("Research Scientist (PhD required)")
    assert not is_phd_offer("Postdoctoral Researcher – PhD in immunology or equivalent")


def _exported(cc: str):
    d = ROOT / "web" / "public" / "data" / cc
    if not d.exists():
        return []
    out = []
    for name in ("offers.json", "archive.json"):
        f = d / name
        if f.exists():
            out += [(f"{cc}/{name}", o) for o in json.loads(f.read_text(encoding="utf-8"))]
    for f in sorted((d / "offers").glob("*.json")) if (d / "offers").exists() else []:
        out.append((f"{cc}/offers/{f.name}", json.loads(f.read_text(encoding="utf-8"))))
    return out


def test_exported_data_contains_no_phd_offer():
    """Contrôle des données réellement publiées (Suisse et France) : bloque le déploiement en cas de doctorat."""
    for cc in ("ch", "fr"):
        for where, o in _exported(cc):
            title = o.get("title") or ""
            assert not _is_phd_title(title), f"offre de doctorat publiée ({where}) : {title}"
            assert not _is_phd_title(o.get("title_fr") or ""), f"offre de doctorat publiée ({where}) : {o.get('title_fr')}"
            assert o.get("category") in ("ouverte", "scientifique", "a_verifier", "archivee"), (where, o.get("category"))
            assert o.get("job_level") in ("postdoc", "scientifique", "à vérifier"), (where, title, o.get("job_level"))
            assert (o.get("country") or cc) == cc, f"offre d'un autre pays dans l'espace {cc} : {title}"
            if o.get("category") == "ouverte":
                assert o.get("job_level") == "postdoc" and not o.get("review_reasons"), (where, title)
            if o.get("category") == "scientifique":
                assert o.get("job_level") == "scientifique" and not o.get("review_reasons"), (where, title)
