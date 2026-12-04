from rest_framework import serializers

from .models import Order


class OrderSerializer(serializers.ModelSerializer):
    product_title = serializers.CharField(
        source="product.title",
        read_only=True,
    )
    product_slug = serializers.CharField(
        source="product.slug",
        read_only=True,
    )
    product_cover = serializers.ImageField(
        source="product.cover",
        read_only=True,
    )

    buyer_username = serializers.CharField(
        source="buyer.username",
        read_only=True,
    )
    seller_username = serializers.CharField(
        source="seller.username",
        read_only=True,
    )

    commission = serializers.IntegerField(read_only=True)
    seller_amount = serializers.IntegerField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "code",
            "buyer",
            "buyer_username",
            "seller",
            "seller_username",
            "product",
            "product_title",
            "product_slug",
            "product_cover",
            "price_snapshot",
            "commission",
            "seller_amount",
            "status",
            "momo_code",
            "whatsapp_link",
            "download_count",
            "max_downloads",
            "last_download_at",
            "created_at",
            "paid_at",
        ]
        read_only_fields = fields


class OrderCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)


class BuyerPaymentSubmissionSerializer(serializers.Serializer):
    momo_code = serializers.CharField(
        max_length=150,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_momo_code(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Enter your Mobile Money transaction reference."
            )

        return value


class ProductRejectSerializer(serializers.Serializer):
    rejection_reason = serializers.CharField(
        max_length=2000,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_rejection_reason(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "A rejection reason is required."
            )

        return value