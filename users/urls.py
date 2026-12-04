from django.urls import path

from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    RegisterView,
    LoginView,
    MeView,
    ProfileMeView,
)


urlpatterns = [

    # ======================================================
    # AUTHENTICATION
    # ======================================================

    path(

        "auth/register/",

        RegisterView.as_view(),

        name="register",

    ),

    path(

        "auth/login/",

        LoginView.as_view(),

        name="login",

    ),

    path(

        "auth/refresh/",

        TokenRefreshView.as_view(),

        name="token-refresh",

    ),

    path(

        "auth/me/",

        MeView.as_view(),

        name="current-user",

    ),


    # ======================================================
    # PROFILE
    # ======================================================

    path(

        "profile/me/",

        ProfileMeView.as_view(),

        name="current-profile",

    ),

]