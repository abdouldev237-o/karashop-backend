import secrets
import string

from django.conf import settings
from django.db import models
from django.utils.text import slugify
from cloudinary_storage.storage import (
    MediaCloudinaryStorage,
    RawMediaCloudinaryStorage,
)

# ==========================================================
# UNIQUE SLUG GENERATOR
# ==========================================================

def generate_unique_slug(model_class, value, instance=None):

    base_slug = slugify(value) or "item"

    max_length = model_class._meta.get_field("slug").max_length

    base_slug = base_slug[:max_length]

    queryset = model_class.objects.all()

    if instance and instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    candidate = base_slug
    counter = 2

    while queryset.filter(slug=candidate).exists():

        suffix = f"-{counter}"

        candidate = (
            f"{base_slug[:max_length - len(suffix)]}{suffix}"
        )

        counter += 1

    return candidate


# ==========================================================
# CATEGORY
# ==========================================================

class Category(models.Model):

    name = models.CharField(max_length=150)

    slug = models.SlugField(
        max_length=160,
        unique=True,
        blank=True,
    )

    icon = models.CharField(
        max_length=255,
        blank=True,
    )

    is_active = models.BooleanField(default=True)

    sort_order = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        db_table = "app_category"

        ordering = ["sort_order", "name"]

        verbose_name = "Category"

        verbose_name_plural = "Categories"

    def save(self, *args, **kwargs):

        old_name = None

        if self.pk:

            old_name = (
                Category.objects
                .filter(pk=self.pk)
                .values_list("name", flat=True)
                .first()
            )

        if not self.slug or old_name != self.name:

            self.slug = generate_unique_slug(
                Category,
                self.name,
                self,
            )

        super().save(*args, **kwargs)

    def __str__(self):

        return self.name


# ==========================================================
# PRODUCT
# ==========================================================

class Product(models.Model):

    class Status(models.TextChoices):

        DRAFT = "draft", "Draft"

        PENDING = "pending", "Pending approval"

        APPROVED = "approved", "Approved"

        REJECTED = "rejected", "Rejected"

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="products",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )

    title = models.CharField(max_length=355)

    slug = models.SlugField(
        max_length=280,
        unique=True,
        blank=True,
    )

    description = models.TextField()

    price = models.IntegerField(default=200)

    old_price = models.IntegerField(
        blank=True,
        null=True,
    )

    cover = models.ImageField(
        upload_to="products/covers/",
        max_length=1000,
        storage=MediaCloudinaryStorage(),
    )

    pdf_file = models.FileField(
        upload_to="products/pdfs/",
        max_length=1000,
        storage=RawMediaCloudinaryStorage(),
    )

    preview_file = models.FileField(
        upload_to="products/previews/",
        max_length=1000,
        storage=RawMediaCloudinaryStorage(),
        blank=True,
        null=True,
    )

    preview_url = models.URLField(
        max_length=3024,
        blank=True,
        editable=False,
    )

    pages_count = models.IntegerField(default=0)

    language = models.CharField(
        max_length=50,
        default="fr",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    is_featured = models.BooleanField(default=False)

    rejection_reason = models.TextField(blank=True)

    views = models.IntegerField(default=0)

    sales_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:

        db_table = "app_product"

        ordering = ["-created_at"]

        indexes = [

            models.Index(
                fields=["status", "-created_at"],
                name="product_status_date_idx",
            ),

            models.Index(
                fields=["category", "status"],
                name="product_category_status_idx",
            ),

            models.Index(
                fields=["price"],
                name="product_price_idx",
            ),

            models.Index(
                fields=["sales_count"],
                name="product_sales_idx",
            ),

        ]

    def save(self, *args, **kwargs):

        old_title = None

        if self.pk:

            old_title = (
                Product.objects
                .filter(pk=self.pk)
                .values_list("title", flat=True)
                .first()
            )

        if not self.slug or old_title != self.title:

            self.slug = generate_unique_slug(
                Product,
                self.title,
                self,
            )

        super().save(*args, **kwargs)

    def __str__(self):

        return f"{self.title} - {self.seller.username}"


# ==========================================================
# ORDER CODE GENERATOR
# FORMAT: KARA-XXXXXX
# ==========================================================

def generate_order_code():

    alphabet = string.ascii_uppercase + string.digits

    while True:

        random_part = "".join(
            secrets.choice(alphabet)
            for _ in range(6)
        )

        code = f"KARA-{random_part}"

        if not Order.objects.filter(code=code).exists():

            return code


# ==========================================================
# ORDER
# ==========================================================

class Order(models.Model):

    class Status(models.TextChoices):

        PENDING = "pending", "Pending payment"

        PAID = "paid", "Paid"

        CANCELLED = "cancelled", "Cancelled"

    # ------------------------------------------------------
    # ORDER IDENTIFICATION
    # ------------------------------------------------------

    code = models.CharField(
        max_length=11,
        unique=True,
        editable=False,
        db_index=True,
    )

    # ------------------------------------------------------
    # BUYER
    # ------------------------------------------------------

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="purchases",
    )

    # ------------------------------------------------------
    # SELLER
    # ------------------------------------------------------

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sales",
    )

    # ------------------------------------------------------
    # PRODUCT
    # ------------------------------------------------------

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="orders",
    )

    # ------------------------------------------------------
    # PRICE SNAPSHOT
    # ------------------------------------------------------

    price_snapshot = models.PositiveIntegerField()

    # ------------------------------------------------------
    # PAYMENT
    # ------------------------------------------------------

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )

    # Buyer's transaction reference
    momo_code = models.CharField(
        max_length=150,
        blank=True,
    )

    # Generated WhatsApp payment message URL
    whatsapp_link = models.TextField(blank=True)

    # ------------------------------------------------------
    # DOWNLOAD CONTROL
    # ------------------------------------------------------

    download_count = models.PositiveIntegerField(default=0)

    max_downloads = models.PositiveIntegerField(default=3)

    last_download_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    # ------------------------------------------------------
    # DATES
    # ------------------------------------------------------

    created_at = models.DateTimeField(auto_now_add=True)

    paid_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    class Meta:

        db_table = "app_order"

        ordering = ["-created_at"]

        indexes = [

            models.Index(
                fields=["buyer", "-created_at"],
                name="order_buyer_date_idx",
            ),

            models.Index(
                fields=["seller", "-created_at"],
                name="order_seller_date_idx",
            ),

            models.Index(
                fields=["status", "-created_at"],
                name="order_status_date_idx",
            ),

        ]

    def save(self, *args, **kwargs):

        if not self.code:

            self.code = generate_order_code()

        super().save(*args, **kwargs)

    @property
    def commission(self):

        # KaraShop V1 is completely free.
        return 0

    @property
    def seller_amount(self):

        # Seller receives 100% of the product price.
        return self.price_snapshot

    def __str__(self):

        return f"{self.code} - {self.product.title}"