from pathlib import Path
from datetime import timedelta
import dj_database_url
from decouple import config, Csv
from django.core.exceptions import ImproperlyConfigured

# ==========================================================
# BASE DIRECTORY
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==========================================================
# SECURITY
# ==========================================================

SECRET_KEY = config("SECRET_KEY")

DEBUG = config("DEBUG", default=False, cast=bool)

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="localhost,127.0.0.1,.vercel.app",
    cast=Csv(),
)


# ==========================================================
# INSTALLED APPLICATIONS
# ==========================================================

INSTALLED_APPS = [

    # Django
    "corsheaders",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Cloudinary storage
    "cloudinary_storage",
    "cloudinary",

    # Third-party
    "rest_framework",
    
    "django_filters",
    "drf_spectacular",

    # KaraShop
    "users.apps.UsersConfig",
    "app.apps.AppConfig",
]

# ==========================================================
# MIDDLEWARE
# ==========================================================

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",

    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",

    # CORS must be before CommonMiddleware
    "corsheaders.middleware.CorsMiddleware",
    

    

    "django.contrib.sessions.middleware.SessionMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware"
]


# ==========================================================
# URL CONFIGURATION
# ==========================================================

ROOT_URLCONF = "_config.urls"


# ==========================================================
# TEMPLATES
# ==========================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [
            BASE_DIR / "templates",
        ],

        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [

                "django.template.context_processors.request",

                "django.contrib.auth.context_processors.auth",

                "django.contrib.messages.context_processors.messages",

            ],
        },
    },
]


# ==========================================================
# WSGI / ASGI
# ==========================================================

WSGI_APPLICATION = "_config.wsgi.application"

ASGI_APPLICATION = "_config.asgi.application"


# ==========================================================
# DATABASE
# SQLITE FOR DEVELOPMENT
# ==========================================================


DATABASE_URL = config(
    "DATABASE_URL",
    default="",
)

if DATABASE_URL:

    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=0,
            conn_health_checks=True,
            ssl_require=True,
        ),
    }

elif DEBUG:

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        },
    }

else:

    raise ImproperlyConfigured(
        "DATABASE_URL is required in production."
    )


import cloudinary
CLOUDINARY_NAME = config("CLOUDINARY_NAME")

CLOUD_API_KEY = config("CLOUD_API_KEY")

CLOUD_SECRET_KEY = config("CLOUD_SECRET_KEY")


# cloudinary.config(
#     cloud_name=CLOUDINARY_NAME,
#     api_key=CLOUD_API_KEY,
#     api_secret=CLOUD_SECRET_KEY,
#     secure=True,
# )


CLOUDINARY_STORAGE = {
    "CLOUD_NAME": CLOUDINARY_NAME,
    "API_KEY": CLOUD_API_KEY,
    "API_SECRET": CLOUD_SECRET_KEY,
    "SECURE": True,
}

# STORAGES = {
#     "default":{
#         "BACKEND":"django.core.files.storage.FileSystemStorage"
#     },
#     "staticfiles":{
#         "BACKEND":"whitenoise.storage.CompressedManifestStaticFileStorage"
#     }
# }

# ==========================================================
# CUSTOM USER MODEL
# VERY IMPORTANT: SET BEFORE FIRST MIGRATION
# ==========================================================

AUTH_USER_MODEL = "users.User"


# ==========================================================
# PASSWORD VALIDATION
# ==========================================================

AUTH_PASSWORD_VALIDATORS = [

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
        "OPTIONS": {
            "min_length": 8,
        },
    },

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },

    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },

]


# ==========================================================
# LANGUAGE AND TIMEZONE
# ==========================================================

LANGUAGE_CODE = "fr-fr"

TIME_ZONE = "Africa/Douala"

USE_I18N = True

USE_TZ = True


# ==========================================================
# STATIC FILES
# ==========================================================

# ==========================================================
# STATIC FILES
# ==========================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

STATICFILES_DIRS = [
    BASE_DIR / "static",
] if (BASE_DIR / "static").exists() else []


