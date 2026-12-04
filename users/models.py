from django.db import models
from django.conf import settings

from django.contrib.auth.models import AbstractUser

from django.core.validators import RegexValidator


# ==========================================================
# PHONE VALIDATOR
# ACCEPTS INTERNATIONAL NUMBERS AND CAMEROON NUMBERS
# ==========================================================

phone_validator = RegexValidator(

    regex=r"^\+?[0-9]{7,15}$",

    message=(
        "Enter a valid phone number using 7 to 15 digits. "
        "You may include a leading +."
    ),

)


# ==========================================================
# CUSTOM USER MODEL
# ==========================================================

class User(AbstractUser):

    # Email must be unique
    email = models.EmailField(
        unique=True,
        blank=True,
        null=True,
        db_index=True,
    )

    # Phone must also be unique
    phone = models.CharField(
        max_length=16,
        unique=True,
        validators=[phone_validator],
    )

    # Username remains the authentication username field
    USERNAME_FIELD = "username"

    # These fields are requested by createsuperuser
    REQUIRED_FIELDS = [
        "email",
        "phone",
    ]

    class Meta:
        db_table = "users_user"

        ordering = ["-date_joined"]

    def __str__(self):

        return self.username


# ==========================================================
# USER PROFILE MODEL
# ==========================================================

class Profile(models.Model):

    # One user has exactly one profile
    user = models.OneToOneField(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name="profile",

    )

    # Profile phone mirrors the user's login phone
    phone = models.CharField(

        max_length=16,

        validators=[phone_validator],

    )

    # Seller's Mobile Money account number
    momo_number = models.CharField(

        max_length=20,

        blank=True,

    )

    # Name attached to the Mobile Money account
    momo_name = models.CharField(

        max_length=150,

        blank=True,

    )

    # Whether the account is allowed to sell products
    is_seller = models.BooleanField(

        default=False,

    )

    # Seller or user biography
    bio = models.TextField(

        blank=True,

    )

    # Profile avatar
    avatar = models.ImageField(

        upload_to="avatars/%Y/%m/",

        blank=True,

        null=True,

    )

    created_at = models.DateTimeField(

        auto_now_add=True,

    )

    updated_at = models.DateTimeField(

        auto_now=True,

    )

    class Meta:

        db_table = "users_profile"

        ordering = ["-created_at"]

    def __str__(self):

        return f"Profile - {self.user.username}"