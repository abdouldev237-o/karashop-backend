from django.contrib import admin

from .models import Category, Product, Order


# ==========================================================
# CATEGORY ADMIN
# ==========================================================

@admin.register(Category)

class CategoryAdmin(admin.ModelAdmin):

    list_display = [

        "id",

        "name",

        "slug",

        "icon",

        "is_active",

        "sort_order",

        "created_at",

    ]

    list_filter = [

        "is_active",

        "created_at",

    ]

    search_fields = [

        "name",

        "slug",

    ]

    ordering = [

        "sort_order",

        "name",

    ]

    readonly_fields = [

        "created_at",

    ]

    fields = [

        "name",

        "slug",

        "icon",

        "is_active",

        "sort_order",

        "created_at",

    ]


# ==========================================================
# PRODUCT ADMIN
# ==========================================================

@admin.register(Product)

class ProductAdmin(admin.ModelAdmin):

    # ------------------------------------------------------
    # PRODUCT TABLE
    # ------------------------------------------------------

    list_display = [

        "id",

        "title",

        "seller",

        "category",

        "price",

        "status",

        "sales_count",

        "is_featured",

        "created_at",
        "preview_url"

    ]

    # ------------------------------------------------------
    # QUICK STATUS MODIFICATION
    # ------------------------------------------------------

    list_editable = [

        "status",

    ]

    # ------------------------------------------------------
    # FILTERS
    # ------------------------------------------------------

    list_filter = [

        "status",

        "category",

        "language",

        "is_featured",

        "created_at",

    ]

    # ------------------------------------------------------
    # SEARCH
    # ------------------------------------------------------

    search_fields = [

        "title",

        "description",

        "seller__username",

        "seller__email",

        "slug",

    ]

    # ------------------------------------------------------
    # ORDERING
    # ------------------------------------------------------

    ordering = [

        "-created_at",

    ]

    # ------------------------------------------------------
    # FIELDS THAT MUST NOT BE EDITED MANUALLY
    # ------------------------------------------------------

    readonly_fields = [

        "slug",

        "pages_count",

        "views",

        "sales_count",

        "created_at",

        "updated_at",

    ]

    # ------------------------------------------------------
    # PRODUCT FORM
    # ------------------------------------------------------

    fieldsets = (

        (

            "Product Information",

            {

                "fields": (

                    "seller",

                    "category",

                    "title",

                    "slug",

                    "description",

                    "language",

                )

            },

        ),

        (

            "Pricing",

            {

                "fields": (

                    "price",

                    "old_price",

                )

            },

        ),

        (

            "Product Files",

            {

                "fields": (

                    "cover",

                    "pdf_file",

                    "preview_file",

                    "pages_count",

                )

            },

        ),

        (

            "Moderation",

            {

                "fields": (

                    "status",

                    "is_featured",

                    "rejection_reason",

                )

            },

        ),

        (

            "Statistics",

            {

                "fields": (

                    "views",

                    "sales_count",

                    "created_at",

                    "updated_at",

                )

            },

        ),

    )

    # ------------------------------------------------------
    # APPROVE SELECTED PRODUCTS
    # ------------------------------------------------------

    actions = [

        "approve_selected_products",

    ]

    @admin.action(
        description="Approve selected products"
    )

    def approve_selected_products(self, request, queryset):

        updated = queryset.update(

            status=Product.Status.APPROVED,

            rejection_reason="",

        )

        self.message_user(

            request,

            f"{updated} product(s) approved successfully.",

        )



@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "buyer",
        "seller",
        "product",
        "price_snapshot",
        "status",
        "momo_code",
        "download_count",
        "created_at",
        "paid_at",
    )

    list_filter = (
        "status",
        "created_at",
        "paid_at",
    )

    search_fields = (
        "code",
        "buyer__username",
        "seller__username",
        "product__title",
        "momo_code",
    )

    readonly_fields = (
        "code",
        "buyer",
        "seller",
        "product",
        "price_snapshot",
        "whatsapp_link",
        "download_count",
        "max_downloads",
        "last_download_at",
        "created_at",
        "paid_at",
    )

    ordering = ("-created_at",)

    list_per_page = 30        