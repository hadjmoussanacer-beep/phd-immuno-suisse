"""Tests unitaires du collecteur (extraction, classification, score, déduplication). Lancement : .venv\\Scripts\\python -m pytest -q"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from collector.classify import immuno_relevance, listing_candidate, locate, normalize_institution, postdoc_status  # noqa: E402
from collector.extract import (extract_contacts, extract_deadline, extract_duration, extract_funding,  # noqa: E402
                               extract_languages, extract_salary, extract_start, find_dates, name_for_email)
from collector.pipeline import norm_title  # noqa: E402
from collector.score import compute  # noqa: E402


# ---------- périmètre : emplois POSTDOCTORAUX uniquement
JOB = "We offer a fixed-term contract (2 years), salary according to university scales. PhD in immunology required."


def test_postdoc_accepted():
    for t in ["Postdoctoral Researcher - Experimental immunology (80-100%)", "Postdoctoral Fellow in T cell biology",
              "Postdoctoral Scientist, Tumor Immunology", "Postdoctoral Research Associate in Immunology",
              "Postdoctoral Research Position in Autoimmunity", "Postdoc in Immunology", "Post-doctorant(e) en immunologie (H/F)",
              "Chercheur postdoctoral en immunologie (H/F)", "Chercheur contractuel en immunologie (H/F)"]:
        assert postdoc_status(t, JOB)[0] == "postdoc", t
        assert listing_candidate(t), t


def test_phd_and_non_jobs_rejected():
    for t in ["PhD Student in Immunology", "PhD Candidate Position in Immunology (100%)", "PhD Position in T cell biology",
              "Doctoral Student - Immunology", "Doctoral Candidate in Infection Biology", "Doctorant H/F en immunologie",
              "Doktorandin / Doktorand Immunologie", "Contrat doctoral – lymphocytes T", "Thèse CIFRE immunothérapie",
              "Offre de thèse : inflammation", "Stage M2 immunologie", "Master thesis in immunology",
              "Biostatistics PhD Summer Internship", "Summer school in immunology", "Bourse postdoctorale de la Fondation X",
              "Postdoctoral Fellowship Program – call for applications 2027", "Professor of Immunology",
              "Laboratory technician immunology", "Senior Scientist Immunology"]:
        assert postdoc_status(t, JOB)[0] == "rejet", t


def test_phd_required_is_favourable():
    # « PhD required » dans une offre d'emploi est un critère favorable, jamais un motif de rejet
    assert postdoc_status("Research Scientist, Immunology (PhD required)", JOB)[0] == "scientifique"
    assert postdoc_status("Research Scientist Immunology", "Fixed-term position. PhD in immunology required. Postdoctoral experience is a plus.")[0] == "postdoc"
    assert postdoc_status("Scientist Immunology", "Bachelor or Master degree in biology. Permanent position.")[0] == "rejet"


def test_ambiguous_to_verify():
    assert postdoc_status("PhD/Postdoc position in T cells", JOB)[0] == "a_verifier"
    assert postdoc_status("Wissenschaftliche:r Mitarbeiter:in (Doktorand:in oder Postdoc) Immunologie", JOB)[0] == "a_verifier"
    # absence de salaire / durée : pas un motif suffisant pour écarter ou déclasser un vrai postdoc
    assert postdoc_status("Postdoc in immunology", "The lab studies T cells. Contact the PI.")[0] == "postdoc"
    assert postdoc_status("Postdoc in immunology", "Candidates must apply for their own funding (MSCA). " + JOB)[0] == "a_verifier"
    assert postdoc_status("Research Scientist Immunology", "PhD in immunology and 5 years of industry experience. " + JOB)[0] == "a_verifier"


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
    assert fund["label"] == "Rémunération et conditions contractuelles"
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
    assert pdf_title("Supported by IRB\nPostdoctoral Position in T-Cell Specificity and\nAutoimmunity\nThe lab ...") == "Postdoctoral Position in T-Cell Specificity and Autoimmunity"
    cs = dedupe_contacts([{"name": "Prof. Samuel Nobs", "email": None}, {"name": "Samuel Philip Nobs", "email": "samuel.nobs@irb.usi.ch"}])
    assert [c["email"] for c in cs] == ["samuel.nobs@irb.usi.ch"]


def test_france_detection_geo_fields():
    from collector.classify import immuno_relevance
    from collector.geo_fr import locate_fr, normalize_institution_fr
    from collector.extract import extract_fr_fields, extract_salary
    assert postdoc_status("Post-doctorant(e) en immunologie (h/f)", "CDD de 24 mois, rémunération selon grille.")[0] == "postdoc"
    assert postdoc_status("Doctorant H/F en immunologie", "CDD")[0] == "rejet"
    assert immuno_relevance("Post-doctorant – lymphocytes T", "réponse immunitaire")["relevant"]
    g = locate_fr("Villejuif")
    assert g["region"] == "Île-de-France" and g["dept_code"] == "94"
    assert "CIML" in normalize_institution_fr("Equipe du CIML, Marseille")[0]
    f = extract_fr_fields("Direction de thèse : Pr. Hélène Dumortier. ED 414. Thèse CIFRE avec Sanofi.")
    assert f["thesis_director"] == "Pr. Hélène Dumortier" and "Thèse CIFRE" in f["funding_types"]
    assert extract_fr_fields("le texte souligné direction de thèse souligné et les").get("thesis_director") is None
    s = extract_salary("Rémunération : 2 200 € brut par mois", "EUR")
    assert s and s["monthly_min"] == 2200 and s["currency"] == "EUR"


def test_purge_and_categories(tmp_path):
    """Les offres de doctorat déjà enregistrées sont purgées ; une offre ambiguë n'est jamais « vérifiée »."""
    import json
    import sqlite3
    from collector import pipeline
    from collector.export import category
    con = sqlite3.connect(tmp_path / "t.sqlite")
    con.row_factory = sqlite3.Row
    con.executescript(pipeline.SCHEMA)
    for i, t in enumerate(["PhD Candidate Position in Immunology", "IMCBio International PhD Program"]):
        con.execute("INSERT INTO offers(id,dkey,status,data,content_hash,first_seen,last_seen,last_verified,last_changed) VALUES(?,?,?,?,?,?,?,?,?)",
                    (f"x{i}", "", "active", json.dumps({"title": t}), "", "2026-11-01", "2026-11-01", "2026-11-01T00:00:00+00:00", "2026-11-01"))
    con.execute("INSERT INTO rejected(url,title,reason,source_id,ts) VALUES('u','Postdoc X','intitulé de postdoc','s','2026-11-30')")
    assert pipeline.purge_out_of_scope(con) == 2
    assert con.execute("SELECT COUNT(*) FROM offers").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM purged").fetchone()[0] == 2
    assert con.execute("SELECT COUNT(*) FROM rejected").fetchone()[0] == 0  # les postdocs autrefois rejetés seront réexaminés
    assert pipeline.purge_out_of_scope(con) == 0
    td = dt.date.today()
    assert category({"job_level": "postdoc", "review_reasons": []}, "active", td) == "ouverte"
    assert category({"job_level": "à vérifier", "review_reasons": ["x"]}, "uncertain", td) == "a_verifier"
    assert category({"job_level": "postdoc", "review_reasons": ["lien"]}, "active", td) == "a_verifier"
    assert category({"job_level": "postdoc"}, "expired", td) == "archivee"
    assert category({"job_level": "scientifique", "review_reasons": []}, "active", td) == "scientifique"
    assert category({"job_level": "scientifique", "review_reasons": ["x"]}, "uncertain", td) == "a_verifier"
