import re

from django.contrib.auth import authenticate, get_user_model

from django.contrib.auth.password_validation import validate_password

from django.core.exceptions import ValidationError as DjangoValidationError

from django.db import transaction

from django.db.models import Q

from rest_framework import serializers

from .models import Profile


User = get_user_model()


# ==========================================================
# USER SERIALIZER
# ==========================================================

class UserSerializer(serializers.ModelSerializer):

    phone = serializers.CharField(

        source="profile.phone",

        read_only=True,

    )

    is_seller = serializers.BooleanField(

        source="profile.is_seller",

        read_only=True,

    )

    avatar = serializers.ImageField(

        source="profile.avatar",

        read_only=True,

        allow_null=True,

    )

    class Meta:

        model = User

        fields = [

            "id",

            "username",

            "email",

            "phone",

            "first_name",

            "last_name",

            "is_seller",

            "avatar",

        ]

        read_only_fields = fields


# ==========================================================
# REGISTRATION SERIALIZER
# ==========================================================

class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={"input_type": "password"},
    )

    password2 = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
    )

    is_seller = serializers.BooleanField(
        required=False,
        default=False,
        write_only=True,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "phone",
            "password",
            "password2",
            "is_seller",
        ]
        read_only_fields = ["id"]

    def validate_username(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Le nom d'utilisateur est obligatoire."
            )

        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "Ce nom d'utilisateur est déjà utilisé."
            )

        return value

    def validate_phone(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Le numéro de téléphone est obligatoire."
            )

        if value.startswith('00'):
            value = '+' + value[2:] 
        elif value.startswith('237') and len(value) == 12 :
            value = '+' + value
        elif value.startswith('0'):
            value = '+' + value[1:] 
        elif len(value) == 9:
            value = "+237" + value

        if len(value) != 13 or not re.match(r'^\+237[62]\d{8}$', value):
            raise serializers.ValidationError(
                "Numero in valide. Ex 693149222"
            )    

        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError(
                "Ce numéro de téléphone est déjà utilisé."
            )

        return value

    def validate_email(self, value):
        if not value:
            return None

        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "Cette adresse e-mail est déjà utilisée."
            )

        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({
                "password2": "Les mots de passe ne correspondent pas."
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop("password2")

        password = validated_data.pop("password")
        is_seller = validated_data.pop("is_seller", False)

        email = validated_data.get("email")
        validated_data["email"] = email or None

        user = User.objects.create_user(
            password=password,
            **validated_data,
        )

        # Profile is normally created by your existing signal.
        profile, _ = Profile.objects.get_or_create(user=user)

        profile.is_seller = is_seller
        profile.save(update_fields=["is_seller"])

        return user

# ==========================================================
# LOGIN SERIALIZER
# USERNAME / EMAIL / PHONE
# ==========================================================


def normalize_phone_number(identifier):
    cleaned = re.sub(r'[\s\-\(\)]', '', identifier.strip())
    if cleaned.startswith('+237'):
        return cleaned

    if cleaned.startswith('237'):
        return '+' + cleaned

    if cleaned.startswith('0') and len(cleaned) == 10:
        return '+237' + cleaned[1:]
    
    if len(cleaned) == 9 and cleaned[0] in ('6', '2'):
        return '+237' + cleaned

    return '+237'

class LoginSerializer(serializers.Serializer):

    identifier = serializers.CharField(

        required=True,

        trim_whitespace=True,

    )

    password = serializers.CharField(

        required=True,

        write_only=True,

        trim_whitespace=False,

    )

    def validate(self, attrs):

        identifier = attrs.get("identifier").strip()

        password = attrs.get("password")

        normalize_phone_number = normalize_phone_number(identifier)

        candidate = User.objects.filter(

            Q(username__iexact=identifier)

            | Q(email__iexact=identifier)

            | Q(phone=normalize_phone_number)

        ).first()

        login_username = (

            candidate.username

            if candidate

            else identifier

        )

        user = authenticate(

            request=self.context.get("request"),

            username=login_username,

            password=password,

        )

        if user is None:

            raise serializers.ValidationError({

                "detail": "Invalid login credentials."

            })

        if not user.is_active:

            raise serializers.ValidationError({

                "detail": "This account is inactive."

            })

        attrs["user"] = user

        return attrs


# ==========================================================
# PROFILE SERIALIZER
# ==========================================================

class ProfileSerializer(serializers.ModelSerializer):

    user = serializers.PrimaryKeyRelatedField(

        read_only=True,

    )

    class Meta:

        model = Profile

        fields = [

            "id",

            "user",

            "phone",

            "momo_number",

            "momo_name",

            "is_seller",

            "bio",

            "avatar",

            "created_at",

            "updated_at",

        ]

        # is_seller can only be changed during registration
        # or by an administrator.
        read_only_fields = [

            "id",

            "user",

            "is_seller",

            "created_at",

            "updated_at",

        ]

    def validate_phone(self, value):

        value = value.strip()

        existing_users = User.objects.filter(

            phone=value

        )

        if self.instance:

            existing_users = existing_users.exclude(

                pk=self.instance.user_id

            )

        if existing_users.exists():

            raise serializers.ValidationError(

                "This phone number is already being used."

            )

        return value

    @transaction.atomic

    def update(self, instance, validated_data):

        new_phone = validated_data.get(

            "phone",

            instance.phone,

        )

        if new_phone != instance.user.phone:

            instance.user.phone = new_phone

            instance.user.save(

                update_fields=["phone"]

            )

        return super().update(

            instance,

            validated_data,

        )