# ShopEasy — Plateforme E-Commerce Full-Stack Django

Application e-commerce complète développée en **Python / Django**, **Bootstrap 5**, **CSS3**, **JavaScript**, **SQLite** (compatible **PostgreSQL**), **Pillow** et **Stripe** (mode test).

## Comptes de démonstration (créés par `seed_data`)

| Rôle | E-mail | Mot de passe | Espace |
| :--- | :--- | :--- | :--- |
| **Administrateur** | `admin@shopeasy.com` | `Admin1234!` | `/admin-panel/` et `/django-admin/` |
| **Client** | `client@shopeasy.com` | `Client1234!` | Boutique, panier, commandes, avis vérifiés |

## Installation rapide sous Windows

1. Extrayez `shopeasy.zip` dans un dossier local.
2. Double-cliquez sur **`setup_windows.bat`** (ou lancez-le depuis le terminal de VS Code).
3. Accédez au site sur **`http://127.0.0.1:8000/`**.

## Installation manuelle (Windows / macOS / Linux)

```bash
python -m venv venv
# Windows :
venv\Scripts\activate
# macOS / Linux :
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # ou cp .env.example .env

python manage.py makemigrations accounts products cart orders payments reviews core dashboard
python manage.py migrate
python manage.py seed_data
python manage.py test
python manage.py runserver
```

## Architecture des 8 applications Django

- **`core`** : Accueil, À propos, Contact, commande `seed_data` (16 produits + images Pillow) et tests automatisés.
- **`accounts`** : Modèle `User` personnalisé (`email` unique), inscription, connexion, profil, adresses de livraison, réinitialisation mot de passe, validation d'images.
- **`products`** : `Category`, `Brand`, `Product`, `ProductImage`, recherche, filtres multi-critères, tri, pagination et fiche détaillée.
- **`cart`** : Panier persistant session/utilisateur, contrôle du stock et fusion automatique du panier visiteur après connexion (`user_logged_in`).
- **`orders`** : Validation du panier avec `idempotency_key` anti-doublon, recalcul serveur des prix, transactions atomiques (`select_for_update`), suivi visuel 5 étapes, annulation avant expédition avec restitution du stock et e-mail de confirmation.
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

## Passage à PostgreSQL

Décommentez `psycopg2-binary` dans `requirements.txt`, installez-le, puis renseignez dans `.env` :
```env
DB_ENGINE=postgresql
DB_NAME=shopeasy_db
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
DB_HOST=127.0.0.1
DB_PORT=5432
```
