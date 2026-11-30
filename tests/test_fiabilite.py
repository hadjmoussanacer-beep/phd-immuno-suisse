"""Fiabilité du moteur : doublons, décisions de revue individuelle, prudence face aux sources inaccessibles,
lien officiel privilégié."""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from collector import pipeline  # noqa: E402


def _db(tmp_path):
    con = sqlite3.connect(tmp_path / "t.sqlite")
    con.row_factory = sqlite3.Row
    con.executescript(pipeline.SCHEMA)
    return con


def _offer(con, oid, url, src="unibas", status="active", **extra):
    d = {"title": extra.pop("title", "Postdoctoral Researcher in T cell immunology"), "url": url, "institution": "X",
         "job_level": "postdoc", "sources": [src], "primary_source": src, "canton": "BS", "city": "Bâle"} | extra
    con.execute("INSERT INTO offers(id,dkey,status,data,content_hash,first_seen,last_seen,last_verified,last_changed) "
                "VALUES(?,?,?,?,?,?,?,?,?)", (oid, "", status, json.dumps(d), "", "2026-11-01", "2026-11-01",
                                              "2026-11-01T00:00:00+00:00", "2026-11-01"))
    con.execute("INSERT INTO offer_sources(offer_id,source_id,url,first_seen,last_seen) VALUES(?,?,?,?,?)",
                (oid, src, url, "2026-11-01", "2026-11-01"))


def test_jobsch_jobup_same_vacancy_is_one_offer(tmp_path):
    con = _db(tmp_path)
    uid = "95a1e5d3-01f3-4be8-98b7-ec693dd4d9a6"
    _offer(con, "a", f"https://www.jobs.ch/en/vacancies/detail/{uid}/", src="jobsch")
    st = pipeline.Store(con)
    other = {"title": "Postdoc en analyse intégrée (h/f/d)", "url": f"https://www.jobup.ch/fr/emplois/detail/{uid}/",
             "institution": "Autre"}
    assert st.find_duplicate(other) == "a"


def test_review_decisions_exclude_and_verify(tmp_path, monkeypatch):
    pipeline.CTX["cc"] = "ch"
    con = _db(tmp_path)
    _offer(con, "ex", "https://example.org/hors-immuno")
    _offer(con, "ok", "https://example.org/pasteur", review_reasons=["x"], status="uncertain")
    decisions = {
        "https://example.org/hors-immuno": {"decision": "exclure", "reason": "hors immunologie", "reviewed": "2026-11-30"},
        "https://example.org/pasteur": {"decision": "verifie", "job_level": "postdoc", "reason": "postdoc vérifié",
                                         "reviewed": "2026-11-30", "fields": {"deadline": "2027-01-31"}},
    }
    st = pipeline.Store(con)
    assert pipeline.apply_decision(con, st, "ex", decisions) is False
    assert "ex" not in st.offers
    assert con.execute("SELECT reason FROM purged WHERE id='ex'").fetchone()[0].startswith("Revue individuelle")
    assert pipeline.apply_decision(con, st, "ok", decisions) is True
    obj = st.offers["ok"]["obj"]
    assert obj["job_level"] == "postdoc" and obj["review_reasons"] == [] and obj["deadline"] == "2027-01-31"
    assert st.offers["ok"]["status"] == "active"


class _DownHttp:
    """Source / site temporairement inaccessible : exception réseau ou HTTP 429."""

    def __init__(self, code=None):
        self.code = code

    def get(self, url, **kw):
        if self.code is None:
            raise ConnectionError("réseau indisponible")

        class R:
            status_code = self.code
            url = ""
            text = ""
        return R()


def test_offer_not_removed_when_source_temporarily_down(tmp_path):
    pipeline.CTX["cc"] = "ch"
    for http in (_DownHttp(None), _DownHttp(429), _DownHttp(503), _DownHttp(403)):
        con = _db(tmp_path / str(http.code)) if (tmp_path / str(http.code)).mkdir() is None else None
        _offer(con, "a", "https://jobs.unibas.ch/offene-stellen/x")
        st = pipeline.Store(con)
        # la source « unibas » n'a rien renvoyé lors de ce passage (healthy vide) et la page ne répond pas
        pipeline.reverify(http, con, st, set(), 1, pipeline.now_iso(), healthy=set())
        assert "a" in st.offers and st.offers["a"]["status"] in ("active", "uncertain"), http.code
        assert st.offers["a"]["status"] != "archived"


def test_aggregator_detection():
    assert pipeline.is_aggregator_url("https://www.myscience.ch/jobs/id70206-postdoc")
    assert pipeline.is_aggregator_url("https://choisirleservicepublic.gouv.fr/offre-emploi/x/")
    assert not pipeline.is_aggregator_url("https://careers.epfl.ch/job/Lausanne-Postdoc/1165146555/")
    assert not pipeline.is_aggregator_url("https://emploi.cnrs.fr/Offres/CDD/UMR9002-SOFKOS-065/Default.aspx")


def test_review_decisions_file_is_consistent():
    """Chaque décision de revue est complète, datée et motivée ; aucune ne publie un doctorat."""
    from collector.classify import is_phd_offer
    data = json.loads((ROOT / "collector" / "review_decisions.json").read_text(encoding="utf-8"))
    for e in data:
        assert e["decision"] in ("exclure", "verifie") and e["reason"] and e["reviewed"] and e["urls"], e
        assert e["country"] in ("ch", "fr")
        if e["decision"] == "verifie":
            assert e["job_level"] in ("postdoc", "scientifique")
            assert not is_phd_offer(e["title"]), e["title"]
