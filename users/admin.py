from django.contrib import admin

from django.contrib.auth.admin import UserAdmin

from .models import User, Profile


# ==========================================================
# CUSTOM USER ADMIN
# ==========================================================

@admin.register(User)

class CustomUserAdmin(UserAdmin):

    list_display = [

        "id",

        "username",

        "email",

        "phone",

        "is_staff",

        "is_active",

        "date_joined",

    ]

    list_filter = [

        "is_staff",

        "is_superuser",

        "is_active",

    ]

    search_fields = [

        "username",

        "email",

        "phone",

    ]

    ordering = [

        "-date_joined",

    ]

    # Add phone to the standard Django user fields
    fieldsets = UserAdmin.fieldsets + (

        (

            "KaraShop Information",

            {

                "fields": (

                    "phone",

                )

            },

        ),

    )

    # Fields required when creating a new user in Django Admin
    add_fieldsets = UserAdmin.add_fieldsets + (

        (

            "KaraShop Information",

            {

                "classes": (

                    "wide",

                ),

                "fields": (

                    "email",

                    "phone",

                ),

            },

        ),

    )


# ==========================================================
# PROFILE ADMIN
# ==========================================================

@admin.register(Profile)

class ProfileAdmin(admin.ModelAdmin):

    list_display = [

        "id",

        "user",

        "phone",

        "momo_number",

        "momo_name",

        "is_seller",

        "created_at",

    ]

    list_filter = [

        "is_seller",

        "created_at",

    ]

    search_fields = [

        "user__username",

        "user__email",

        "phone",

        "momo_number",

        "momo_name",

    ]

    readonly_fields = [

        "created_at",

        "updated_at",

    ]