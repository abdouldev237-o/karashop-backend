from django.contrib.auth import get_user_model
from django.db.models import Sum

from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import Profile

from .models import Order, Product
from .order_serializers import OrderSerializer
from .order_views import user_is_seller


User = get_user_model()


class SellerDashboardView(APIView):
    """
    GET /api/dashboard/seller/

    Returns statistics for the logged-in seller.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_is_seller(request.user):
            raise PermissionDenied(
                "Only registered sellers can access this dashboard."
            )

        seller_orders = Order.objects.filter(seller=request.user)
        paid_orders = seller_orders.filter(status="paid")

        total_revenue = (
            paid_orders.aggregate(
                total=Sum("price_snapshot")
            )["total"]
            or 0
        )

        total_sales = paid_orders.count()

        total_products = Product.objects.filter(
            seller=request.user
        ).count()

        pending_orders = seller_orders.filter(
            status="pending"
        ).count()

        last_5_orders = (
            seller_orders
            .select_related("buyer", "seller", "product")
            .order_by("-created_at")[:5]
        )

        return Response(
            {
                "total_sales": total_sales,
                "total_revenue": total_revenue,
                "total_products": total_products,
                "pending_orders": pending_orders,
                "last_5_orders": OrderSerializer(
                    last_5_orders,
                    many=True,
                ).data,
                "commission_rate": 0,
                "seller_receives": total_revenue,
            },
            status=status.HTTP_200_OK,
        )


class AdminDashboardView(APIView):
    """
    GET /api/dashboard/admin/

    Returns global KaraShop statistics.
    """

    permission_classes = [
        permissions.IsAuthenticated,
        permissions.IsAdminUser,
    ]

    def get(self, request):
        paid_orders = Order.objects.filter(status="paid")

        total_revenue = (
            paid_orders.aggregate(
                total=Sum("price_snapshot")
            )["total"]
            or 0
        )

        total_paid_orders = paid_orders.count()

        last_10_orders = (
            Order.objects
            .select_related("buyer", "seller", "product")
            .order_by("-created_at")[:10]
        )

        return Response(
            {
                "total_users": User.objects.count(),

                "total_sellers": Profile.objects.filter(
                    is_seller=True
                ).count(),

                "total_products": Product.objects.count(),

                "total_approved": Product.objects.filter(
                    status="approved"
                ).count(),

                "total_pending_products": Product.objects.filter(
                    status="pending"
                ).count(),

                "total_orders": Order.objects.count(),

                "total_paid_orders": total_paid_orders,

                "total_revenue": total_revenue,

                "commission_rate": 0,

                "seller_payout_total": total_revenue,

                "last_10_orders": OrderSerializer(
                    last_10_orders,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )