import logging

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order

from .utils import (
    read_stored_file,
    add_watermark,
    build_pdf_response,
)


logger = logging.getLogger(__name__)


class OrderDownloadView(APIView):
    """
    GET /api/orders/download/<code>/

    Only the buyer who owns a paid order can download it.

    The original PDF is retrieved through Django storage,
    watermarked in memory and returned to the buyer.

    Download count is limited by order.max_downloads.
    """

    permission_classes = [
        permissions.IsAuthenticated,
    ]

    def get(self, request, code):

        with transaction.atomic():

            order = get_object_or_404(
                Order.objects.select_for_update().select_related(
                    "buyer",
                    "seller",
                    "product",
                ),
                code=code,
            )

            # --------------------------------------------------
            # CHECK BUYER OWNERSHIP
            # --------------------------------------------------

            if order.buyer_id != request.user.id:

                return Response(
                    {
                        "detail": "Accès interdit.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            # --------------------------------------------------
            # CHECK PAYMENT
            # --------------------------------------------------

            if order.status != "paid":

                return Response(
                    {
                        "detail": "Pay first on WhatsApp.",
                        "order_status": order.status,
                    },
                    status=status.HTTP_402_PAYMENT_REQUIRED,
                )

            # --------------------------------------------------
            # CHECK DOWNLOAD LIMIT
            # --------------------------------------------------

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

            product = order.product

            if not product.pdf_file:

                return Response(
                    {
                        "detail": "Le fichier PDF est introuvable.",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            # --------------------------------------------------
            # BUYER INFORMATION
            # --------------------------------------------------

            buyer = order.buyer

            profile = getattr(
                buyer,
                "profile",
                None,
            )

            buyer_name = (
                buyer.get_full_name().strip()
                or buyer.username
            )

            buyer_phone = (
                getattr(profile, "phone", "")
                or getattr(buyer, "phone", "")
                or ""
            )

            # --------------------------------------------------
            # READ ORIGINAL PDF FROM STORAGE
            # --------------------------------------------------

            try:

                original_pdf = read_stored_file(
                    product.pdf_file
                )

            except Exception:

                logger.exception(
                    "Could not retrieve original PDF for order %s",
                    order.code,
                )

                return Response(
                    {
                        "detail": (
                            "Impossible de récupérer le document "
                            "original depuis le stockage."
                        ),
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            # --------------------------------------------------
            # ADD WATERMARK TO EVERY PAGE
            # --------------------------------------------------

            try:

                watermarked_pdf = add_watermark(
                    pdf_file=original_pdf,
                    buyer_name=buyer_name,
                    buyer_phone=buyer_phone,
                    buyer_username=buyer.username,
                    order_code=order.code,
                )

                if not watermarked_pdf:

                    raise ValueError(
                        "Generated watermarked PDF is empty."
                    )

            except Exception:

                logger.exception(
                    "Watermark generation failed for order %s",
                    order.code,
                )

                return Response(
                    {
                        "detail": (
                            "Impossible de préparer le PDF "
                            "avec son filigrane."
                        ),
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            # --------------------------------------------------
            # PREPARE RESPONSE
            # --------------------------------------------------

            safe_title = (
                slugify(product.title)
                or "karashop-document"
            )

            filename = (
                f"{safe_title}_{order.code}.pdf"
            )

            try:

                pdf_response = build_pdf_response(
                    request=request,
                    pdf_bytes=watermarked_pdf,
                    filename=filename,
                    inline=False,
                )

            except Exception:

                logger.exception(
                    "Could not build download response for order %s",
                    order.code,
                )

                return Response(
                    {
                        "detail": "Impossible de préparer le téléchargement.",
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            # --------------------------------------------------
            # INCREMENT DOWNLOAD COUNT
            # --------------------------------------------------

            order.download_count += 1

            order.last_download_at = timezone.now()

            order.save(
                update_fields=[
                    "download_count",
                    "last_download_at",
                ]
            )

            current_count = order.download_count
            maximum_count = order.max_downloads

        # ------------------------------------------------------
        # RESPONSE HEADERS
        # ------------------------------------------------------

        pdf_response["X-KaraShop-Download-Count"] = str(
            current_count
        )

        pdf_response["X-KaraShop-Max-Downloads"] = str(
            maximum_count
        )

        return pdf_response