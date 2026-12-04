from rest_framework import serializers


class MessageResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class ErrorResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class DashboardResponseSerializer(serializers.Serializer):
    """
    Flexible dashboard response.

    If your actual dashboard returns specific fields,
    replace this with a fully typed dashboard serializer.
    """

    pass


class OrderCreateRequestSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)


class PaymentSubmissionRequestSerializer(serializers.Serializer):
    momo_code = serializers.CharField(
        max_length=150,
        allow_blank=False,
    )


class RejectRequestSerializer(serializers.Serializer):
    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class LoginResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = serializers.DictField()