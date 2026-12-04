from django.conf import settings
from django.shortcuts import render
from django.http import JsonResponse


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

def health(request):
    return JsonResponse({
        "status":"OK",
        "message":"KaraShop Backend is running",
        "author":"Abdoulwahab Oumar",
        "developer":"Abdoulwahab Oumar",
        "whatsapp_phone_number":"+237 6 93 14 92 22"
    })    