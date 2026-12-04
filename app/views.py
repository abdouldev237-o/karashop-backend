import logging

from django.apps import apps
from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.http import HttpResponseRedirect
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.exceptions import (
    PermissionDenied,
    NotFound,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Product

from .utils import (
    inspect_pdf,
    save_product_preview,
    read_stored_file,
    build_pdf_response,
    get_cloudinary_delivery_url,
)

from .serializers import (
    CategorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductCreateSerializer,
    ProductOwnerSerializer,
)


logger = logging.getLogger(__name__)


# ==========================================================
# CATEGORY LIST
# GET /api/categories/
# ==========================================================

class CategoryListView(ListAPIView):

    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):

        return Category.objects.filter(
            is_active=True,
        ).order_by(
            "sort_order",
            "name",
        )


# ==========================================================
# DELETE PRODUCT FILES
# ==========================================================

def delete_product_files(product):
    """
    Remove cover, original PDF and preview from their
    respective configured Django storage backends.
    """

    files = [
        product.cover,
        product.pdf_file,
        product.preview_file,
    ]

    for file_field in files:

        if not file_field:
            continue

        try:

            file_field.storage.delete(
                file_field.name
            )

        except Exception:

            logger.exception(
                "Could not delete product file: %s",
                file_field.name,
            )


# ==========================================================
# CHECK WHETHER PRODUCT HAS PAID ORDERS
# ==========================================================

def product_has_paid_orders(product):
    """
    Resolve Order dynamically from the app application.
    """

    try:

        Order = apps.get_model(
            "app",
            "Order",
        )

    except LookupError:

        return False

    return Order.objects.filter(
        product=product,
        status="paid",
    ).exists()


# ==========================================================
# PUBLIC PRODUCT LIST + SELLER PRODUCT CREATION
#
# GET  /api/products/
# POST /api/products/
# ==========================================================

