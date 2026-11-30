# Postdoc Immuno Europe — veille des emplois postdoctoraux en immunologie (Suisse et France)

Site en ligne : **https://hadjmoussanacer-beep.github.io/phd-immuno-suisse/** (adresse et nom de dépôt historiques conservés
pour ne pas casser l'application installée ni les comptes).

> **Périmètre (depuis le 2026-11-30) : emplois rémunérés accessibles à une personne ayant déjà son doctorat.**
> Priorité aux emplois postdoctoraux ; une catégorie distincte « **Emplois scientifiques** » regroupe les postes hors postdoc
> qui exigent le doctorat et restent accessibles en début de carrière (Research Scientist, Research Fellow, Junior Scientist,
> chercheur·e, chargé·e de recherche, Wissenschaftler·in ; CDD ou CDI). Recherches en français, anglais et allemand.
> Aucun poste consistant à préparer un doctorat n'est jamais publié (garde-fou à l'export, en ligne et tests bloquant le
> déploiement : `tests/test_no_phd.py`). Intitulés postdoc recherchés : Postdoctoral
> Researcher / Fellow / Scientist / Research Associate / Research Position, Postdoc in Immunology, chercheur·e postdoctoral·e,
> chercheur·e contractuel·le titulaire d'un doctorat, Research Scientist lorsque le doctorat est exigé et que le profil est
> postdoctoral. **Exclus** : PhD student/candidate/position, doctoral student/candidate, doctorat, thèse, contrat doctoral,
> CIFRE, programmes et financements doctoraux, stages, masters, formations, bourses qui ne sont pas un emploi. La mention
> « PhD required » est un critère favorable, jamais un motif de rejet. Les 22 offres de doctorat enregistrées à tort ont été
> purgées (liste conservée dans la table `purged` de chaque base).

Deux **espaces strictement séparés** — 🇨🇭 Suisse (accents rouges, CHF, cantons) et 🇫🇷 France (accents bleus, euros, régions et
départements) — avec pour chacun : tableau de bord, emplois classés en **Emplois vérifiés** (postdocs),
**Emplois scientifiques** (hors postdoc, doctorat exigé), **À vérifier** (offre
plausible mais ambiguë, raison affichée) et **Archives**, nouveautés, laboratoires, carte, statistiques, suivi des
candidatures et sources. Seule la page d'accueil permet une recherche simultanée, dont les résultats restent présentés
pays par pays. Collectes, bases, verrous, exports et notifications sont indépendants par pays.

Avant d'apparaître dans « Emplois vérifiés », chaque offre est contrôlée : emploi (et non formation), niveau postdoctoral,
doctorat obtenu ou exigé, rémunération ou contrat mentionnés, thématique immunologique (immunologie, immunothérapie,
immuno-oncologie, auto-immunité, inflammation, infectiologie, immunologie translationnelle), offre active (page
officielle consultée, date limite non dépassée, pas de mention « poste pourvu »), lien officiel de candidature testé.
À chaque collecte, les offres déjà enregistrées sont re-classées avec les règles en vigueur.

> Aucune offre, adresse e-mail ou numéro n'est inventé : tout élément affiché provient littéralement d'une page officielle,
> dont le lien et la date de vérification sont indiqués. Une information introuvable s'affiche « Non disponible ».

## Démarrage rapide (Windows)

| Action | Comment |
|---|---|
| Ouvrir le site en local | double-clic sur **`Lancer_PhD_Immuno.bat`** → http://localhost:8787/ |
| Actualiser immédiatement | bouton **« Actualiser »** du site, ou `Actualiser_maintenant.bat` (les deux pays) |
| Un seul pays | `.venv\Scripts\python -m collector.run --country fr` (ou `ch`) |
| Activer la collecte horaire + démarrage avec Windows | `powershell -ExecutionPolicy Bypass -File scripts\Installer_Taches_Windows.ps1` |
| Désactiver | `powershell -ExecutionPolicy Bypass -File scripts\Desinstaller_Taches_Windows.ps1` |
| Accès depuis le téléphone sur le Wi-Fi | `.venv\Scripts\python server.py --lan` puis http://<IP-du-PC>:8787/ |
| Version en ligne (PC éteint) | voir [`docs/DEPLOIEMENT.md`](docs/DEPLOIEMENT.md) (GitHub Pages + GitHub Actions + Supabase, gratuit) |

Réinstallation complète (nouvelle machine) : `powershell -ExecutionPolicy Bypass -File scripts\Installer.ps1`
(prérequis : Python 3.12 via `uv`, Node.js 22).

## Architecture

