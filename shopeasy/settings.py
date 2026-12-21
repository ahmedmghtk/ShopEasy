
import importlib.util
import os
import warnings
from pathlib import Path
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

try:
    from dotenv import load_dotenv
    if not os.environ.get("VERCEL") and not os.environ.get("RENDER"):
        load_dotenv()
except ImportError:
    pass

try:
    import dj_database_url
except ImportError:
    dj_database_url = None


def _clean_host(value: str) -> str:
    value = value.strip()
    if value.startswith(("http://", "https://")):
        return urlparse(value).hostname or ""
    return value.split("/")[0].strip()


# ==========================================================
# BASE CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

IS_VERCEL = bool(os.environ.get("VERCEL"))
IS_RENDER = bool(os.environ.get("RENDER") or os.environ.get("RENDER_EXTERNAL_HOSTNAME"))
IS_PRODUCTION_ENV = IS_VERCEL or IS_RENDER

DEBUG = os.environ.get(
    "DJANGO_DEBUG",
    "False" if IS_PRODUCTION_ENV else "True",
).lower() in ("true", "1", "yes")

SECRET_KEY = (
    os.environ.get("DJANGO_SECRET_KEY")
    or os.environ.get("SECRET_KEY")
    or ""
).strip()

if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "django-insecure-shopeasy-dev-key-ne-pas-utiliser-en-production"
    else:
        raise ImproperlyConfigured(
            "La variable d'environnement DJANGO_SECRET_KEY est obligatoire en production (DEBUG=False)."
        )

# ==========================================================
# ALLOWED HOSTS
# ==========================================================

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get(
        "DJANGO_ALLOWED_HOSTS",
        "127.0.0.1,localhost,.vercel.app,.onrender.com",
    ).split(",")
    if h.strip()
]

for _platform_host_var in (
    "RENDER_EXTERNAL_HOSTNAME",
    "RENDER_EXTERNAL_URL",
    "VERCEL_URL",
    "VERCEL_PROJECT_PRODUCTION_URL",
):
    _host = _clean_host(os.environ.get(_platform_host_var, ""))
    if _host and _host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_host)

# ==========================================================
# INSTALLED APPS
# ==========================================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    # Applications ShopEasy
    "core.apps.CoreConfig",
    "accounts.apps.AccountsConfig",
    "products.apps.ProductsConfig",
    "cart.apps.CartConfig",
    "orders.apps.OrdersConfig",
    "payments.apps.PaymentsConfig",
    "reviews.apps.ReviewsConfig",
    "dashboard.apps.DashboardConfig",
]

# Applications tierces optionnelles (médias persistants Cloudinary)
CLOUDINARY_URL = os.environ.get("CLOUDINARY_URL", "").strip()
CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "").strip()
CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY", "").strip()
CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET", "").strip()

HAS_CLOUDINARY_PACKAGE = (
    importlib.util.find_spec("cloudinary") is not None
    and importlib.util.find_spec("cloudinary_storage") is not None
)
USE_CLOUDINARY = (not DEBUG) and HAS_CLOUDINARY_PACKAGE and bool(
    CLOUDINARY_URL
    or (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)
)

if USE_CLOUDINARY:
    # Toujours après django.contrib.staticfiles pour ne pas interférer avec collectstatic
    INSTALLED_APPS += [
        "cloudinary_storage",
        "cloudinary",
    ]
    CLOUDINARY_STORAGE = {
        "SECURE": True,
        "PREFIX": "media",
    }
    if CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET:
        CLOUDINARY_STORAGE.update(
            {
                "CLOUD_NAME": CLOUDINARY_CLOUD_NAME,
                "API_KEY": CLOUDINARY_API_KEY,
                "API_SECRET": CLOUDINARY_API_SECRET,
            }
        )

# ==========================================================
# MIDDLEWARE
# ==========================================================

HAS_WHITENOISE = importlib.util.find_spec("whitenoise") is not None

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
]

if HAS_WHITENOISE:
    MIDDLEWARE.append(
        "whitenoise.middleware.WhiteNoiseMiddleware"
    )

MIDDLEWARE += [
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ==========================================================
# URLS AND TEMPLATES
# ==========================================================

ROOT_URLCONF = "shopeasy.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "cart.context_processors.cart_summary",
                "products.context_processors.nav_categories",
            ],
        },
    },
]

WSGI_APPLICATION = "shopeasy.wsgi.application"

# ==========================================================
# DATABASE
# ==========================================================

DATABASE_URL = (
    os.environ.get("DATABASE_URL")
    or os.environ.get("POSTGRES_URL")
    or ""
).strip()
DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite").lower()

