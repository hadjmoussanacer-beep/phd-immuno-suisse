"""Tests unitaires du collecteur (extraction, classification, score, déduplication). Lancement : .venv\\Scripts\\python -m pytest -q"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from collector.classify import immuno_relevance, locate, normalize_institution, phd_status  # noqa: E402
from collector.extract import (extract_contacts, extract_deadline, extract_duration, extract_funding,  # noqa: E402
                               extract_languages, extract_salary, extract_start, find_dates, name_for_email)
from collector.pipeline import norm_title  # noqa: E402
from collector.score import compute  # noqa: E402


# ---------- doctorat / postdoc
def test_phd_vs_postdoc():
    assert phd_status("PhD Candidate Position in Immunology (100%)")[0]
    assert phd_status("Doctoral Position in T cell biology")[0]
    assert phd_status("Doktorandin / Doktorand Immunologie")[0]
    assert phd_status("Poste de doctorant·e en immunologie")[0]
    assert not phd_status("Postdoctoral position in B-cell pathobiology")[0]
    assert not phd_status("Post-Doctoral Researcher in Immunology")[0]
    assert not phd_status("Biostatistics PhD Summer Internship")[0]
    assert not phd_status("Scientist Immunology")[0]
    assert phd_status("Doctoral/Postdoctoral Position in X")[0]


# ---------- pertinence immunologie
def test_relevance():
    r = immuno_relevance("PhD position in tumor immunology", "T cells, cytokines, checkpoint immunotherapy")
    assert r["relevant"] and r["points"] >= 30
    assert "Immuno-oncologie / immunologie tumorale" in r["domains"]
    r = immuno_relevance("PhD position in Isotope Geochemistry", "mass spectrometry of rocks")
    assert not r["relevant"]
    r = immuno_relevance("PhD Position: Fate of Antimicrobial Resistance in European Rivers", "bacteria in rivers, genes")
    assert not r["relevant"]


# ---------- dates
def test_dates_multilingual():
    assert find_dates("Deadline: 20th of January 2027")[0][1] == dt.date(2027, 1, 20)
    assert find_dates("Bewerbungsfrist: 15.12.2026")[0][1] == dt.date(2026, 12, 15)
    assert find_dates("délai : 1er mars 2027")[0][1] == dt.date(2027, 3, 1)
    assert find_dates("Job Start01.02.2027")[0][1] == dt.date(2027, 2, 1)
    assert extract_deadline("Application deadline: 31 January 2027. Start: 1 March 2027")[0] == "2027-01-31"
    assert extract_deadline("Applications will be reviewed until the position is filled.")[0] is None
    assert "pourvu" in extract_deadline("Open until filled")[1]
    assert extract_start("Starting date: 1 September 2027 or by agreement") == "2027-09-01"


def test_salary_duration_funding_languages():
    s = extract_salary("The salary is CHF 48'216 – 51'291 per year according to SNSF rates.")
    assert s and s["annual_min"] == 48216 and s["annual_max"] == 51291 and s["monthly_computed"]
    assert extract_salary("CHF 1000 travel grant") is None
    assert extract_duration("A fully funded PhD position (4 years)") == "4 ans"
    assert extract_duration("Duration4 years") == "4 ans"
    assert extract_funding("Funding has been secured from the Swiss National Science Foundation")[0] is True
    assert extract_funding("Nothing about money")[0] is None
    assert extract_languages("Fluency in English is required; German is an asset (good knowledge).") == ["Anglais", "Allemand"]


# ---------- contacts : uniquement ce qui figure sur la page
def test_contacts_only_from_page():
    text = "For questions please contact Prof. Roger Geiger (roger.geiger@irb.usi.ch). HR: jobs@irb.usi.ch"
    cs = extract_contacts(None, text, "https://example.org/job", "2026-11-28T00:00:00+00:00")
    emails = {c["email"] for c in cs}
    assert emails == {"roger.geiger@irb.usi.ch", "jobs@irb.usi.ch"}
    g = [c for c in cs if c["email"].startswith("roger")][0]
    assert g["name"] == "Roger Geiger" and g["verified"] and g["source_url"] == "https://example.org/job"
    assert "recrutement" in [c for c in cs if c["email"].startswith("jobs")][0]["role"]
    # aucune adresse inventée si la page n'en contient pas
    assert extract_contacts(None, "Apply via our portal.", "u", "t") == []


def test_name_with_accents_keeps_offsets():
    assert name_for_email("katja.baerenfaller@siaf.uzh.ch", "Contact: Katja Bärenfaller, katja.baerenfaller@siaf.uzh.ch") in (None, "Katja Bärenfaller")
    assert name_for_email("elena.barletta@x.ch", "Dr. Müller and Elena Barletta (elena.barletta@x.ch)") == "Elena Barletta"


# ---------- géographie
def test_geo():
    g = locate("Davos Wolfgang")
    assert g["canton"] == "GR"
    assert locate("Lausanne")["canton_name"] == "Vaud"
    assert normalize_institution("Institute for Research in Biomedicine, Bellinzona")[0].startswith("Institute for Research in Biomedicine")
    assert normalize_institution("ETH Zürich, D-BIOL")[0] == "ETH Zurich"


# ---------- doublons
def test_dedup_key():
    assert norm_title("PhD Position in Immunology (100%)") == norm_title("PhD position in immunology")


# ---------- score
def test_score_missing_vs_unfavorable():
    base = {"relevance": {"points": 36, "title_hit": True, "terms": ["immunolog"]}, "funded": None, "salary": None,
            "duration": None, "contract_type": None, "date_published": dt.date.today().isoformat(), "contacts": [],
            "first_seen": dt.date.today().isoformat()}
    s = compute(base)
    assert s["total"] <= 100
    fund = [c for c in s["criteria"] if c["key"] == "funding"][0]
    assert fund["points"] == 0 and all(d["kind"] == "missing" for d in fund["details"])
    expired = dict(base, deadline=(dt.date.today() - dt.timedelta(days=3)).isoformat())
    fresh = [c for c in compute(expired)["criteria"] if c["key"] == "fresh"][0]
    assert fresh["points"] == 0 and fresh["details"][0]["kind"] == "unfavorable"
    unfunded = dict(base, funded=False)
    f2 = [c for c in compute(unfunded)["criteria"] if c["key"] == "funding"][0]
    assert any(d["kind"] == "unfavorable" for d in f2["details"])
    full = dict(base, funded=True, salary={"annual_min": 50000}, duration="4 ans",
                contacts=[{"verified": True, "name": "A B", "email": "a@b.ch", "role": "PI"}])
    assert compute(full)["total"] > s["total"]


def test_pdf_title_and_contact_dedupe():
    from collector.pipeline import dedupe_contacts, pdf_title
    assert pdf_title("Supported by IRB\nPhD Position in T-Cell Specificity and\nAutoimmunity\nThe lab ...") == "PhD Position in T-Cell Specificity and Autoimmunity"
    cs = dedupe_contacts([{"name": "Prof. Samuel Nobs", "email": None}, {"name": "Samuel Philip Nobs", "email": "samuel.nobs@irb.usi.ch"}])
    assert [c["email"] for c in cs] == ["samuel.nobs@irb.usi.ch"]


def test_france_detection_geo_fields():
    from collector.classify import phd_status, immuno_relevance
    from collector.geo_fr import locate_fr, normalize_institution_fr
    from collector.extract import extract_fr_fields, extract_salary
    assert phd_status("Doctorant H/F en immunologie")[0]
    assert phd_status("Thèse CIFRE immunothérapie")[0]
    assert not phd_status("Post-doctorant(e) en immunologie (h/f)")[0]
    assert not phd_status("Stage M2 immunologie")[0]
    assert immuno_relevance("Contrat doctoral – lymphocytes T", "réponse immunitaire")["relevant"]
    g = locate_fr("Villejuif")
    assert g["region"] == "Île-de-France" and g["dept_code"] == "94"
    assert "CIML" in normalize_institution_fr("Equipe du CIML, Marseille")[0]
    f = extract_fr_fields("Direction de thèse : Pr. Hélène Dumortier. ED 414. Thèse CIFRE avec Sanofi.")
    assert f["thesis_director"] == "Pr. Hélène Dumortier" and "Thèse CIFRE" in f["funding_types"]
    assert extract_fr_fields("le texte souligné direction de thèse souligné et les").get("thesis_director") is None
    s = extract_salary("Rémunération : 2 200 € brut par mois", "EUR")
    assert s and s["monthly_min"] == 2200 and s["currency"] == "EUR"
