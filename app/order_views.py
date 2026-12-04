import re
from datetime import datetime
from io import BytesIO
from urllib.parse import quote

from django.db import transaction
from django.db.models import F
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify

from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import JSONParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order, Product
from .order_serializers import (
    BuyerPaymentSubmissionSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    ProductRejectSerializer,
)
from .utils import add_watermark


def user_is_seller(user):
    """
    Safely checks whether the logged-in user has a seller profile.
    """
    profile = getattr(user, "profile", None)

    return bool(profile and profile.is_seller)


def get_user_phone(user):
    """
    Returns a user's preferred phone number.

    Priority:
    1. Profile MoMo number
    2. Profile phone
    3. User phone
    """
    profile = getattr(user, "profile", None)

    if profile:
        momo_number = getattr(profile, "momo_number", "")
        profile_phone = getattr(profile, "phone", "")

        if momo_number:
            return str(momo_number)

        if profile_phone:
            return str(profile_phone)

    return str(getattr(user, "phone", "") or "")


def normalize_whatsapp_number(number):
    """
    WhatsApp wa.me URLs require the international phone number
    without the plus sign or spaces.
    """
    return re.sub(r"\D", "", str(number or ""))


def get_order_queryset():
    return Order.objects.select_related(
        "buyer",
        "seller",
        "product",
        "product__category",
    )


class OrderCreateView(APIView):
    """
    POST /api/orders/create/

    Creates a pending order for an approved product.
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser]

    def post(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data["product_id"]

        with transaction.atomic():
            product = (
                Product.objects.select_for_update()
                .select_related("seller", "category")
                .filter(
                    id=product_id,
                    status="approved",
                    category__is_active=True,
                )
                .first()
            )

            if product is None:
                return Response(
                    {
                        "detail": (
                            "Product not found or it is not available "
                            "for purchase."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            if product.seller_id == request.user.id:
                return Response(
                    {
                        "detail": "You cannot purchase your own product."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            existing_order = Order.objects.filter(
                buyer=request.user,
                product=product,
                status__in=["pending", "paid"],
            ).first()

            if existing_order:
                return Response(
                    {
                        "detail": (
                            "You already have a pending or paid order "
                            "for this product."
                        ),
                        "order_code": existing_order.code,
                        "order_status": existing_order.status,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            seller_number = get_user_phone(product.seller)
            whatsapp_number = normalize_whatsapp_number(seller_number)

            if not whatsapp_number:
                return Response(
                    {
                        "detail": (
                            "This seller has not configured a phone "
                            "or Mobile Money number."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order = Order.objects.create(
                buyer=request.user,
                seller=product.seller,
                product=product,
                price_snapshot=product.price,
                status="pending",
            )

            message = (
                f"Bonjour, je veux acheter {product.title} "
                f"- {order.price_snapshot} FCFA "
                f"- Code {order.code} "
                f"- KaraShop."
            )

            whatsapp_link = (
                f"https://wa.me/{whatsapp_number}"
                f"?text={quote(message, safe='')}"
            )

            order.whatsapp_link = whatsapp_link
            order.save(update_fields=["whatsapp_link"])

        order = get_order_queryset().get(pk=order.pk)

        return Response(
            {
                "message": "Order created successfully.",
                "order": OrderSerializer(order).data,
                "whatsapp_link": order.whatsapp_link,
            },
            status=status.HTTP_201_CREATED,
        )


class MyOrdersView(generics.ListAPIView):
    """
    GET /api/orders/my/

    Returns the logged-in buyer's orders.
    """

    permission_classes = [permissions.IsAuthenticated]
    queryset = Order.objects.none()
    serializer_class = OrderSerializer

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()

        user = self.request.user

        if not user.is_authenticated:
            return Order.objects.none()

        return Order.objects.filter(
            buyer=user
        ).select_related(
            "product",
            "seller",
        ).order_by(
            "-created_at"
        )


class OrderDetailView(APIView):
    """
    GET /api/orders/<code>/

    The buyer or the seller attached to the order can view it.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, code):
        order = get_object_or_404(
            get_order_queryset(),
            code=code,
        )

        is_buyer = order.buyer_id == request.user.id
        is_seller = order.seller_id == request.user.id
        is_admin = request.user.is_staff

        if not (is_buyer or is_seller or is_admin):
            raise PermissionDenied(
                "You do not have permission to view this order."
            )

        return Response(OrderSerializer(order).data)