if DATABASE_URL:
    if dj_database_url is None:
        raise ImproperlyConfigured(
            "DATABASE_URL est défini mais dj-database-url n'est pas installé."
        )
    _db_host = (urlparse(DATABASE_URL).hostname or "").lower()
    _default_ssl = (not DEBUG) and _db_host not in ("localhost", "127.0.0.1")
    _ssl_require = os.environ.get(
        "DB_SSL_REQUIRE",
        "True" if _default_ssl else "False",
    ).lower() in ("true", "1", "yes")
    DATABASES = {
        "default": dj_database_url.config(
            default=DATABASE_URL,
            conn_max_age=0,
            conn_health_checks=True,
            ssl_require=_ssl_require,
        )
    }

elif DB_ENGINE == "postgresql":

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "shopeasy_db"),
            "USER": os.environ.get("DB_USER", "postgres"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "5432"),
            "CONN_MAX_AGE": 0,
            "CONN_HEALTH_CHECKS": True,
        }
    }

else:
    if IS_VERCEL:
        warnings.warn(
            "Aucune variable DATABASE_URL/POSTGRES_URL détectée sur Vercel : "
            "SQLite est en lecture seule / éphémère en serverless.",
            RuntimeWarning,
        )

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# ==========================================================
# AUTHENTICATION
# ==========================================================

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"
    },
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:home"
LOGOUT_REDIRECT_URL = "core:home"

# ==========================================================
# LANGUAGE AND TIME
# ==========================================================

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "UTC"

USE_I18N = True
USE_TZ = True

# ==========================================================
# STATIC FILES
# ==========================================================

STATIC_URL = "/static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = BASE_DIR / "staticfiles"

_default_storage_backend = (
    "cloudinary_storage.storage.MediaCloudinaryStorage"
    if USE_CLOUDINARY
    else "django.core.files.storage.FileSystemStorage"
)
_static_storage_backend = (
    "whitenoise.storage.CompressedManifestStaticFilesStorage"
    if HAS_WHITENOISE and not DEBUG
    else "django.contrib.staticfiles.storage.StaticFilesStorage"
)

STORAGES = {
    "default": {
        "BACKEND": _default_storage_backend,
    },
    "staticfiles": {
        "BACKEND": _static_storage_backend,
    },
}

# ==========================================================
# MEDIA FILES
# ==========================================================

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Attention : les fichiers médias ne sont pas persistants
# sur Vercel (système de fichiers éphémère / lecture seule).
# Utiliser un stockage externe persistant (Cloudinary ou S3/R2) en production.

SERVE_MEDIA = os.environ.get("SERVE_MEDIA", "False").lower() in ("true", "1", "yes")

# ==========================================================
# DEFAULT SETTINGS
# ==========================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ==========================================================
# SECURITY
# ==========================================================

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SAMESITE = "Lax"

SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14

X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True

if not DEBUG:

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

    # Vercel et Render terminent HTTPS devant Django.
    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https",
    )

    SECURE_SSL_REDIRECT = False

    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

    SECURE_REFERRER_POLICY = "same-origin"

# ==========================================================
# CSRF
# ==========================================================

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "https://*.vercel.app,https://*.onrender.com",
    ).split(",")
    if origin.strip()
]

for _platform_origin_var in (
    "RENDER_EXTERNAL_HOSTNAME",
    "RENDER_EXTERNAL_URL",
    "VERCEL_URL",
    "VERCEL_PROJECT_PRODUCTION_URL",
):
    _host = _clean_host(os.environ.get(_platform_origin_var, ""))
    if _host:
        _origin = f"https://{_host}"
        if _origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(_origin)

# ==========================================================
# EMAIL CONFIGURATION
# ==========================================================

EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend"
)

EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", 587))

EMAIL_USE_TLS = os.environ.get(
    "EMAIL_USE_TLS",
    "True"
).lower() in ("true", "1", "yes")

EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL",
    "ShopEasy <no-reply@shopeasy.local>"
)

# ==========================================================
# STRIPE CONFIGURATION
# ==========================================================

STRIPE_PUBLIC_KEY = os.environ.get("STRIPE_PUBLIC_KEY", "")
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

# ==========================================================
# SITE URL
# ==========================================================

_default_platform_host = _clean_host(
    os.environ.get("RENDER_EXTERNAL_URL")
    or os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    or os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
    or os.environ.get("VERCEL_URL")
    or ""
)
SITE_URL = (
    os.environ.get("SITE_URL", "").strip()
    or (f"https://{_default_platform_host}" if _default_platform_host else "http://127.0.0.1:8000")
)

# ==========================================================
# SHOPEASY BUSINESS SETTINGS
# ==========================================================

CURRENCY_SYMBOL = "€"
CURRENCY_CODE = "eur"

FREE_SHIPPING_THRESHOLD = 100
STANDARD_SHIPPING_COST = 5.90
EXPRESS_SHIPPING_COST = 14.90

LOW_STOCK_THRESHOLD = 5