STORAGES = {

    # User uploads are stored in Cloudinary.
    "default": {
        "BACKEND": (
            "cloudinary_storage.storage.MediaCloudinaryStorage"
        ),
    },

    # Admin, DRF and Django static files.
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedStaticFilesStorage"
        ),
    },

}
# ==========================================================
# MEDIA FILES
# PROFILE AVATARS AND FUTURE PRODUCT FILES
# ==========================================================

MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"


# ==========================================================
# DEFAULT PRIMARY KEY
# ==========================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ==========================================================
# DJANGO REST FRAMEWORK
# ==========================================================

REST_FRAMEWORK = {

    # JWT authentication for API requests
    "DEFAULT_AUTHENTICATION_CLASSES": [

        "rest_framework_simplejwt.authentication.JWTAuthentication",

    ],

    # Authenticated users by default.
    # Public endpoints must explicitly use AllowAny.
    "DEFAULT_PERMISSION_CLASSES": [

        "rest_framework.permissions.IsAuthenticated",

    ],

    # Pagination
    "DEFAULT_PAGINATION_CLASS": (
        "rest_framework.pagination.PageNumberPagination"
    ),

    "PAGE_SIZE": 20,

    # Filtering, searching and ordering
    "DEFAULT_FILTER_BACKENDS": [

        "django_filters.rest_framework.DjangoFilterBackend",

        "rest_framework.filters.SearchFilter",

        "rest_framework.filters.OrderingFilter",

    ],

    # API documentation
    "DEFAULT_SCHEMA_CLASS": (
        "drf_spectacular.openapi.AutoSchema"
    ),

}


# ==========================================================
# SIMPLE JWT CONFIGURATION
# ==========================================================

SIMPLE_JWT = {

    # Access token lasts 1 day
    "ACCESS_TOKEN_LIFETIME": timedelta(days=1),

    # Refresh token lasts 7 days
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),

    # Authorization header format:
    # Authorization: Bearer YOUR_ACCESS_TOKEN
    "AUTH_HEADER_TYPES": ("Bearer",),

    # Do not rotate refresh tokens in V1
    "ROTATE_REFRESH_TOKENS": False,

    "BLACKLIST_AFTER_ROTATION": False,

}


# ==========================================================
# CORS
# ALLOW ALL ORIGINS ONLY DURING LOCAL DEVELOPMENT
# ==========================================================



# CORS_ALLOWED_ORIGINS = [
#     "http://localhost:5173",
# ]

# In production, use CORS_ALLOWED_ORIGINS instead.


# ==========================================================
# API DOCUMENTATION
# ==========================================================

SPECTACULAR_SETTINGS = {

    "TITLE": "KaraShop API",

    "DESCRIPTION": (
        "KaraShop - Digital PDF Marketplace API for Cameroon."
    ),

    "VERSION": "1.0.0",

    "SERVE_INCLUDE_SCHEMA": False,

}


# ==========================================================
# EMAIL
# DEVELOPMENT EMAIL BACKEND
# ==========================================================

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"


KARASHOP_MAX_PDF_SIZE_MB = 20

# ==========================================================
# CORS CONFIGURATION
# ==========================================================


CORS_ALLOWED_ORIGINS = [
    # Local React development
    "http://localhost:5173",
    "http://127.0.0.1:5173",


    # Production React frontend
<<<<<<< HEAD
    "https://karashop.vercel.app",
=======
    "https://karashop-cm.vercel.app/",
    
>>>>>>> 1d4fd59a712753f4952914f8115a8c74ac5efd1d
]

# Allow cookies and credentialed requests
CORS_ALLOW_CREDENTIALS = True

# Never combine wildcard origins with credentials
CORS_ALLOW_ALL_ORIGINS = False

# Apply CORS to API endpoints
CORS_URLS_REGEX = r"^/api/.*$"


# ==========================================================
# CSRF TRUSTED ORIGINS
# ==========================================================

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
<<<<<<< HEAD
    "https://karashop.vercel.app",
=======
    "https://karashop-cm.vercel.app/",
>>>>>>> 1d4fd59a712753f4952914f8115a8c74ac5efd1d
]



SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

SECURE_SSL_REDIRECT = not DEBUG

SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
