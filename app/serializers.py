from rest_framework import serializers

from .models import Category, Product

from .pdf_utils import inspect_pdf


# ==========================================================
# CATEGORY SERIALIZER
# ==========================================================

class CategorySerializer(serializers.ModelSerializer):

    class Meta:

        model = Category

        fields = [

            "id",

            "name",

            "slug",

            "icon",

            "is_active",

            "sort_order",

            "created_at",

        ]

        read_only_fields = fields


# ==========================================================
# PRODUCT LIST SERIALIZER
# PUBLIC PRODUCT LIST
# NEVER EXPOSE pdf_file
# ==========================================================

class ProductListSerializer(serializers.ModelSerializer):

    # Return category name instead of category ID
    category = serializers.CharField(

        source="category.name",

        read_only=True,

    )

    # Return seller username
    seller = serializers.CharField(

        source="seller.username",

        read_only=True,

    )

    class Meta:

        model = Product

        fields = [

            "id",

            "slug",

            "title",

            "category",

            "price",

            "old_price",

            "cover",

            "language",

            "is_featured",

            "sales_count",

            "views",

            "seller",

        ]

        read_only_fields = fields


# ==========================================================
# PRODUCT DETAIL SERIALIZER
# PUBLIC PRODUCT DETAILS
# NEVER EXPOSE pdf_file
# ==========================================================

class ProductDetailSerializer(ProductListSerializer):
    preview_url = serializers.URLField(
        read_only=True,
    )

    class Meta(ProductListSerializer.Meta):

        fields = ProductListSerializer.Meta.fields + [

            "description",

            "pages_count",
            
            "preview_url"

        ]

        read_only_fields = fields


# ==========================================================
# PRODUCT OWNER SERIALIZER
# SELLER DASHBOARD / CREATE / UPDATE RESPONSE
# NEVER EXPOSE pdf_file
# ==========================================================

class ProductOwnerSerializer(serializers.ModelSerializer):

    category = serializers.CharField(

        source="category.name",

        read_only=True,

    )

    seller = serializers.CharField(

        source="seller.username",

        read_only=True,

    )

    class Meta:

        model = Product

        fields = [

            "id",

            "slug",

            "title",

            "category",

            "description",

            "price",

            "old_price",

            "cover",

            "pages_count",

            "language",

            "status",

            "is_featured",

            "rejection_reason",

            "sales_count",

            "views",

            "seller",

            "created_at",

            "updated_at",

        ]

        read_only_fields = [

            "id",

            "slug",

            "pages_count",

            "status",

            "is_featured",

            "rejection_reason",

            "sales_count",

            "views",

            "seller",

            "created_at",

            "updated_at",

        ]


# ==========================================================
# PRODUCT CREATE / UPDATE SERIALIZER
# SELLERS CAN UPLOAD PRODUCTS
# ==========================================================

class ProductCreateSerializer(serializers.ModelSerializer):

    # Only active categories can be selected
    category = serializers.PrimaryKeyRelatedField(

        queryset=Category.objects.filter(is_active=True),

    )

    # The original PDF is accepted but NEVER returned
    pdf_file = serializers.FileField(

        write_only=True,

        required=True,

    )

    cover = serializers.ImageField(

        required=True,

    )

    old_price = serializers.IntegerField(

        required=False,

        allow_null=True,

    )

    class Meta:

        model = Product

        fields = [

            "category",

            "title",

            "description",

            "price",

            "old_price",

            "cover",

            "pdf_file",

            "language",

        ]

        extra_kwargs = {

            "title": {

                "required": True,

            },

            "description": {

                "required": True,

            },

            "price": {

                "required": True,

            },

            "language": {

                "required": False,

            },

        }

    # ------------------------------------------------------
    # PRICE VALIDATION
    # MINIMUM 200 FCFA
    # ------------------------------------------------------

    def validate_price(self, value):

        if value < 200:

            raise serializers.ValidationError(

                "The minimum product price is 200 FCFA."

            )

        return value

    # ------------------------------------------------------
    # OLD PRICE VALIDATION
    # OLD PRICE MUST BE GREATER THAN CURRENT PRICE
    # ------------------------------------------------------

    def validate(self, attrs):

        current_price = attrs.get(

            "price",

            self.instance.price if self.instance else None,

        )

        old_price = attrs.get(

            "old_price",

            self.instance.old_price if self.instance else None,

        )

        if old_price is not None and current_price is not None:

            if old_price <= current_price:

                raise serializers.ValidationError({

                    "old_price": (
                        "Old price must be greater than current price."
                    )

                })

        return attrs

    # ------------------------------------------------------
    # PDF VALIDATION
    # ------------------------------------------------------

    def validate_pdf_file(self, value):

        # Check file extension
        if not value.name.lower().endswith(".pdf"):

            raise serializers.ValidationError(

                "Only PDF files are allowed."

            )

        # Check that the uploaded document is a readable PDF
        # Page count and preview generation happen in the view.
        inspect_pdf(

            value,

            generate_preview=False,

        )

        return value

    # ------------------------------------------------------
    # CREATE
    # ------------------------------------------------------

    def create(self, validated_data):

        # Seller and pending status are supplied by the view.
        # They cannot be supplied by the seller through this serializer.
        return Product.objects.create(

            **validated_data,

        )

    # ------------------------------------------------------
    # UPDATE
    # ------------------------------------------------------

    def update(self, instance, validated_data):

        # Only explicitly supplied fields are updated.
        # Unchanged fields keep their existing values.

        for attr, value in validated_data.items():

            setattr(instance, attr, value)

        instance.save()

        return instance