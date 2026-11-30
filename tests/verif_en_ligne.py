"""Vérification de bout en bout du site EN LIGNE (exécutée dans GitHub Actions, où la clé secrète est chiffrée).

Teste : connexion Supabase, RLS, inscription/connexion (comptes temporaires supprimés à la fin), synchronisation entre un
ordinateur et un téléphone (Playwright, deux navigateurs distincts), déclencheur « Actualiser maintenant », copie des offres
en ligne, installabilité PWA (Chrome/Android) et métadonnées iOS, notification push de test (option).
Aucun secret n'est affiché : la sortie ne contient que des résultats OK/ÉCHEC."""
from __future__ import annotations

import json
import os
import sys
import uuid

import requests

URL = os.environ["SUPABASE_URL"].rstrip("/")
PUB = os.environ["SUPABASE_PUBLISHABLE_KEY"]
SEC = os.environ["SUPABASE_SECRET_KEY"]
SITE = os.environ["SITE_URL"].rstrip("/") + "/"
P = {"apikey": PUB}
S = {"apikey": SEC}  # nouvelle clé secrète : uniquement dans l'en-tête apikey
res: list[dict] = []


def check(name, ok, detail=""):
    res.append({"test": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(f"{'OK   ' if ok else 'ÉCHEC'} {name}{(' — ' + str(detail)[:200]) if detail else ''}", flush=True)


def guard(name, fn):
    try:
        fn()
    except Exception as e:  # noqa: BLE001
        check(name, False, repr(e))


users: list[dict] = []
PW = "Tv" + uuid.uuid4().hex + "!9"


def make_user(i):
    em = f"verif-{i}-{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{URL}/auth/v1/admin/users", headers=S, json={"email": em, "password": PW, "email_confirm": True}, timeout=30)
    r.raise_for_status()
    uid = r.json()["id"]
    t = requests.post(f"{URL}/auth/v1/token?grant_type=password", headers=P, json={"email": em, "password": PW}, timeout=30)
    t.raise_for_status()
    u = {"id": uid, "email": em, "jwt": t.json()["access_token"]}
    users.append(u)
    return u


def main():
    # 1. connexion + tables
    def t1():
        r = requests.get(f"{URL}/rest/v1/offers?select=id,status", headers=P, timeout=30)
        check("Connexion Supabase (clé publishable)", r.status_code == 200, f"HTTP {r.status_code}")
        n = len(r.json()) if r.ok else 0
        check("Offres recopiées dans la base en ligne", n > 0, f"{n} offres")
        for t in ("user_tracking", "push_subscriptions", "refresh_requests"):
            a = requests.get(f"{URL}/rest/v1/{t}?select=*", headers=P, timeout=30)
            check(f"RLS : accès anonyme refusé à {t}", a.status_code in (401, 403) or (a.ok and a.json() == []), f"HTTP {a.status_code}")
        s = requests.get(f"{URL}/rest/v1/push_subscriptions?select=id", headers=S, timeout=30)
        check("Clé secrète acceptée côté serveur (en-tête apikey)", s.status_code == 200, f"HTTP {s.status_code}")
    guard("Connexion / tables", t1)

    # 1 bis. aucune offre de doctorat en production (base Supabase + fichiers publiés sur GitHub Pages)
    def t1b():
        import re
        import unicodedata
        rx = re.compile(r"(\bph\.?\s?d\.?\s*(student|candidate|position|studentship|project|program|fellowship)|"
                        r"doctoral (student|candidate|researcher|position|program)|(?<![a-z-])doctorante?s?\b|"
                        r"(?<!post)(?<!post-)doktorand|promotionsstelle|contrat doctoral|\bcifre\b|"
                        r"(offre|sujet|proposition) de these|these de doctorat|early[- ]stage researcher)", re.I)

        def phd(t):
            t = "".join(c for c in unicodedata.normalize("NFD", t or "") if unicodedata.category(c) != "Mn")
            return bool(rx.search(t)) and not re.search(r"post[- ]?(doc|dok)", t, re.I)
        r = requests.get(f"{URL}/rest/v1/offers?select=id,title,data", headers=P, timeout=60)
        rows = r.json() if r.ok else []
        bad = [x["title"] for x in rows if phd(x["title"]) or (x.get("data") or {}).get("job_level") not in ("postdoc", "scientifique", "à vérifier")]
        check("Supabase : aucune offre de doctorat ni de niveau non autorisé", r.ok and not bad, bad[:3] or f"{len(rows)} offres contrôlées")
        n, bad2 = 0, []
        for cc in ("ch", "fr"):
            for name in ("offers.json", "archive.json"):
                d = requests.get(f"{SITE}data/{cc}/{name}", timeout=60)
                for o in (d.json() if d.ok else []):
                    n += 1
                    if phd(o.get("title")) or o.get("category") not in ("ouverte", "scientifique", "a_verifier", "archivee") or o.get("country", cc) != cc:
                        bad2.append(f"{cc}: {o.get('title')}")
        check("GitHub Pages : aucune offre de doctorat, catégories et pays cohérents", n > 0 and not bad2, bad2[:3] or f"{n} offres contrôlées")
    guard("Absence de doctorats en production", t1b)

    # 2. inscription / connexion + isolation RLS
    def t2():
        a, b = make_user(1), make_user(2)
        check("Inscription et connexion (2 comptes temporaires)", a["jwt"] and b["jwt"])
        HA = {**P, "Authorization": f"Bearer {a['jwt']}", "Prefer": "resolution=merge-duplicates"}
        HB = {**P, "Authorization": f"Bearer {b['jwt']}"}
        r = requests.post(f"{URL}/rest/v1/user_tracking", headers=HA, json={"user_id": a["id"], "item_id": "verif", "data": {"favorite": True}}, timeout=30)
        check("Écriture de ses propres données", r.status_code in (200, 201), f"HTTP {r.status_code}")
        ra = requests.get(f"{URL}/rest/v1/user_tracking?select=item_id", headers=HA, timeout=30).json()
        rb = requests.get(f"{URL}/rest/v1/user_tracking?select=item_id", headers=HB, timeout=30).json()
        check("Isolation RLS : A voit sa donnée, B ne la voit pas", len(ra) == 1 and rb == [], f"A={len(ra)} B={len(rb)}")
        w = requests.post(f"{URL}/rest/v1/user_tracking", headers=HB, json={"user_id": a["id"], "item_id": "pirate", "data": {}}, timeout=30)
        check("RLS : B ne peut pas écrire au nom de A", w.status_code in (401, 403), f"HTTP {w.status_code}")
        rr = requests.post(f"{URL}/rest/v1/refresh_requests?select=status", headers={**HB, "Prefer": "return=representation"}, json={}, timeout=30)
        st = rr.json()[0]["status"] if rr.ok else rr.text
        check("Déclencheur « Actualiser maintenant » actif (compte non autorisé refusé)", isinstance(st, str) and (st.startswith("refus") or st == "non configuré"), st)
        os.environ["_TOKEN_STATE"] = "absent" if st == "non configuré" else "présent"
    guard("Comptes / RLS", t2)

    # 3. navigateur : ordinateur puis téléphone, même compte -> synchronisation
    def t3():
        from playwright.sync_api import expect, sync_playwright

        a = users[0] if users else make_user(3)
        offers = requests.get(SITE + "data/offers.json", timeout=30).json()
        oid = offers[0]["id"]
        note = "Note synchronisée " + uuid.uuid4().hex[:6]
        with sync_playwright() as p:
            b = p.chromium.launch()
            pc = b.new_context(viewport={"width": 1366, "height": 850}, locale="fr-CH")
            pg = pc.new_page()
            pg.goto(SITE + "#/parametres")
            pg.get_by_placeholder("Adresse e-mail").fill(a["email"])
            pg.get_by_placeholder("Mot de passe").fill(PW)
            pg.get_by_role("button", name="Se connecter").click()
            expect(pg.get_by_text("Connecté en tant que")).to_be_visible(timeout=20000)
            check("Connexion via le site (ordinateur)", True)
            pg.goto(SITE + f"#/offre/{oid}")
            pg.get_by_role("button", name="Ajouter aux favoris").first.click()
            pg.get_by_placeholder("Points forts du projet").fill(note)
            pg.wait_for_timeout(4000)  # envoi différé (800 ms) + réseau
            # installabilité PWA (critères Chrome / Android)
            cdp = pc.new_cdp_session(pg)
            errs = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])
            check("PWA installable (Chrome / Android)", errs == [], errs)
            man = requests.get(SITE + "manifest.webmanifest", timeout=30).json()
            html = requests.get(SITE, timeout=30).text
            check("PWA iPhone : apple-touch-icon + mode standalone",
                  'apple-touch-icon' in html and man.get("display") == "standalone" and any(i["sizes"] == "512x512" for i in man["icons"]))
            sw = pg.evaluate("navigator.serviceWorker.getRegistration().then(r => !!(r && r.active))")
            check("Service worker actif (hors connexion)", sw)
            pc.close()
            ph = b.new_context(**p.devices["iPhone 13"], locale="fr-CH")
            mp = ph.new_page()
            mp.goto(SITE + "#/parametres")
            mp.get_by_placeholder("Adresse e-mail").fill(a["email"])
            mp.get_by_placeholder("Mot de passe").fill(PW)
            mp.get_by_role("button", name="Se connecter").click()
            expect(mp.get_by_text("Connecté en tant que")).to_be_visible(timeout=20000)
            mp.goto(SITE + "#/candidatures")
            expect(mp.get_by_text(note)).to_be_visible(timeout=20000)
            check("Synchronisation ordinateur → téléphone (favori + note)", True)
            b.close()
    guard("Synchronisation ordinateur ↔ téléphone", t3)

    # 4. push de test (si demandé et si des appareils sont abonnés)
    if os.environ.get("TEST_PUSH") == "true":
        def t4():
            from pywebpush import webpush
            subs = requests.get(f"{URL}/rest/v1/push_subscriptions?select=subscription", headers=S, timeout=30).json()
            ok = 0
            for s in subs:
                webpush(subscription_info=s["subscription"], data=json.dumps({"title": "Postdoc Immuno Europe", "body": "Notification de test : les alertes fonctionnent ✔", "url": "#/"}),
                        vapid_private_key=os.environ["VAPID_PRIVATE_KEY"], vapid_claims={"sub": os.environ["VAPID_SUBJECT"]}, ttl=3600)
                ok += 1
            check("Notification push de test envoyée", ok > 0, f"{ok} appareil(s) abonné(s)")
        guard("Push", t4)


try:
    main()
finally:
    for u in users:
        try:
            requests.delete(f"{URL}/auth/v1/admin/users/{u['id']}", headers=S, timeout=30)
        except Exception:
            pass
    print(f"Comptes temporaires supprimés : {len(users)}")
    print("Jeton GitHub du bouton (Vault) :", os.environ.get("_TOKEN_STATE", "inconnu"))
    ok = sum(r["ok"] for r in res)
    print(f"\n{ok}/{len(res)} vérifications réussies")
    json.dump(res, open("verification_en_ligne.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(0 if ok == len(res) else 1)