```
collector/            Collecte Python (requests + BeautifulSoup, API JSON publiques), SQLite, traduction, notifications
  sources.py          Suisse : 18 sources surveillées + 13 sources documentées non collectables
  sources_fr.py       France : 11 sources surveillées + 12 sources documentées non collectables (ADUM, ABG, ANRT…)
  geo_fr.py           Régions, départements, villes et établissements français
  manual_offers_fr.json, labs_seed_fr.json   Appels/financements et annuaire des équipes françaises
  pipeline.py         Filtrage postdoc (emploi rémunéré), pertinence, pays, vérifications, purge, dédoublonnage, archivage
  extract.py          Extraction (dates FR/EN/DE/IT, salaires CHF, durée, langues, contacts littéraux)
  classify.py         Niveau postdoctoral (postdoc / à vérifier / rejet), score immunologie, domaines, géolocalisation
  score.py            Score /100 transparent (manquant ≠ défavorable)
  labs.py             Annuaire : re-vérification des pages officielles des laboratoires (hebdomadaire)
  translate.py        Traduction hors-ligne vers le français (Argos Translate), original conservé
  notify.py           Toast Windows, e-mail SMTP (optionnel), Web Push (optionnel), copie Supabase
  manual_offers.json  Offres/appels trouvés par recherche web ciblée (page officielle re-vérifiée à chaque passage)
  labs_seed.json      Laboratoires relevés sur les listes officielles des départements
web/                  Site React + TypeScript + Tailwind + Leaflet/OpenStreetMap, PWA (service worker, manifest)
server.py             Serveur local (site + /api/refresh + /api/status)
.github/workflows/    Collecte horaire + publication GitHub Pages (mode en ligne)
supabase/             Schéma (RLS) + fonction « refresh » (mode en ligne)
tests/                Tests unitaires (pytest) et de bout en bout (Playwright, ordinateur/mobile/tablette)
data/                 Une base SQLite par pays : phd_immuno.sqlite (Suisse), phd_immuno_fr.sqlite (France)
```

Choix techniques : **Vite + React** plutôt que Next.js car le site est entièrement statique (données JSON régénérées à
chaque collecte) : il fonctionne identiquement en local, hors connexion (PWA) et sur un hébergement statique gratuit
(GitHub Pages), sans serveur Node à maintenir. Composants maison dans l'esprit shadcn/ui (Tailwind, sans dépendance).

## Fonctionnement de la veille

1. Chaque heure, chaque source est interrogée (robots.txt respecté, ≥ 2 s entre requêtes par domaine, aucune
   protection anti-bot contournée). Pages de liste HTML, API JSON publiques (prospective.ch pour UZH/Berne/Insel),
   sites carrière officiels de Roche (careers.roche.com) et Novartis (novartis.com/careers), annonces PDF (IRB).
   **Indépendance vis-à-vis de l'ordinateur** : la collecte horaire tourne sur GitHub Actions. Seules les API Workday de
   CSL Behring et Sanofi refusent les serveurs de GitHub (HTTP 429, non contourné), et myScience les redirige vers une
   vérification anti-robot (`/verify`, non contournée) : ces sources sont marquées `pc_only` et
   collectées par la tâche horaire de l'ordinateur quand il est allumé ; Roche et Novartis passent désormais par leurs
   sites carrière publics, accessibles depuis GitHub.
2. Les intitulés postdoctoraux et de chercheur sont retenus ; doctorats (y compris « opportunity to pursue a PhD »,
   « Möglichkeit zur Promotion »), stages, formations, postes seniors ou techniques écartés ; la page de l'annonce est
   téléchargée, la pertinence immunologique évaluée (seuil), la localisation suisse vérifiée.
3. Extraction des champs, **contacts relevés tels quels** sur la page (nom associé seulement s'il figure sur la page),
   rapprochement avec l'annuaire des laboratoires (e-mail du PI publié sur la page du labo).
4. Dédoublonnage multi-plateformes, historique des modifications, re-vérification des anciennes annonces (≤ 12 h),
   annonce retirée (404/410, « poste pourvu ») → fermée puis archivée ; date limite dépassée → expirée puis archivée.
5. Traduction française hors-ligne, score de pertinence, notifications (nouvelle offre pertinente ; J-7 et J-2 avant
   la date limite), export JSON pour le site.

Journaux : `logs/collecte.log`. Base : `data/phd_immuno.sqlite`. Configuration optionnelle : `config.json` (voir
`config.example.json`).

## Revue individuelle et surveillance des sources

- `collector/review_decisions.json` : décisions prises après examen individuel d'une offre (page officielle relue) —
  `exclure` (hors immunologie, hors pays, doublon, poste non accessible après le doctorat) ou `verifie` (publiée au niveau
  `postdoc` ou `scientifique`, champs corrigés). Appliquées à chaque collecte ; motif et date conservés.
- L'absence de salaire ou de durée n'est jamais un motif de déclassement d'un vrai postdoc ; une annonce ancienne encore
  listée sur le site officiel de l'établissement est considérée comme active.
- Lien officiel privilégié : quand une offre est relayée par un agrégateur (jobs.ch, myScience, Nature, Choisir le service
  public…), l'URL et le lien de candidature pointent vers la page de l'établissement.
- Page « Sources » : état de chaque source (annonces lues / accessible sans offre pertinente / accessible sans annonce
  listée / inaccessible / collectée par l'ordinateur) et date de la dernière collecte réussie. Une source inaccessible ne
  fait jamais disparaître ses offres (seule une page d'annonce en 404/410 deux fois de suite, ou « poste pourvu », ferme
  l'offre).

## Tests

```
.venv\Scripts\python -m pytest -q tests                       # tests unitaires du collecteur
set PLAYWRIGHT_BROWSERS_PATH=B:\Claude_Studio_IA\Dependances\playwright-browsers
.venv\Scripts\python tests\e2e_site.py                         # site : ordinateur, mobile, tablette, hors-ligne
```

Rapport des sources consultées : [`docs/RAPPORT_SOURCES.md`](docs/RAPPORT_SOURCES.md).
