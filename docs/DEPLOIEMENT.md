# Hébergement en ligne gratuit (site accessible partout, PC éteint)

## Solution retenue

| Besoin | Service | Pourquoi |
|---|---|---|
| Collecte horaire indépendante du PC | **GitHub Actions** (dépôt public) | Minutes illimitées pour un dépôt public ; exécute Python + traduction (≈ 3-8 min/heure). |
| Site HTTPS + URL permanente | **GitHub Pages** | Gratuit, HTTPS, `https://<utilisateur>.github.io/phd-immuno-suisse/`. |
| Base de données en ligne | **SQLite** (branche `data` du dépôt, historique complet) + **Supabase Postgres** (table `offers`) | La collecte recopie les offres dans Supabase à chaque passage. |
| Authentification + synchronisation favoris/notes/candidatures | **Supabase Auth + Postgres (RLS)** | 50 000 utilisateurs actifs/mois, 500 Mo gratuits ; chaque utilisateur ne voit que ses données. |
| Notifications push | **Web Push** (clés VAPID) envoyé par GitHub Actions | Gratuit ; abonnements stockés dans Supabase. |
| « Actualiser maintenant » en ligne | Table Supabase + déclencheur **pg_net** → API GitHub `workflow_dispatch` | Réservé à votre compte (e-mail autorisé), jeton GitHub chiffré dans Vault. |
| Alerte e-mail (optionnel) | SMTP (ex. Gmail + mot de passe d'application) | Secrets GitHub `SMTP_*`. |

### Alternatives étudiées

- **Vercel (Hobby)** : tâches planifiées limitées à **1 fois par jour** et fonctions courtes → incompatible avec une veille horaire Python. Convient seulement pour héberger le site statique (GitHub Pages suffit).
- **Cloudflare Workers (gratuit)** : 5 déclencheurs cron mais **10 ms de CPU** par exécution → impossible d'y faire tourner la collecte/traduction. Cloudflare Pages pourrait remplacer GitHub Pages (même résultat).
- **Supabase seul** : pas d'environnement Python planifiable gratuit adapté (fonctions Deno courtes).

### Limites gratuites à connaître

- GitHub désactive les workflows planifiés d'un dépôt **sans activité depuis 60 jours** : le workflow crée automatiquement un commit « keepalive » tous les 45 jours.
- L'heure d'exécution GitHub peut être décalée de quelques minutes (voire sautée en cas de forte charge).
- Supabase met en pause un projet gratuit **inactif 7 jours** : la collecte horaire écrit dans la base, ce qui le maintient actif.
- Dépôt **public** requis pour les minutes illimitées et GitHub Pages gratuit. Le dépôt ne contient **aucune donnée personnelle** : favoris, notes et candidatures sont dans Supabase (protégés par RLS) ; les clés sont des secrets GitHub chiffrés. Les offres et contacts publiés sont des informations professionnelles publiques.
- Notifications push sur iPhone/iPad : iOS 16.4+ et application ajoutée à l'écran d'accueil.

## Procédure (≈ 15 min, une seule fois)

1. **GitHub** : créer un compte (gratuit), puis dans un terminal : `gh auth login` (outil installé dans
   `B:\Claude_Studio_IA\Dependances\gh`). Le script `scripts\Deployer_GitHub.ps1` crée le dépôt public
   `phd-immuno-suisse`, pousse le code, active GitHub Pages (source : GitHub Actions) et la première collecte.
2. **Supabase** : créer un projet gratuit sur https://supabase.com (région Europe — Zurich/Francfort), puis :
   - SQL Editor → coller et exécuter `supabase/schema.sql` ;
   - Authentication → URL Configuration → *Site URL* = URL GitHub Pages ;
   - Project Settings → API Keys : copier *Project URL*, la **Publishable key** (`sb_publishable_…`) et la **Secret key**
     (`sb_secret_…`) — nouvelles clés, les clés « Legacy » anon/service_role (retirées en 2027) ne sont pas utilisées ;
   - Account → Access Tokens : créer un jeton `sbp_…` (utilisé une seule fois, révocable ensuite).
3. Lancer `scripts\Configurer_En_Ligne.ps1` (fenêtre à saisie masquée) : il enregistre `SUPABASE_SECRET_KEY`, `VAPID_PRIVATE_KEY`,
   `VAPID_SUBJECT` dans les **secrets chiffrés** GitHub (transmis sur l'entrée standard, jamais affichés ni écrits),
   `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `VAPID_PUBLIC_KEY` en variables ; exécute `supabase/schema.sql` et
   `supabase/refresh.sql` (tables, RLS, droits, déclencheur) via l'API de gestion ; règle l'URL du site dans Auth ;
   vérifie la RLS avec deux comptes temporaires ; relance la collecte.
4. Bouton « Actualiser maintenant » en ligne : un jeton GitHub *fine-grained* limité au dépôt (permission Actions :
   lecture/écriture) saisi à l'étape 3 est rangé chiffré dans **Supabase Vault** ; un utilisateur connecté et autorisé
   insère une demande dans `refresh_requests` → déclencheur `pg_net` → `workflow_dispatch` (1 demande / 5 min).
   Sans jeton, le bouton ouvre la page GitHub « Run workflow ».
   La clé secrète est envoyée uniquement dans l'en-tête `apikey` (ce n'est pas un JWT).
5. (Optionnel) Alertes e-mail : secrets `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `ALERT_EMAIL_TO`.
6. Ouvrir l'URL GitHub Pages sur le téléphone → « Ajouter à l'écran d'accueil » → Compte & alertes → créer son compte,
   activer les notifications push.

## Vérifier que tout tourne

- GitHub → onglet **Actions** → workflow « collecte » : une exécution verte par heure.
- Site → **Sources & collecte** : date du dernier passage, état de chaque source, erreurs.
- Branche `data` : un commit « Base de données – <date> » à chaque passage.
