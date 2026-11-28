"""Tests de bout en bout du site (Playwright, Chromium) sur ordinateur ET mobile.

Prérequis : serveur lancé (python server.py) ; PLAYWRIGHT_BROWSERS_PATH pointant vers les navigateurs installés.
Usage : .venv\\Scripts\\python tests\\e2e_site.py [--url http://localhost:8787/]
Captures d'écran : docs/captures/"""
from __future__ import annotations

import argparse
import json
import sys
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
        print(f"  OK   {name}")
    except Exception as e:  # noqa: BLE001
        results.append((name, False, str(e)[:300]))
        print(f"  ÉCHEC {name} : {str(e)[:300]}")


def run(url: str):
    offers = json.loads((ROOT / "web/public/data/offers.json").read_text(encoding="utf-8"))
    active = [o for o in offers if o["status"] in ("active", "uncertain")]
    labs = json.loads((ROOT / "web/public/data/labs.json").read_text(encoding="utf-8"))
    with sync_playwright() as p:
        b = p.chromium.launch()
        # ---------------- ordinateur
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="fr-CH")
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "tile.openstreetmap" not in m.text else None)
        print("Ordinateur (1440×900)")

        def dashboard():
            page.goto(url + "#/")
            expect(page.get_by_role("heading", name="Doctorats en immunologie en Suisse")).to_be_visible()
            expect(page.get_by_text("Offres actives").first).to_be_visible()
            page.wait_for_timeout(600)
            page.screenshot(path=str(SHOTS / "01_tableau_de_bord.png"), full_page=True)
        check("Tableau de bord", dashboard)

        def catalogue():
            page.goto(url + "#/offres")
            page.wait_for_selector("a[href^='#/offre/']")
            n = page.locator("main a[href^='#/offre/']").count()
            assert n == len(active), f"{n} cartes affichées pour {len(active)} offres actives"
            page.screenshot(path=str(SHOTS / "02_catalogue_cartes.png"), full_page=True)
            page.get_by_placeholder("Rechercher").fill("zzzz-introuvable")
            expect(page.get_by_text("Aucune offre ne correspond")).to_be_visible()
            page.get_by_placeholder("Rechercher").fill("immun")
            assert page.locator("main a[href^='#/offre/']").count() >= 1
            page.get_by_placeholder("Rechercher").fill("")
            page.get_by_role("button", name="Filtres").click()
            page.get_by_text("Doctorat financé").click()
            nf = page.locator("main a[href^='#/offre/']").count()
            assert nf == len([o for o in active if o.get("funded") is True]), "filtre financement"
            page.get_by_text("Doctorat financé").click()
            page.get_by_title("Vue tableau").click()
            expect(page.locator("table.data")).to_be_visible()
            page.screenshot(path=str(SHOTS / "03_catalogue_tableau.png"), full_page=True)
            page.get_by_title("Vue cartes").click()
        check("Catalogue : cartes, recherche, filtres, tableau", catalogue)

        best = max(active, key=lambda o: o["score"]["total"])

        def detail():
            page.goto(url + f"#/offre/{best['id']}")
            expect(page.get_by_text("Informations clés")).to_be_visible()
            expect(page.get_by_text(f"Score de pertinence : {best['score']['total']}/100")).to_be_visible()
            expect(page.get_by_role("heading", name="Contacts professionnels")).to_be_visible()
            if best.get("lang") != "fr":
                page.get_by_role("button", name="Original").first.click()
                page.get_by_role("button", name="Français").first.click()
            page.screenshot(path=str(SHOTS / "04_fiche_offre.png"), full_page=True)
        check("Fiche détaillée + score expliqué + bascule traduction/original", detail)

        def tracking():
            page.goto(url + f"#/offre/{best['id']}")
            page.get_by_role("button", name="Ajouter aux favoris").first.click()
            page.get_by_role("button", name="Candidature envoyée").click()
            page.get_by_placeholder("Points forts du projet").fill("Note de test e2e")
            page.goto(url + "#/candidatures")
            expect(page.get_by_text("Note de test e2e")).to_be_visible()
            expect(page.locator("table.data select").first).to_have_value("candidature envoyée")
            page.screenshot(path=str(SHOTS / "05_candidatures.png"), full_page=True)
        check("Favoris, statut, notes, suivi des candidatures", tracking)

        def email():
            withmail = [o for o in active if any(c.get("email") for c in o["contacts"])]
            if not withmail:
                return
            page.goto(url + f"#/offre/{withmail[0]['id']}")
            page.get_by_role("button", name="Préparer un e-mail").first.click()
            dlg = page.get_by_role("dialog")
            expect(dlg).to_be_visible()
            for lang in ("EN", "DE", "FR"):
                dlg.get_by_role("button", name=lang, exact=True).click()
            href = dlg.get_by_role("link", name="Ouvrir dans ma messagerie").get_attribute("href")
            assert href.startswith("mailto:") and "subject=" in href, href
            page.screenshot(path=str(SHOTS / "06_assistant_email.png"))
            dlg.get_by_label("Fermer").click()
        check("Assistant e-mail FR/EN/DE (aucun envoi automatique)", email)

        def labs_page():
            page.goto(url + "#/laboratoires")
            page.wait_for_selector("a[href^='#/laboratoire/']")
            assert page.locator("a[href^='#/laboratoire/']").count() == len(labs)
            page.screenshot(path=str(SHOTS / "07_laboratoires.png"), full_page=False)
            page.locator("a[href^='#/laboratoire/']").first.click()
            expect(page.get_by_text("Contacts professionnels publiés")).to_be_visible()
        check("Annuaire des laboratoires + fiche", labs_page)

        def carte():
            page.goto(url + "#/carte")
            page.wait_for_selector(".leaflet-marker-icon", timeout=40000)
            assert page.locator(".leaflet-marker-icon").count() >= 3
            page.wait_for_timeout(1500)
            page.screenshot(path=str(SHOTS / "08_carte.png"))
        check("Carte interactive (Leaflet/OSM)", carte)

        def news_sources():
            page.goto(url + "#/nouveautes")
            expect(page.get_by_role("tab", name="24 heures")).to_be_visible()
            page.get_by_role("tab", name="30 jours").click()
            page.goto(url + "#/sources")
            expect(page.get_by_text("Sources consultées mais non collectables automatiquement")).to_be_visible()
            page.screenshot(path=str(SHOTS / "09_sources.png"), full_page=True)
            page.goto(url + "#/methode")
            expect(page.get_by_text("Score de pertinence sur 100")).to_be_visible()
        check("Nouveautés, sources, méthode", news_sources)

        def notifs():
            page.goto(url + "#/")
            page.get_by_label("Notifications").click()
            expect(page.get_by_text("Tout marquer comme lu")).to_be_visible()
        check("Panneau de notifications", notifs)

        def api():
            r = page.request.get(url + "api/status")
            assert r.ok and "running" in r.json()
        check("API locale /api/status", api)

        def offline():
            page.goto(url + "#/offres")
            page.wait_for_timeout(1500)  # service worker installé
            page.reload()
            page.wait_for_timeout(800)
            ctx.set_offline(True)
            page.reload()
            page.wait_for_selector("a[href^='#/offre/']", timeout=10000)
            ctx.set_offline(False)
        check("Mode hors connexion (PWA, service worker)", offline)
        check("Aucune erreur JavaScript (ordinateur)", lambda: (_ for _ in ()).throw(AssertionError("; ".join(errors[:5]))) if errors else None)
        ctx.close()

        # ---------------- mobile
        print("Mobile (iPhone 13, tactile)")
        m = b.new_context(**p.devices["iPhone 13"], locale="fr-CH")
        mp = m.new_page()
        merr: list[str] = []
        mp.on("pageerror", lambda e: merr.append(str(e)))

        def mobile():
            mp.goto(url + "#/")
            nav = mp.get_by_label("Navigation mobile")
            expect(nav).to_be_visible()
            mp.wait_for_timeout(500)
            mp.screenshot(path=str(SHOTS / "10_mobile_accueil.png"), full_page=True)
            nav.get_by_text("Offres").click()
            mp.wait_for_selector("main a[href^='#/offre/']")
            mp.screenshot(path=str(SHOTS / "11_mobile_catalogue.png"), full_page=False)
            mp.locator("main a[href^='#/offre/']").first.click()
            expect(mp.get_by_text("Informations clés")).to_be_visible()
            mp.screenshot(path=str(SHOTS / "12_mobile_fiche.png"), full_page=False)
            nav.get_by_text("Plus").click()
            expect(mp.get_by_role("link", name="Laboratoires")).to_be_visible()
            mp.get_by_role("link", name="Carte").click()
            mp.wait_for_selector(".leaflet-marker-icon", timeout=15000)
            w = mp.evaluate("document.documentElement.scrollWidth")
            assert w <= 390 + 2, f"débordement horizontal ({w}px)"
        check("Mobile : navigation tactile, catalogue, fiche, menu, carte, pas de débordement", mobile)
        check("Aucune erreur JavaScript (mobile)", lambda: (_ for _ in ()).throw(AssertionError("; ".join(merr[:5]))) if merr else None)

        m.close()
        # tablette
        t = b.new_context(**p.devices["iPad (gen 7)"], locale="fr-CH")
        tp = t.new_page()

        def tablet():
            tp.goto(url + "#/offres")
            tp.wait_for_load_state("networkidle")
            try:
                tp.wait_for_selector("main a[href^='#/offre/']", timeout=60000)
            except Exception:
                tp.screenshot(path=str(SHOTS / "echec_tablette.png"))
                raise
            tp.screenshot(path=str(SHOTS / "13_tablette_catalogue.png"))
        check("Tablette (iPad)", tablet)
        b.close()
    ok = sum(1 for r in results if r[1])
    (ROOT / "docs" / "resultats_tests_e2e.json").write_text(json.dumps([{"test": n, "ok": o, "detail": d} for n, o, d in results], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{ok}/{len(results)} tests réussis — captures : {SHOTS}")
    return ok == len(results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8787/")
    sys.exit(0 if run(ap.parse_args().url) else 1)