class ProductListCreateView(ListAPIView):

    serializer_class = ProductListSerializer

    # ------------------------------------------------------
    # PERMISSIONS
    # ------------------------------------------------------

    def get_permissions(self):

        if self.request.method == "POST":
            return [IsAuthenticated()]

        return [AllowAny()]

    # ------------------------------------------------------
    # PUBLIC PRODUCT QUERYSET
    # ------------------------------------------------------

    def get_queryset(self):

        queryset = Product.objects.filter(
            status=Product.Status.APPROVED,
            category__is_active=True,
        ).select_related(
            "seller",
            "category",
        )

        params = self.request.query_params

        # --------------------------------------------------
        # SEARCH
        # ?search=business plan
        # --------------------------------------------------

        search = params.get(
            "search",
            "",
        ).strip()

        if search:

            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
            )

        # --------------------------------------------------
        # CATEGORY
        # --------------------------------------------------

        category = params.get(
            "category",
            "",
        ).strip()

        if category:

            if category.isdigit():

                queryset = queryset.filter(
                    category_id=int(category)
                )

            else:

                queryset = queryset.filter(
                    category__slug=category
                )

        # --------------------------------------------------
        # MINIMUM PRICE
        # --------------------------------------------------

        min_price = params.get("min_price")

        if min_price not in (None, ""):

            try:

                min_price = int(min_price)

                if min_price < 0:
                    raise ValueError

            except (TypeError, ValueError):

                raise ValidationError({
                    "min_price": (
                        "Enter a valid non-negative integer."
                    )
                })

            queryset = queryset.filter(
                price__gte=min_price
            )

        # --------------------------------------------------
        # MAXIMUM PRICE
        # --------------------------------------------------

        max_price = params.get("max_price")

        if max_price not in (None, ""):

            try:

                max_price = int(max_price)

                if max_price < 0:
                    raise ValueError

            except (TypeError, ValueError):

                raise ValidationError({
                    "max_price": (
                        "Enter a valid non-negative integer."
                    )
                })

            queryset = queryset.filter(
                price__lte=max_price
            )

        # --------------------------------------------------
        # VALIDATE PRICE RANGE
        # --------------------------------------------------

        if (
            min_price not in (None, "")
            and max_price not in (None, "")
            and int(min_price) > int(max_price)
        ):

            raise ValidationError({
                "price": (
                    "min_price cannot be greater than max_price."
                )
            })

        # --------------------------------------------------
        # LANGUAGE
        # --------------------------------------------------

        language = params.get(
            "language",
            "",
        ).strip()

        if language:

            queryset = queryset.filter(
                language__iexact=language
            )

        # --------------------------------------------------
        # SORTING
        # --------------------------------------------------

        sort = params.get(
            "sort",
            "newest",
        ).strip()

        sorting_options = {

            "newest": [
                "-created_at",
            ],

            "price_low": [
                "price",
                "-created_at",
            ],

            "price_high": [
                "-price",
                "-created_at",
            ],

            "best_selling": [
                "-sales_count",
                "-created_at",
            ],

        }

        if sort not in sorting_options:

            raise ValidationError({
                "sort": (
                    "Choose newest, price_low, "
                    "price_high or best_selling."
                )
            })

        return queryset.order_by(
            *sorting_options[sort]
        )

    # ------------------------------------------------------
    # SERIALIZER
    # ------------------------------------------------------

    def get_serializer_class(self):

        if self.request.method == "POST":
            return ProductCreateSerializer

        return ProductListSerializer

    # ------------------------------------------------------
    # CREATE PRODUCT
    # ------------------------------------------------------

    def post(self, request, *args, **kwargs):

        profile = getattr(
            request.user,
            "profile",
            None,
        )

        if not profile or not profile.is_seller:

            raise PermissionDenied(
                "Only registered sellers can upload products."
            )

        serializer = ProductCreateSerializer(
            data=request.data,
            context={
                "request": request,
            },
        )

        serializer.is_valid(
            raise_exception=True
        )

        uploaded_pdf = serializer.validated_data.get(
            "pdf_file"
        )

        if not uploaded_pdf:

            raise ValidationError({
                "pdf_file": "A PDF file is required."
            })

        # --------------------------------------------------
        # INSPECT PDF
        # --------------------------------------------------

        page_count, preview_bytes = inspect_pdf(
            uploaded_pdf,
            generate_preview=True,
        )

        # --------------------------------------------------
        # SAVE PRODUCT AND PREVIEW
        # --------------------------------------------------

        with transaction.atomic():

            product = serializer.save(
                seller=request.user,
                status=Product.Status.PENDING,
                pages_count=page_count,
            )

            # This is imported from utils.py.
            # It uses the storage configured on preview_file.
            save_product_preview(
                product,
                preview_bytes,
            )

        response_serializer = ProductOwnerSerializer(
            product,
            context={
                "request": request,
            },
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


# ==========================================================
# PUBLIC PRODUCT DETAIL
# GET /api/products/<slug>/
# ==========================================================

class ProductDetailView(RetrieveAPIView):

    serializer_class = ProductDetailSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"

    def get_queryset(self):

        return Product.objects.filter(
            status=Product.Status.APPROVED,
            category__is_active=True,
        ).select_related(
            "seller",
            "category",
        )

    # ------------------------------------------------------
    # COUNT PRODUCT VIEWS
    # ONCE PER BROWSER FOR 30 DAYS
    # ------------------------------------------------------

    def retrieve(self, request, *args, **kwargs):

        product = self.get_object()

        cookie_name = (
            f"karashop_product_view_{product.pk}"
        )

        already_counted = request.get_signed_cookie(
            cookie_name,
            default=None,
            salt="karashop-product-view",
        )

        if not already_counted:

            Product.objects.filter(
                pk=product.pk,
            ).update(
                views=F("views") + 1,
            )

            product.refresh_from_db(
                fields=["views"]
            )

        serializer = self.get_serializer(product)

        response = Response(
            serializer.data
        )

        if not already_counted:

            response.set_signed_cookie(
                cookie_name,
                "counted",
                salt="karashop-product-view",
                max_age=60 * 60 * 24 * 30,
                httponly=True,
                secure=request.is_secure(),
                samesite=(
                    "None"
                    if request.is_secure()
                    else "Lax"
                ),
                path="/",
            )

        return response


# ==========================================================
# SELLER'S PRODUCTS
# GET /api/products/my/
# ==========================================================

class ProductMyListView(ListAPIView):

    serializer_class = ProductOwnerSerializer
    permission_classes = [IsAuthenticated]
    queryset = Product.objects.none()

    def list(self, request, *args, **kwargs):

        profile = getattr(
            request.user,
            "profile",
            None,
        )

        if not profile or not profile.is_seller:

            raise PermissionDenied(
                "Only sellers can access their products."
            )

        return super().list(
            request,
            *args,
            **kwargs,
        )

    def get_queryset(self):

        if getattr(self, "swagger_fake_view", False):
            return Product.objects.none()

        user = self.request.user

        if not user.is_authenticated:
            return Product.objects.none()

        profile = getattr(user, "profile", None)

        if not profile or not profile.is_seller:
            return Product.objects.none()

        return Product.objects.filter(
            seller=user
        ).select_related(
            "seller",
            "category",
        ).order_by(
            "-created_at"
        )


# ==========================================================
# PRODUCT UPDATE / DELETE
#
# PATCH  /api/products/<id>/
# DELETE /api/products/<id>/
# ==========================================================

class ProductManageView(APIView):

    permission_classes = [IsAuthenticated]

    # ------------------------------------------------------
    # GET PRODUCT
    # ------------------------------------------------------

    def get_product(self, pk):

        return get_object_or_404(
            Product.objects.select_related(
                "seller",
                "category",
            ),
            pk=pk,
        )

    # ------------------------------------------------------
    # CHECK OWNER OR ADMIN
    # ------------------------------------------------------

    def check_product_permission(
        self,
        request,
        product,
    ):

        is_owner = (
            product.seller_id == request.user.id
        )

        is_admin = request.user.is_staff

        if not is_owner and not is_admin:

            raise PermissionDenied(
                "You do not have permission to manage this product."
            )

    # ------------------------------------------------------
    # PATCH PRODUCT
    # ------------------------------------------------------

    def patch(self, request, pk):

        product = self.get_product(pk)

        self.check_product_permission(
            request,
            product,
        )

        serializer = ProductCreateSerializer(
            product,
            data=request.data,
            partial=True,
            context={
                "request": request,
            },
        )

        serializer.is_valid(
            raise_exception=True
        )

        uploaded_pdf = serializer.validated_data.get(
            "pdf_file"
        )

        page_count = None
        preview_bytes = None

        # --------------------------------------------------
        # REPLACE PDF IF PROVIDED
        # --------------------------------------------------

        if uploaded_pdf:

            page_count, preview_bytes = inspect_pdf(
                uploaded_pdf,
                generate_preview=True,
            )

        save_kwargs = {}

        # Approved products return to moderation after editing.
        if product.status == Product.Status.APPROVED:

            save_kwargs["status"] = (
                Product.Status.PENDING
            )

        if page_count is not None:

            save_kwargs["pages_count"] = page_count

        # --------------------------------------------------
        # SAVE PRODUCT
        # --------------------------------------------------

        with transaction.atomic():

            product = serializer.save(
                **save_kwargs
            )

            # Generate and upload a new raw preview if
            # the seller replaced the original PDF.
            if preview_bytes is not None:

                save_product_preview(
                    product,
                    preview_bytes,
                )

        response_serializer = ProductOwnerSerializer(
            product,
            context={
                "request": request,
            },
        )

        return Response(
            response_serializer.data,
            status=status.HTTP_200_OK,
        )

    # ------------------------------------------------------
    # DELETE PRODUCT
    # ------------------------------------------------------

    def delete(self, request, pk):

        product = self.get_product(pk)

        self.check_product_permission(
            request,
            product,
        )

        if product_has_paid_orders(product):

            return Response(
                {
                    "detail": (
                        "This product cannot be deleted because "
                        "it has paid orders."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Delete files using their configured storage backends.
        delete_product_files(product)

        product.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT,
        )


# ==========================================================
# PUBLIC PRODUCT PDF PREVIEW
# GET /api/products/<slug>/preview/
# ==========================================================
# ==========================================================
# PUBLIC PRODUCT PREVIEW
# GET /api/products/<slug>/preview/
# ==========================================================

class ProductPreviewView(APIView):
    """
    Public preview of an approved product.

    Django checks product availability, then redirects
    the browser directly to Cloudinary's CDN.

    Django does not download or proxy the preview PDF.
    """

    permission_classes = [AllowAny]

    def get(self, request, slug):

        product = get_object_or_404(
            Product.objects.select_related("category"),
            slug=slug,
            status=Product.Status.APPROVED,
            category__is_active=True,
        )

        if not product.preview_file:
            raise NotFound(
                "Preview is not available for this product."
            )

        # --------------------------------------------------
        # USE SAVED VERSIONED URL
        # --------------------------------------------------

        preview_url = product.preview_url

        # --------------------------------------------------
        # BACKFILL OLDER PRODUCTS ON FIRST ACCESS
        # --------------------------------------------------

        if not preview_url:

            try:
                preview_url = get_cloudinary_delivery_url(
                    product.preview_file.name,
                    resource_types=("raw", "image"),
                )

                Product.objects.filter(
                    pk=product.pk,
                ).update(
                    preview_url=preview_url,
                )

            except Exception:

                logger.exception(
                    "Could not resolve Cloudinary preview URL. "
                    "Product=%s File=%s",
                    product.pk,
                    product.preview_file.name,
                )

                return Response(
                    {
                        "detail": (
                            "Impossible de récupérer l'URL "
                            "de l'aperçu PDF."
                        )
                    },
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

        # --------------------------------------------------
        # REDIRECT TO CLOUDINARY CDN
        # --------------------------------------------------

        response = HttpResponseRedirect(
            preview_url
        )

        # This endpoint is public only for approved products.
        response["Cache-Control"] = (
            "public, max-age=300"
        )

        response["Referrer-Policy"] = (
            "no-referrer"
        )

        return response