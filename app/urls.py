from django.urls import path

from .views import (
    CategoryListView,
    ProductListCreateView,
    ProductMyListView,
    ProductManageView,
    ProductDetailView,
    ProductPreviewView,
)
from .pdf_views import (
    OrderDownloadView,
)


urlpatterns = [
    path(
    "products/<slug:slug>/preview/",
    ProductPreviewView.as_view(),
    name="product-preview",
),

path(
    "orders/download/<str:code>/",
    OrderDownloadView.as_view(),
    name="order-download",
),

    # ======================================================
    # CATEGORIES
    # ======================================================

    path(

        "categories/",

        CategoryListView.as_view(),

        name="category-list",

    ),

    # ======================================================
    # SELLER'S PRODUCTS
    # IMPORTANT: PLACE BEFORE THE SLUG ROUTE
    # ======================================================

    path(

        "products/my/",

        ProductMyListView.as_view(),

        name="my-products",

    ),

    # ======================================================
    # CREATE AND LIST PRODUCTS
    # GET  /api/products/
    # POST /api/products/
    # ======================================================

    path(

        "products/",

        ProductListCreateView.as_view(),

        name="product-list-create",

    ),

    # ======================================================
    # PRODUCT PREVIEW
    # GET /api/products/<slug>/preview/
    # ======================================================

    path(

        "products/<slug:slug>/preview/",

        ProductPreviewView.as_view(),

        name="product-preview",

    ),

    # ======================================================
    # UPDATE AND DELETE PRODUCT BY ID
    # PATCH  /api/products/<id>/
    # DELETE /api/products/<id>/
    # ======================================================

    path(

        "products/<int:pk>/",

        ProductManageView.as_view(),

        name="product-manage",

    ),

    # ======================================================
    # PUBLIC PRODUCT DETAIL
    # GET /api/products/<slug>/
    # ======================================================

    path(

        "products/<slug:slug>/",

        ProductDetailView.as_view(),

        name="product-detail",

    ),

]