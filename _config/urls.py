from django.contrib import admin

from django.urls import path, include

from django.conf import settings

from django.conf.urls.static import static

from rest_framework.permissions import AllowAny

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

from .views import home, health


# ==========================================================
# KARA SHOP ROOT URL CONFIGURATION
# ==========================================================

urlpatterns = [

    path("", home, name="home"),
    path("api/health/", health, name="health"),

    # ------------------------------------------------------
    # DJANGO ADMIN
    # ------------------------------------------------------

    path(

        "admin/",

        admin.site.urls,

    ),

    # ------------------------------------------------------
    # API DOCUMENTATION
    # ------------------------------------------------------

    path(

        "api/schema/",

        SpectacularAPIView.as_view(

            permission_classes=[AllowAny]

        ),

        name="schema",

    ),

    path(

        "api/docs/",

        SpectacularSwaggerView.as_view(

            url_name="schema"

        ),

        name="swagger-ui",

    ),

    # ------------------------------------------------------
    # USERS: AUTHENTICATION + PROFILE
    # ------------------------------------------------------

    path(

        "api/",

        include("users.urls"),

    ),

    # ------------------------------------------------------
    # APP: CATEGORIES + PRODUCTS + FUTURE FEATURES
    # ------------------------------------------------------

    path(

        "api/",

        include("app.urls"),

    ),
    # ------------------------------------------------------
    # APP: Orders, downloads, dashboards and admin API routes
    # ------------------------------------------------------

    path(
        "api/", 
        include("app.order_urls")
    ),

]


# ==========================================================
# MEDIA FILES DURING DEVELOPMENT
# ==========================================================

if settings.DEBUG:

    urlpatterns += static(

        settings.MEDIA_URL,

        document_root=settings.MEDIA_ROOT,

    )