class BuyerPaymentSubmissionView(APIView):
    """
    POST /api/orders/<code>/confirm-payment/

    The buyer submits their Mobile Money transaction reference.
    This does NOT mark the order as paid.
    """

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser]

    def post(self, request, code):
        serializer = BuyerPaymentSubmissionSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                code=code,
            )

            if order.buyer_id != request.user.id:
                raise PermissionDenied(
                    "Only the buyer can submit payment information."
                )

            if order.status != "pending":
                return Response(
                    {
                        "detail": (
                            "Payment information can only be submitted "
                            "for pending orders."
                        ),
                        "order_status": order.status,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order.momo_code = serializer.validated_data["momo_code"]
            order.save(update_fields=["momo_code"])

        return Response(
            {
                "message": (
                    "Payment sent, seller will confirm."
                ),
                "order": OrderSerializer(
                    get_order_queryset().get(pk=order.pk)
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class BuyerCancelOrderView(APIView):
    """
    POST /api/orders/<code>/cancel/

    A buyer can cancel only their own pending order.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, code):
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                code=code,
            )

            if order.buyer_id != request.user.id:
                raise PermissionDenied(
                    "Only the buyer can cancel this order."
                )

            if order.status != "pending":
                return Response(
                    {
                        "detail": (
                            "Only pending orders can be cancelled."
                        ),
                        "order_status": order.status,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order.status = "cancelled"
            order.save(update_fields=["status"])

        return Response(
            {
                "message": "Order cancelled successfully.",
                "order": OrderSerializer(
                    get_order_queryset().get(pk=order.pk)
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class SellerOrdersView(generics.ListAPIView):
    """
    GET /api/orders/seller/

    Returns orders belonging to the logged-in seller.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrderSerializer
    queryset = Order.objects.none()

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()

        user = self.request.user

        if not user.is_authenticated:
            return Order.objects.none()

        profile = getattr(user, "profile", None)

        if not profile or not profile.is_seller:
            return Order.objects.none()

        return Order.objects.filter(
        seller=user
        ).select_related(
            "buyer",
            "product",
        ).order_by(
            "-created_at"
        )


class SellerConfirmOrderView(APIView):
    """
    POST /api/orders/<code>/confirm/

    Seller or admin confirms a pending order.
    The product sales_count is incremented exactly once.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, code):
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update().select_related(
                    "product",
                    "seller",
                    "buyer",
                ),
                code=code,
            )

            is_seller_owner = order.seller_id == request.user.id
            is_admin = request.user.is_staff

            if not (is_seller_owner or is_admin):
                raise PermissionDenied(
                    "Only the seller or an administrator can confirm "
                    "this order."
                )

            if order.status != "pending":
                return Response(
                    {
                        "detail": (
                            "Only pending orders can be confirmed."
                        ),
                        "order_status": order.status,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order.status = "paid"
            order.paid_at = timezone.now()
            order.save(
                update_fields=[
                    "status",
                    "paid_at",
                ]
            )

            Product.objects.filter(
                pk=order.product_id
            ).update(
                sales_count=F("sales_count") + 1
            )

        order = get_order_queryset().get(pk=order.pk)

        return Response(
            {
                "message": "Payment confirmed successfully.",
                "order": OrderSerializer(order).data,
            },
            status=status.HTTP_200_OK,
        )


class SellerRejectOrderView(APIView):
    """
    POST /api/orders/<code>/reject/

    Seller or admin rejects a pending order.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, code):
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                code=code,
            )

            is_seller_owner = order.seller_id == request.user.id
            is_admin = request.user.is_staff

            if not (is_seller_owner or is_admin):
                raise PermissionDenied(
                    "Only the seller or an administrator can reject "
                    "this order."
                )

            if order.status != "pending":
                return Response(
                    {
                        "detail": (
                            "Only pending orders can be rejected."
                        ),
                        "order_status": order.status,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            order.status = "cancelled"
            order.save(update_fields=["status"])

        return Response(
            {
                "message": "Order rejected successfully.",
                "order": OrderSerializer(
                    get_order_queryset().get(pk=order.pk)
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminOrdersView(generics.ListAPIView):
    """
    GET /api/admin/orders/

    Lists all KaraShop orders. Staff users only.
    """

    permission_classes = [
        permissions.IsAuthenticated,
        permissions.IsAdminUser,
    ]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return get_order_queryset().order_by("-created_at")


class AdminApproveProductView(APIView):
    """
    PATCH /api/admin/products/<id>/approve/

    Approves a pending or rejected product.
    """

    permission_classes = [
        permissions.IsAuthenticated,
        permissions.IsAdminUser,
    ]

    def patch(self, request, pk):
        with transaction.atomic():
            product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=pk,
            )

            product.status = "approved"
            product.rejection_reason = ""
            product.save(
                update_fields=[
                    "status",
                    "rejection_reason",
                    "updated_at",
                ]
            )

        return Response(
            {
                "message": "Product approved successfully.",
                "product_id": product.id,
                "status": product.status,
            },
            status=status.HTTP_200_OK,
        )


class AdminRejectProductView(APIView):
    """
    PATCH /api/admin/products/<id>/reject/

    Rejects a product and stores the rejection reason.
    """

    permission_classes = [
        permissions.IsAuthenticated,
        permissions.IsAdminUser,
    ]
    parser_classes = [JSONParser]

    def patch(self, request, pk):
        serializer = ProductRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            product = get_object_or_404(
                Product.objects.select_for_update(),
                pk=pk,
            )

            product.status = "rejected"
            product.rejection_reason = (
                serializer.validated_data["rejection_reason"]
            )

            product.save(
                update_fields=[
                    "status",
                    "rejection_reason",
                    "updated_at",
                ]
            )

        return Response(
            {
                "message": "Product rejected successfully.",
                "product_id": product.id,
                "status": product.status,
                "rejection_reason": product.rejection_reason,
            },
            status=status.HTTP_200_OK,
        )


class OrderDownloadView(APIView):
    """
    GET /api/orders/download/<code>/

    Downloads a personalized watermarked PDF.

    Rules:
    - Only the buyer can download.
    - The order must be paid.
    - Maximum 3 downloads.
    - Every page receives the KaraShop watermark.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, code):
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update().select_related(
                    "buyer",
                    "buyer__profile",
                    "product",
                ),
                code=code,
            )

            if order.buyer_id != request.user.id:
                raise PermissionDenied(
                    "You are not allowed to download this order."
                )

            if order.status != "paid":
                return Response(
                    {
                        "detail": "Pay first on WhatsApp.",
                        "order_status": order.status,
                    },
                    status=status.HTTP_402_PAYMENT_REQUIRED,
                )

            if order.download_count >= order.max_downloads:
                return Response(
                    {
                        "detail": (
                            "Download limit reached "
                            f"({order.download_count}/"
                            f"{order.max_downloads})."
                        ),
                        "download_count": order.download_count,
                        "max_downloads": order.max_downloads,
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if not order.product.pdf_file:
                return Response(
                    {
                        "detail": "The PDF file is currently unavailable."
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            try:
                order.product.pdf_file.open("rb")
                try:
                    original_pdf = order.product.pdf_file.read()
                finally:
                    order.product.pdf_file.close()

                buyer = order.buyer
                buyer_name = (
                    buyer.get_full_name().strip()
                    or buyer.username
                )
                buyer_phone = get_user_phone(buyer)

                watermarked_pdf = add_watermark(
                    pdf_file=original_pdf,
                    buyer_name=buyer_name,
                    buyer_phone=buyer_phone,
                    buyer_username=buyer.username,
                    order_code=order.code,
                )

            except Exception:
                return Response(
                    {
                        "detail": (
                            "The PDF could not be prepared for download. "
                            "Please contact support."
                        )
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            order.download_count += 1
            order.last_download_at = timezone.now()
            order.save(
                update_fields=[
                    "download_count",
                    "last_download_at",
                ]
            )

            safe_title = slugify(order.product.title) or "karashop-product"
            filename = f"{safe_title}_{order.code}.pdf"

        response = FileResponse(
            BytesIO(watermarked_pdf),
            as_attachment=True,
            filename=filename,
            content_type="application/pdf",
        )

        response["X-KaraShop-Download-Count"] = str(
            order.download_count
        )
        response["X-KaraShop-Max-Downloads"] = str(
            order.max_downloads
        )

        return response