from django.urls import path

from .order_views import (
    AdminApproveProductView,
    AdminOrdersView,
    AdminRejectProductView,
    BuyerCancelOrderView,
    BuyerPaymentSubmissionView,
    MyOrdersView,
    OrderCreateView,
    OrderDetailView,
    # OrderDownloadView,
    SellerConfirmOrderView,
    SellerOrdersView,
    SellerRejectOrderView,
)

from .pdf_views import OrderDownloadView

from .dashboard import (
    AdminDashboardView,
    SellerDashboardView,
)


urlpatterns = [
    # -----------------------------------------------------
    # ORDERS - BUYER
    # -----------------------------------------------------

    path(
        "orders/create/",
        OrderCreateView.as_view(),
        name="order-create",
    ),

    path(
        "orders/my/",
        MyOrdersView.as_view(),
        name="my-orders",
    ),

    path(
        "orders/<str:code>/confirm-payment/",
        BuyerPaymentSubmissionView.as_view(),
        name="order-confirm-payment-submission",
    ),

    path(
        "orders/<str:code>/cancel/",
        BuyerCancelOrderView.as_view(),
        name="order-cancel",
    ),

    path(
        "orders/download/<str:code>/",
        OrderDownloadView.as_view(),
        name="order-download",
    ),

    # -----------------------------------------------------
    # ORDERS - SELLER
    # -----------------------------------------------------

    path(
        "orders/seller/",
        SellerOrdersView.as_view(),
        name="seller-orders",
    ),

    path(
        "orders/<str:code>/confirm/",
        SellerConfirmOrderView.as_view(),
        name="seller-confirm-order",
    ),

    path(
        "orders/<str:code>/reject/",
        SellerRejectOrderView.as_view(),
        name="seller-reject-order",
    ),

    # -----------------------------------------------------
    # ORDER DETAIL
    # Keep this after the more specific order routes.
    # -----------------------------------------------------

    path(
        "orders/<str:code>/",
        OrderDetailView.as_view(),
        name="order-detail",
    ),

    # -----------------------------------------------------
    # ADMIN - PRODUCT MODERATION
    # -----------------------------------------------------

    path(
        "admin/products/<int:pk>/approve/",
        AdminApproveProductView.as_view(),
        name="admin-approve-product",
    ),

    path(
        "admin/products/<int:pk>/reject/",
        AdminRejectProductView.as_view(),
        name="admin-reject-product",
    ),

    # -----------------------------------------------------
    # ADMIN - ORDERS
    # -----------------------------------------------------

    path(
        "admin/orders/",
        AdminOrdersView.as_view(),
        name="admin-orders",
    ),

    # -----------------------------------------------------
    # DASHBOARDS
    # -----------------------------------------------------

    path(
        "dashboard/seller/",
        SellerDashboardView.as_view(),
        name="seller-dashboard",
    ),

    path(
        "dashboard/admin/",
        AdminDashboardView.as_view(),
        name="admin-dashboard",
    ),
]