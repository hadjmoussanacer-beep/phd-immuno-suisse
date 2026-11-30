"""Tests de bout en bout du site Postdoc Immuno Europe (Playwright, Chromium) : ordinateur, mobile, tablette.

Vérifie la séparation stricte Suisse / France, le sélecteur de pays, les catégories, les filtres géographiques adaptés,
les champs français, la devise, les anciens liens, la PWA hors connexion et l'absence d'erreur JavaScript.
Usage : .venv\\Scripts\\python tests\\e2e_site.py [--url http://localhost:8787/] [--online]
Captures : docs/captures/"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "captures"
SHOTS.mkdir(parents=True, exist_ok=True)
results: list[tuple[str, bool, str]] = []


def check(name, fn):
    try:
        fn()
        results.append((name, True, ""))
        print(f"  OK    {name}", flush=True)
    except Exception as e:  # noqa: BLE001
        results.append((name, False, str(e)[:400]))
        print(f"  ÉCHEC {name} : {str(e)[:300]}", flush=True)


def load(url, path):
    with urllib.request.urlopen(url + path) as r:
        return json.loads(r.read().decode("utf-8"))


def run(url: str, online: bool):
    data = {cc: {"offers": load(url, f"data/{cc}/offers.json"), "labs": load(url, f"data/{cc}/labs.json")} for cc in ("ch", "fr")}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="fr-CH")
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "tile.openstreetmap" not in m.text and "favicon" not in m.text else None)
        print("Ordinateur (1440×900)")

        def home():
            page.goto(url + "#/")
            expect(page.get_by_role("heading", name="Trouver un emploi postdoctoral en immunologie")).to_be_visible()
            expect(page.get_by_text("Emplois postdoctoraux en immunologie en Suisse")).to_be_visible()
            expect(page.get_by_text("Emplois postdoctoraux en immunologie en France")).to_be_visible()
            # aucune mention d'une plateforme de doctorat
            body = page.locator("body").inner_text()
            for bad in ("Trouver un doctorat", "Doctorats en immunologie", "Programmes doctoraux", "Thèses CIFRE"):
                assert bad not in body, f"texte « {bad} » encore présent"
            page.wait_for_timeout(500)
            page.screenshot(path=str(SHOTS / "01_accueil_pays.png"), full_page=True)
        check("Accueil : choix entre deux espaces pays", home)

        def search_both():
            page.get_by_label("Recherche dans les deux pays").fill("immun")
            expect(page.get_by_text("Suisse ·", exact=False).first).to_be_visible()
            expect(page.get_by_text("France ·", exact=False).first).to_be_visible()
        check("Recherche simultanée, résultats séparés par pays", search_both)

        for cc, name, accent in (("ch", "Suisse", "rgb(213, 43, 30)"), ("fr", "France", "rgb(0, 85, 164)")):
            offers = data[cc]["offers"]
            opened = [o for o in offers if o.get("category", "ouverte") == "ouverte"]

            def dash(cc=cc, name=name, accent=accent):
                page.goto(url + f"#/{cc}")
                expect(page.get_by_role("heading", name=f"Emplois postdoctoraux en immunologie en {name}")).to_be_visible()
                border = page.locator("header").evaluate("e => getComputedStyle(e).borderTopColor")
                assert border == accent, f"accent {border} ≠ {accent}"
                page.wait_for_timeout(400)
                page.screenshot(path=str(SHOTS / f"02_{cc}_tableau_de_bord.png"), full_page=True)
            check(f"[{cc}] Tableau de bord dédié + couleur d'accent", dash)

            def catalogue(cc=cc, opened=opened):
                page.goto(url + f"#/{cc}/offres")
                page.wait_for_timeout(800)
                n = page.locator("main article").count()
                assert n == len(opened), f"{n} cartes pour {len(opened)} emplois vérifiés"
                for o in opened:
                    assert o.get("job_level") == "postdoc" and not o.get("review_reasons"), f"offre non vérifiée publiée : {o['title']}"
                    t = o["title"].lower()
                    assert not re.search(r"phd (student|candidate|position)|(?<![a-z-])doctorant|(?<![a-z-])doctoral (student|candidate)|contrat doctoral", t), f"doctorat publié : {o['title']}"
                other = "fr" if cc == "ch" else "ch"
                assert page.locator(f"main a[href^='#/{other}/offre/']").count() == 0, "offre de l'autre pays affichée"
                page.get_by_role("tab", name="Emplois scientifiques").click()
                page.wait_for_timeout(300)
                sci = [o for o in data[cc]["offers"] if o.get("category") == "scientifique"]
                assert page.locator("main article").count() == len(sci), "onglet « Emplois scientifiques » incohérent"
                for o in sci:
                    assert o.get("job_level") == "scientifique" and not o.get("review_reasons"), f"emploi scientifique non vérifié : {o['title']}"
                for k in ("À vérifier", "Archives"):
                    page.get_by_role("tab", name=k).click()
                page.get_by_role("tab", name="Emplois vérifiés").click()
                page.get_by_role("button", name="Filtres").click()
                expect(page.get_by_text("Région" if cc == "fr" else "Canton", exact=True)).to_be_visible()
                expect(page.get_by_text("Type de contrat", exact=True)).to_be_visible()
                assert page.get_by_text("Thèses CIFRE").count() == 0 and page.get_by_text("Doctorat financé").count() == 0
                if cc == "fr":
                    expect(page.get_by_text("Département", exact=True)).to_be_visible()
                page.screenshot(path=str(SHOTS / f"03_{cc}_catalogue.png"), full_page=True)
            check(f"[{cc}] Catalogue séparé, catégories, filtres géographiques adaptés", catalogue)

            def detail(cc=cc, offers=offers):
                o = max(offers, key=lambda x: x["score"]["total"])
                page.goto(url + f"#/{cc}/offre/{o['id']}")
                expect(page.get_by_text("Informations clés")).to_be_visible()
                for k in ("Durée du contrat", "Niveau du poste", "Lien pour candidater", "Dernière vérification", "Date limite de candidature", "Prise de poste"):
                    expect(page.get_by_text(k, exact=True)).to_be_visible()
                assert page.get_by_text("École doctorale").count() == 0 and page.get_by_text("Directeur·rice de thèse").count() == 0
                if cc == "fr":
                    expect(page.get_by_text("Ville, département, région")).to_be_visible()
                else:
                    expect(page.get_by_text("Ville et canton")).to_be_visible()
                sal = [x for x in offers if x.get("salary")]
                if sal:
                    page.goto(url + f"#/{cc}/offre/{sal[0]['id']}")
                    expect(page.get_by_text("€" if cc == "fr" else "CHF", exact=False).first).to_be_visible()
                page.screenshot(path=str(SHOTS / f"04_{cc}_fiche.png"), full_page=True)
            check(f"[{cc}] Fiche détaillée (champs propres au pays, devise)", detail)

            def labs(cc=cc):
                page.goto(url + f"#/{cc}/laboratoires")
                page.wait_for_selector(f"a[href^='#/{cc}/laboratoire/']")
                assert page.locator(f"a[href^='#/{cc}/laboratoire/']").count() == len(data[cc]["labs"])
                page.locator(f"a[href^='#/{cc}/laboratoire/']").first.click()
                expect(page.get_by_text("Contacts professionnels publiés")).to_be_visible()
            check(f"[{cc}] Annuaire des laboratoires du pays", labs)

            def carte(cc=cc):
                page.goto(url + f"#/{cc}/carte")
                page.wait_for_selector(".leaflet-marker-icon", timeout=40000)
                page.wait_for_timeout(1200)
                page.screenshot(path=str(SHOTS / f"05_{cc}_carte.png"))
            check(f"[{cc}] Carte interactive centrée sur le pays", carte)

            def autres(cc=cc):
                for sub, txt in (("nouveautes", "Nouveautés"), ("statistiques", "Statistiques"), ("sources", "Sources & collecte"), ("candidatures", "Mes candidatures")):
                    page.goto(url + f"#/{cc}/{sub}")
                    expect(page.get_by_role("heading", name=txt, exact=False).first).to_be_visible()
            check(f"[{cc}] Nouveautés, statistiques, sources, candidatures", autres)

        def isolation():
            fr = [o for o in data["fr"]["offers"] if o.get("category") == "ouverte"][0]
            page.goto(url + f"#/fr/offre/{fr['id']}")
            page.get_by_role("button", name="Ajouter aux favoris").first.click()
            page.get_by_placeholder("Points forts du projet").fill("Note France e2e")
            page.goto(url + "#/fr/candidatures")
            expect(page.get_by_text("Note France e2e")).to_be_visible()
            page.goto(url + "#/ch/candidatures")
            page.wait_for_timeout(600)
            assert page.get_by_text("Note France e2e").count() == 0, "candidature française visible côté Suisse"
        check("Suivi des candidatures séparé par pays", isolation)

        def switcher():
            page.goto(url + "#/ch/offres")
            page.get_by_role("tab", name="France").first.click()
            page.wait_for_url("**#/fr/offres")
            page.goto(url + "#/")
            page.wait_for_timeout(500)
            try:
                expect(page.get_by_text("Reprendre dans l'espace France")).to_be_visible()
            except Exception:
                page.screenshot(path=str(SHOTS / "echec_reprendre.png"))
                raise AssertionError(f"url={page.url} last={page.evaluate('localStorage.getItem(\"phdimmuno.lastCountry.v1\")')} "
                                     f"texte={[t for t in page.locator('main').inner_text().split(chr(10)) if 'Reprendre' in t or 'Trouver' in t]}")
        check("Sélecteur de pays (garde la page) + mémorisation du dernier pays", switcher)

        def legacy():
            page.goto(url + "#/offres")
            page.wait_for_url("**#/ch/offres", timeout=10000)
        check("Anciens liens redirigés vers l'espace Suisse", legacy)

        def email():
            withmail = [o for cc in ("ch", "fr") for o in data[cc]["offers"] if any(c.get("email") for c in o["contacts"])]
            o = withmail[0]
            page.goto(url + f"#/{o['country']}/offre/{o['id']}")
            page.get_by_role("button", name="Préparer un e-mail").first.click()
            dlg = page.get_by_role("dialog")
            for lang in ("EN", "DE", "FR"):
                dlg.get_by_role("button", name=lang, exact=True).click()
            assert dlg.get_by_role("link", name="Ouvrir dans ma messagerie").get_attribute("href").startswith("mailto:")
            dlg.get_by_label("Fermer").click()
        check("Assistant e-mail FR/EN/DE (aucun envoi automatique)", email)

        def settings():
            page.goto(url + "#/parametres")
            expect(page.get_by_text("Alertes par pays")).to_be_visible()
            expect(page.get_by_text("Alertes France")).to_be_visible()
        check("Paramètres d'alerte par pays", settings)

        if not online:
            check("API locale /api/status", lambda: page.request.get(url + "api/status").json())

        def offline():
            page.goto(url + "#/fr/offres")
            page.wait_for_timeout(1500)
            page.reload()
            page.wait_for_timeout(800)
            ctx.set_offline(True)
            page.reload()
            page.wait_for_selector("main article", timeout=10000)
            ctx.set_offline(False)
        check("Mode hors connexion (PWA)", offline)
        check("Aucune erreur JavaScript (ordinateur)", lambda: (_ for _ in ()).throw(AssertionError("; ".join(errors[:5]))) if errors else None)
        ctx.close()

        print("Mobile (iPhone 13)")
        m = b.new_context(**p.devices["iPhone 13"], locale="fr-CH")
        mp = m.new_page()
        merr: list[str] = []
        mp.on("pageerror", lambda e: merr.append(str(e)))

        def mobile():
            mp.goto(url + "#/")
            mp.wait_for_timeout(600)
            mp.screenshot(path=str(SHOTS / "10_mobile_accueil.png"), full_page=True)
            mp.get_by_text("Entrer dans l'espace France").click()
            nav = mp.get_by_label("Navigation mobile")
            expect(nav).to_be_visible()
            nav.get_by_text("Emplois").click()
            mp.wait_for_timeout(800)
            mp.screenshot(path=str(SHOTS / "11_mobile_fr_catalogue.png"))
            mp.locator("main article a[href*='/offre/']").first.click()
            expect(mp.get_by_text("Informations clés")).to_be_visible()
            mp.screenshot(path=str(SHOTS / "12_mobile_fr_fiche.png"))
            for path in ("#/fr", "#/fr/offres", "#/ch/offres", "#/ch/laboratoires", "#/fr/statistiques"):
                mp.goto(url + path)
                mp.wait_for_timeout(700)
                w = mp.evaluate("document.documentElement.scrollWidth")
                assert w <= 392, f"débordement horizontal sur {path} ({w}px)"
        check("Mobile : accueil, espace France, catalogue, fiche, pas de débordement", mobile)
        check("Aucune erreur JavaScript (mobile)", lambda: (_ for _ in ()).throw(AssertionError("; ".join(merr[:5]))) if merr else None)
        m.close()

        t = b.new_context(**p.devices["iPad (gen 7)"], locale="fr-CH")
        tp = t.new_page()

        def tablet():
            tp.goto(url + "#/ch/offres")
            tp.wait_for_load_state("networkidle")
            tp.wait_for_selector("main article", timeout=60000)
            tp.screenshot(path=str(SHOTS / "13_tablette_ch_catalogue.png"))
        check("Tablette (iPad)", tablet)
        b.close()
    ok = sum(1 for r in results if r[1])
    (ROOT / "docs" / ("resultats_tests_e2e_en_ligne.json" if online else "resultats_tests_e2e.json")).write_text(
        json.dumps([{"test": n, "ok": o, "detail": d} for n, o, d in results], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{ok}/{len(results)} tests réussis — captures : {SHOTS}")
    return ok == len(results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8787/")
    ap.add_argument("--online", action="store_true")
    a = ap.parse_args()
    sys.exit(0 if run(a.url if a.url.endswith("/") else a.url + "/", a.online) else 1)
