# PhD Immuno Suisse — veille des doctorats en immunologie en Suisse

Plateforme de veille **automatisée** des offres de doctorat (PhD, doctorant·e, Doktorand·in, dottorando·a) en immunologie
et domaines voisins (immuno-oncologie, infection, vaccinologie, auto-immunité, neuro-immunologie, allergie…) en Suisse :
collecte horaire sur les portails officiels, vérification, contacts professionnels **relevés sur les sources officielles**,
annuaire des laboratoires, suivi des candidatures, notifications, application mobile installable (PWA).

> Aucune offre, adresse e-mail ou numéro n'est inventé : tout élément affiché provient littéralement d'une page officielle,
> dont le lien et la date de vérification sont indiqués. Une information introuvable s'affiche « Non disponible ».

## Démarrage rapide (Windows)

| Action | Comment |
|---|---|
| Ouvrir le site en local | double-clic sur **`Lancer_PhD_Immuno.bat`** → http://localhost:8787/ |
| Actualiser immédiatement | bouton **« Actualiser maintenant »** du site, ou `Actualiser_maintenant.bat` |
| Activer la collecte horaire + démarrage avec Windows | `powershell -ExecutionPolicy Bypass -File scripts\Installer_Taches_Windows.ps1` |
| Désactiver | `powershell -ExecutionPolicy Bypass -File scripts\Desinstaller_Taches_Windows.ps1` |
| Accès depuis le téléphone sur le Wi-Fi | `.venv\Scripts\python server.py --lan` puis http://<IP-du-PC>:8787/ |
| Version en ligne (PC éteint) | voir [`docs/DEPLOIEMENT.md`](docs/DEPLOIEMENT.md) (GitHub Pages + GitHub Actions + Supabase, gratuit) |

Réinstallation complète (nouvelle machine) : `powershell -ExecutionPolicy Bypass -File scripts\Installer.ps1`
(prérequis : Python 3.12 via `uv`, Node.js 22).

## Architecture

```
collector/            Collecte Python (requests + BeautifulSoup, API JSON publiques), SQLite, traduction, notifications
  sources.py          Registre des 18 sources surveillées + 13 sources documentées non collectables
  pipeline.py         Filtrage PhD/postdoc, pertinence, Suisse, dédoublonnage, historique, expiration, archivage
  extract.py          Extraction (dates FR/EN/DE/IT, salaires CHF, durée, langues, contacts littéraux)
  classify.py         Doctorat vs postdoc, score immunologie, domaines, géolocalisation (canton, coordonnées)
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
data/                 Base SQLite (offres, historique, sources, erreurs, traductions, notifications, labos)
```

Choix techniques : **Vite + React** plutôt que Next.js car le site est entièrement statique (données JSON régénérées à
chaque collecte) : il fonctionne identiquement en local, hors connexion (PWA) et sur un hébergement statique gratuit
(GitHub Pages), sans serveur Node à maintenir. Composants maison dans l'esprit shadcn/ui (Tailwind, sans dépendance).

## Fonctionnement de la veille

1. Chaque heure, chaque source est interrogée (robots.txt respecté, ≥ 2 s entre requêtes par domaine, aucune
   protection anti-bot contournée). Pages de liste HTML, API JSON publiques (prospective.ch pour UZH/Berne/Insel,
   Workday pour Roche/Novartis/CSL), annonces PDF (IRB), pages de projets (EPFL EDBB/EDMS).
2. Les intitulés de doctorat sont retenus, les postdocs/postes techniques/stages écartés ; la page de l'annonce est
   téléchargée, la pertinence immunologique évaluée (seuil), la localisation suisse vérifiée.
3. Extraction des champs, **contacts relevés tels quels** sur la page (nom associé seulement s'il figure sur la page),
   rapprochement avec l'annuaire des laboratoires (e-mail du PI publié sur la page du labo).
4. Dédoublonnage multi-plateformes, historique des modifications, re-vérification des anciennes annonces (≤ 12 h),
   annonce retirée (404/410, « poste pourvu ») → fermée puis archivée ; date limite dépassée → expirée puis archivée.
5. Traduction française hors-ligne, score de pertinence, notifications (nouvelle offre pertinente ; J-7 et J-2 avant
   la date limite), export JSON pour le site.

Journaux : `logs/collecte.log`. Base : `data/phd_immuno.sqlite`. Configuration optionnelle : `config.json` (voir
`config.example.json`).

## Tests

```
.venv\Scripts\python -m pytest -q tests                       # tests unitaires du collecteur
set PLAYWRIGHT_BROWSERS_PATH=B:\Claude_Studio_IA\Dependances\playwright-browsers
.venv\Scripts\python tests\e2e_site.py                         # site : ordinateur, mobile, tablette, hors-ligne
```

Rapport des sources consultées : [`docs/RAPPORT_SOURCES.md`](docs/RAPPORT_SOURCES.md).
