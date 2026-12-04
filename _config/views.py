from django.conf import settings
from django.shortcuts import render


def home(request):
    """
    Public landing page for the KaraShop backend.
    """

    context = {
        "project_name": "KaraShop",
        "frontend_url": getattr(
            settings,
            "FRONTEND_URL",
            "",
        ),
        "api_url": request.build_absolute_uri("/api/"),
        "health_url": request.build_absolute_uri(
            "/api/health/"
        ),
        "admin_url": request.build_absolute_uri(
            "/admin/"
        ),
    }

    return render(
        request,
        "home.html",
        context,
    )