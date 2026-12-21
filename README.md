# ShopEasy — Plateforme E-Commerce Full-Stack Django

Application e-commerce complète développée en **Python / Django 5.2**, **Bootstrap 5**, **HTML5 / CSS3**, **JavaScript**, **SQLite** (compatible **PostgreSQL** via `DB_ENGINE` ou `DATABASE_URL`), **Pillow** et **Stripe** (mode test).

## Comptes de démonstration (créés par `seed_data`)

| Rôle | E-mail | Mot de passe | Espace |
| :--- | :--- | :--- | :--- |
| **Administrateur** | `admin@shopeasy.com` | `Admin1234!` | `/admin-panel/` et `/django-admin/` |
| **Client** | `client@shopeasy.com` | `Client1234!` | Boutique, panier, commandes, avis vérifiés |
| **Client 2** | `lucas.martin@shopeasy.com` | `Client1234!` | Boutique, panier, commandes, avis vérifiés |

> **Sécurité :** ces comptes sont uniquement destinés à la démonstration locale. Ne partagez jamais de mots de passe réels ni de fichiers `.env` dans GitHub ou dans le livrable ZIP.

## Installation rapide sous Windows

1. Extrayez l'archive dans un dossier local.
2. Double-cliquez sur **`setup_windows.bat`** (ou lancez-le depuis un terminal).
3. Accédez au site sur **`http://127.0.0.1:8000/`**.

## Installation manuelle (Windows / macOS / Linux)

### 1. Créer et activer l'environnement virtuel

```bash
python -m venv venv

# Windows (cmd) :
venv\Scripts\activate
# Windows (PowerShell) :
# .\venv\Scripts\Activate.ps1
# macOS / Linux :
# source venv/bin/activate
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configurer les variables d'environnement

```bash
# Windows :
copy .env.example .env
# macOS / Linux :
# cp .env.example .env
```

Renseignez les variables dans `.env` (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, et éventuellement vos clés test Stripe `STRIPE_PUBLIC_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`).

### 4. Appliquer les migrations et charger les données de démonstration

```bash
python manage.py migrate
python manage.py seed_data
```

### 5. Créer un superutilisateur personnalisé (optionnel)

```bash
python manage.py createsuperuser
```

### 6. Lancer les tests automatisés

```bash
python manage.py check
python manage.py test
```

### 7. Démarrer le serveur Django local

```bash
python manage.py runserver
```

- Boutique : `http://127.0.0.1:8000/`
- Tableau de bord administrateur : `http://127.0.0.1:8000/admin-panel/`
- Interface Django Admin : `http://127.0.0.1:8000/django-admin/`
- Healthcheck : `http://127.0.0.1:8000/health/`

## Architecture des 8 applications Django

- **`core`** : Accueil, À propos, Contact, commande `seed_data` (16 produits + images Pillow) et suite de tests automatisés.
- **`accounts`** : Modèle `User` personnalisé (`email` unique), inscription, connexion, déconnexion sécurisée (POST), profil avec avatar, gestion CRUD des adresses de livraison, réinitialisation du mot de passe, validation d'images.
- **`products`** : `Category`, `Brand`, `Product`, `ProductImage`, recherche multi-champs, filtres (catégorie, marque, prix, stock, promo), tri, pagination et fiche détaillée avec galerie.
- **`cart`** : Panier persistant session/utilisateur, ajout AJAX progressif, contrôle du stock et fusion automatique du panier visiteur après connexion (`user_logged_in`).
- **`orders`** : Validation du panier avec `idempotency_key` anti-doublon, recalcul serveur des prix et frais de livraison, transactions atomiques (`select_for_update`), suivi visuel 5 étapes, annulation avant expédition avec restitution du stock et e-mail de confirmation.
- **`payments`** : Paiement à la livraison et paiement en ligne Stripe Checkout (mode test) + webhook avec vérification cryptographique de signature.
- **`reviews`** : Avis 1–5 étoiles réservés aux clients ayant reçu le produit (commande `delivered`), un seul avis par client et par produit.
- **`dashboard`** : Espace administrateur complet (`/admin-panel/`) avec KPIs, alertes de stock faible, CRUD produits/catégories/marques, mise à jour rapide des stocks, gestion des commandes, clients et modération des avis.

## Configuration Stripe (Mode Test)

Éditez `.env` avec vos clés test Stripe :
```env
STRIPE_PUBLIC_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

## Déploiement Cloud (Render)

Netlify ne prend pas en charge l'exécution native d'un serveur WSGI Django classique. Le projet est donc préconfiguré pour **Render** via `render.yaml`, `build.sh`, `Procfile`, `gunicorn`, `whitenoise` et `dj-database-url`.

1. Poussez la dernière version sur GitHub (`https://github.com/ahmedmghtk/ShopEasy`).
2. Sur [Render](https://render.com), cliquez sur **New + → Blueprint** et sélectionnez le dépôt `ShopEasy`.
3. Render crée automatiquement la base PostgreSQL (`shopeasy-db`) et le service web Python (`shopeasy`) avec `build.sh` et `gunicorn shopeasy.wsgi:application --bind 0.0.0.0:$PORT`.
4. Renseignez si nécessaire vos clés test Stripe (`STRIPE_PUBLIC_KEY`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`) dans l'onglet **Environment** du service Render.
5. Vérifiez que `/health/` renvoie `{"status": "ok", "service": "ShopEasy"}` et que l'application est accessible en ligne.

> **Remarque importante :** sur l'offre gratuite Render, le système de fichiers local est éphémère (`SERVE_MEDIA=True` + `AUTO_SEED_DATA=True` conviennent à une démonstration universitaire). Pour un stockage persistant durable des médias importés par les utilisateurs, privilégiez S3 ou Cloudinary.

## Passage à PostgreSQL en local

Définissez dans `.env` soit `DATABASE_URL`, soit :
```env
DB_ENGINE=postgresql
DB_NAME=shopeasy_db
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
DB_HOST=127.0.0.1
DB_PORT=5432
```
