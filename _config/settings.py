from pathlib import Path
from datetime import timedelta

from decouple import config, Csv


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
    default="*",
    cast=Csv(),
)


# ==========================================================
# INSTALLED APPLICATIONS
# ==========================================================

INSTALLED_APPS = [

    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party applications
    "rest_framework",
    "corsheaders",
    "django_filters",
    "drf_spectacular",
    "cloudinary",
    

    # KaraShop applications
    "users.apps.UsersConfig",
    "app.apps.AppConfig",
]


# ==========================================================
# MIDDLEWARE
# ==========================================================

MIDDLEWARE = [

    "django.middleware.security.SecurityMiddleware",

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

        "DIRS": ['templates'],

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
import dj_database_url
DATABASE_URL = config("DATABASE_URL", default="")
# DATABASES = {
#         "default": dj_database_url.parse(
#             DATABASE_URL,
#             conn_max_age=0,
#             ssl_require=True
#         )
#     }

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=0,
            ssl_require=True
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",

            "NAME": BASE_DIR / "db.sqlite3",
        }
    }



import cloudinary
import cloudinary.uploader
import cloudinary.api

cloudinary.config(
    cloud_name=config("CLOUDINARY_NAME"),
    api_key=config("CLOUD_API_KEY"),
    api_secret=config("CLOUD_API_KEY"),
    secure=True
) 
DEFAULT_FILE_STORAGE = "cloudinary_storage.storage.MediaCloudinaryStorage"

STORAGES = {
    "default":{
        "BACKEND":"cloudinary_storage.storage.MediaCloudinaryStorage"
    },
    "staticfiles":{
        "BACKEND":"whitenoise.storage.CompressedManifestStaticFilesStorage"
    }
}

CLOUDINARY_STORAGE= {
    "CLOUD_NAME":config("CLOUDINARY_NAME"),
    "API_KEY":config("CLOUD_API_KEY"),
    "API_SECRET":config("CLOUD_SECRET_KEY")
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

STATIC_URL = "static/"
STATICFILES_DIRS = [ BASE_DIR / "static" ]
STATIC_ROOT = BASE_DIR / "staticfiles"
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



CORS_ALLOW_ALL_ORIGINS = config(
    "CORS_ALLOW_ALL_ORIGINS",
    default=False,
    cast=bool,
)

if DEBUG:
    CORS_ALLOW_CREDENTIALS = True
else:
    CORS_ALLOWED_ORIGINS = [
        "localhost:5173",
        "karashop-backend.vercel.app"
    ]
