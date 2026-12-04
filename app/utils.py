import logging
import re
import uuid

import fitz
import requests

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils.text import slugify
from cloudinary import api as cloudinary_api
from cloudinary.exceptions import NotFound as CloudinaryNotFound

from rest_framework.exceptions import ValidationError


logger = logging.getLogger(__name__)

DEFAULT_MAX_PDF_SIZE_MB = 30


# ==========================================================
# READ FILE BYTES
# ==========================================================

def read_file_bytes(file_object):
    """
    Read a Django UploadedFile, FieldFile, BytesIO or bytes object.

    The file pointer is reset after reading.
    """

    if isinstance(file_object, bytes):
        return file_object

    if isinstance(file_object, (bytearray, memoryview)):
        return bytes(file_object)

    if file_object is None:
        raise ValueError("PDF file is empty.")

    try:
        file_object.seek(0)

    except (AttributeError, OSError, ValueError):
        if hasattr(file_object, "open"):
            file_object.open("rb")

    try:
        content = file_object.read()

        if not content:
            raise ValueError("PDF file is empty.")

        if not isinstance(content, bytes):
            content = bytes(content)

        return content

    finally:
        try:
            file_object.seek(0)
        except (AttributeError, OSError, ValueError):
            pass


# ==========================================================
# OPEN PDF
# ==========================================================

def open_pdf(pdf_file):
    """
    Open PDF bytes using PyMuPDF.

    Supports Django uploads, Django FieldFile and bytes.
    """

    pdf_bytes = read_file_bytes(pdf_file)

    try:
        document = fitz.open(
            stream=pdf_bytes,
            filetype="pdf",
        )

        if document.needs_pass:
            document.close()

            raise ValueError(
                "Password-protected PDFs are not supported."
            )

        if document.page_count < 1:
            document.close()

            raise ValueError(
                "PDF contains no pages."
            )

        return document

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError(
            "Invalid, corrupted or unreadable PDF."
        ) from exc


# ==========================================================
# GET PDF PAGE COUNT
# ==========================================================

def get_pages_count(pdf_file):
    document = open_pdf(pdf_file)

    try:
        return document.page_count

    finally:
        document.close()


# ==========================================================
# GENERATE FIRST THREE PAGES
# ==========================================================

def get_preview_pdf(pdf_file):
    """
    Generate a PDF containing at most the first three pages.
    """

    document = open_pdf(pdf_file)

    try:
        with fitz.open() as preview_document:

            last_page = min(
                2,
                document.page_count - 1,
            )

            preview_document.insert_pdf(
                document,
                from_page=0,
                to_page=last_page,
            )

            return preview_document.tobytes(
                garbage=4,
                deflate=True,
                clean=True,
            )

    finally:
        document.close()


# ==========================================================
# INSPECT UPLOADED PDF
# ==========================================================

def inspect_pdf(uploaded_file, generate_preview=False):
    """
    Validate an uploaded PDF.

    Returns:
        (page_count, preview_bytes)

    The original uploaded file remains available for Django
    to save through its configured storage backend.
    """

    if not uploaded_file:
        raise ValidationError({
            "pdf_file": "A PDF file is required."
        })

    try:
        max_size_mb = getattr(
            settings,
            "KARASHOP_MAX_PDF_SIZE_MB",
            DEFAULT_MAX_PDF_SIZE_MB,
        )

        max_size_bytes = int(max_size_mb) * 1024 * 1024

        file_size = getattr(
            uploaded_file,
            "size",
            None,
        )

        if (
            file_size is not None
            and file_size > max_size_bytes
        ):
            raise ValidationError({
                "pdf_file": (
                    f"PDF must not exceed {max_size_mb} MB."
                )
            })

        pdf_bytes = read_file_bytes(uploaded_file)

        if len(pdf_bytes) > max_size_bytes:
            raise ValidationError({
                "pdf_file": (
                    f"PDF must not exceed {max_size_mb} MB."
                )
            })

        try:
            with fitz.open(
                stream=pdf_bytes,
                filetype="pdf",
            ) as source_document:

                if source_document.needs_pass:
                    raise ValidationError({
                        "pdf_file": (
                            "Password-protected PDFs "
                            "are not supported."
                        )
                    })

                page_count = source_document.page_count

                if page_count < 1:
                    raise ValidationError({
                        "pdf_file": "PDF contains no pages."
                    })

                preview_bytes = None

                if generate_preview:

                    with fitz.open() as preview_document:

                        last_page = min(
                            2,
                            page_count - 1,
                        )

                        preview_document.insert_pdf(
                            source_document,
                            from_page=0,
                            to_page=last_page,
                        )

                        preview_bytes = preview_document.tobytes(
                            garbage=4,
                            deflate=True,
                            clean=True,
                        )

                return page_count, preview_bytes

        except ValidationError:
            raise

        except Exception as exc:
            raise ValidationError({
                "pdf_file": (
                    "Invalid, corrupted or unreadable PDF."
                )
            }) from exc

    finally:
        try:
            uploaded_file.seek(0)

        except (AttributeError, OSError, ValueError):
            pass


# ==========================================================
# READ FILE THROUGH DJANGO STORAGE
# ==========================================================
def read_stored_file(file_field):
    """
    Read files through Django storage.

    For Cloudinary:
        1. Look up the asset through Cloudinary Admin API.
        2. Retrieve its canonical, versioned secure_url.
        3. Download the file using requests.

    For other storage backends:
        Use normal Django storage.open().
    """

    if not file_field:
        raise FileNotFoundError(
            "File field is empty."
        )

    stored_name = getattr(
        file_field,
        "name",
        None,
    )

    if not stored_name:
        raise FileNotFoundError(
            "Stored filename is missing."
        )

    storage = file_field.storage

    try:

        # --------------------------------------------------
        # CLOUDINARY STORAGE
        # --------------------------------------------------

        if storage.__class__.__module__.startswith(
            "cloudinary_storage"
        ):

            import requests

            from cloudinary import api

            # Determine the correct Cloudinary resource type.
            resource_type = storage._get_resource_type(
                stored_name
            )

            # Retrieve the actual Cloudinary asset metadata.
            asset = api.resource(
                stored_name,
                resource_type=resource_type,
                type="upload",
            )

            # Use Cloudinary's canonical URL, which includes
            # the actual asset version.
            secure_url = asset.get(
                "secure_url"
            )

            if not secure_url:

                raise ValueError(
                    "Cloudinary did not return a secure URL."
                )

            logger.info(
                "Downloading Cloudinary asset: %s",
                stored_name,
            )

            # Download using the actual versioned URL.
            response = requests.get(
                secure_url,
                timeout=(15, 90),
            )

            response.raise_for_status()

            file_bytes = response.content

        # --------------------------------------------------
        # OTHER DJANGO STORAGE BACKENDS
        # --------------------------------------------------

        else:

            with storage.open(
                stored_name,
                "rb",
            ) as stored_file:

                file_bytes = stored_file.read()

        if not file_bytes:
            raise ValueError(
                "Stored file is empty."
            )

        if not isinstance(file_bytes, bytes):
            file_bytes = bytes(file_bytes)

        return file_bytes

    except Exception as exc:

        logger.exception(
            "Could not retrieve stored file: %s",
            stored_name,
        )

        raise OSError(
            f"Could not retrieve stored file: {stored_name}. "
            f"Reason: {str(exc)}"
        ) from exc
    
# ==========================================================
# CLOUDINARY ASSET LOOKUP
# ==========================================================

def get_cloudinary_asset(public_id, resource_types=("raw", "image")):
    """
    Find an existing Cloudinary asset and return:
        (asset_information, resource_type)

    raw is preferred for new KaraShop previews.
    image is supported as a fallback for older previews.
    """

    last_error = None

    for resource_type in resource_types:

        try:
            asset = cloudinary_api.resource(
                public_id,
                resource_type=resource_type,
                type="upload",
            )

            return asset, resource_type

        except CloudinaryNotFound as exc:
            last_error = exc
            continue

    raise FileNotFoundError(
        f"Cloudinary asset not found: {public_id}"
    ) from last_error


# ==========================================================
# GET CANONICAL CLOUDINARY DELIVERY URL
# ==========================================================

def get_cloudinary_delivery_url(
    public_id,
    resource_types=("raw", "image"),
):
    """
    Return Cloudinary's actual, versioned secure URL.

    This function is used during upload or when indexing
    an older preview, not on every normal preview request.
    """

    asset, resource_type = get_cloudinary_asset(
        public_id,
        resource_types=resource_types,
    )

    secure_url = asset.get("secure_url")

    if not secure_url:
        raise ValueError(
            f"Cloudinary did not return a secure URL "
            f"for {public_id} ({resource_type})."
        )

    return secure_url


# ==========================================================
# DELETE OLD CLOUDINARY PREVIEW
# ==========================================================

def delete_cloudinary_asset(public_id):
    """
    Delete an old asset using its actual Cloudinary resource type.
    Supports legacy image previews and newer raw previews.
    """

    asset, resource_type = get_cloudinary_asset(
        public_id,
        resource_types=("raw", "image"),
    )

    return cloudinary_api.delete_resources(
        [public_id],
        resource_type=resource_type,
        type="upload",
    )


# ==========================================================
# SAVE GENERATED PREVIEW + CANONICAL URL
# ==========================================================

def save_product_preview(product, preview_bytes):
    """
    Upload the generated preview through Django storage.

    Then obtain and save its canonical Cloudinary URL once.

    The browser will use preview_url directly instead of
    downloading the PDF through Django.
    """

    if not preview_bytes:
        raise ValueError(
            "Preview PDF bytes are empty."
        )

    old_preview_name = (
        product.preview_file.name
        if product.preview_file
        else None
    )

    filename = (
        f"{slugify(product.slug or product.title) or 'product'}"
        f"-preview-{uuid.uuid4().hex[:12]}.pdf"
    )

    # Upload using RawMediaCloudinaryStorage.
    product.preview_file.save(
        filename,
        ContentFile(preview_bytes),
        save=False,
    )

    new_preview_name = product.preview_file.name

    # ------------------------------------------------------
    # LOOK UP REAL CLOUDINARY URL ONCE
    # ------------------------------------------------------

    try:
        new_preview_url = get_cloudinary_delivery_url(
            new_preview_name,
            resource_types=("raw",),
        )

    except Exception:
        # Keep the uploaded file reference. The first preview
        # request can resolve and save its URL as a fallback.
        logger.exception(
            "Preview uploaded but URL lookup failed. "
            "Product=%s File=%s",
            product.pk,
            new_preview_name,
        )

        new_preview_url = ""

    product.preview_url = new_preview_url

    product.save(
        update_fields=[
            "preview_file",
            "preview_url",
            "updated_at",
        ]
    )

    # ------------------------------------------------------
    # DELETE OLD PREVIEW AFTER THE NEW ONE IS SAVED
    # ------------------------------------------------------

    if (
        old_preview_name
        and old_preview_name != new_preview_name
    ):
        try:
            delete_cloudinary_asset(old_preview_name)

        except CloudinaryNotFound:
            logger.info(
                "Previous preview no longer exists: %s",
                old_preview_name,
            )

        except Exception:
            logger.warning(
                "Could not delete previous preview: %s",
                old_preview_name,
                exc_info=True,
            )

    logger.info(
        "Preview saved. Product=%s URL_AVAILABLE=%s",
        product.pk,
        bool(product.preview_url),
    )

    return product.preview_url
# ==========================================================
# CLEAN WATERMARK TEXT
# ==========================================================

def clean_watermark_text(value):
    return " ".join(
        str(value or "")
        .replace("\n", " ")
        .split()
    )


# ==========================================================
# ADD WATERMARK TO ONE PAGE
# ==========================================================

def insert_page_watermark(
    page,
    buyer_name,
    buyer_phone,
    buyer_username,
    order_code,
):
    rect = page.rect

    width = rect.width
    height = rect.height

    font = "helv"

    buyer_name = clean_watermark_text(buyer_name)
    buyer_phone = clean_watermark_text(buyer_phone)
    buyer_username = clean_watermark_text(buyer_username)
    order_code = clean_watermark_text(order_code)

    # ------------------------------------------------------
    # TOP BRANDING
    # ------------------------------------------------------

    top_text = "Made by karaShop"
    top_size = 9

    top_width = fitz.get_text_length(
        top_text,
        fontname=font,
        fontsize=top_size,
    )

    top_x = max(
        8,
        (width - top_width) / 2,
    )

    page.insert_text(
        fitz.Point(
            top_x,
            max(15, min(25, height * 0.035)),
        ),
        top_text,
        fontsize=top_size,
        fontname=font,
        color=(0.48, 0.48, 0.48),
        overlay=True,
    )

    # ------------------------------------------------------
    # BOTTOM BUYER INFORMATION
    # ------------------------------------------------------

    bottom_text = (
        f"Acheté par {buyer_name} - "
        f"{buyer_phone} - "
        f"Code {order_code} - "
        "karaShop - Ne pas partager"
    )

    bottom_size = 8

    available_width = max(
        20,
        width - 24,
    )

    bottom_width = fitz.get_text_length(
        bottom_text,
        fontname=font,
        fontsize=bottom_size,
    )

    if bottom_width > available_width:

        bottom_size = max(
            5,
            bottom_size * available_width / bottom_width,
        )

        bottom_width = fitz.get_text_length(
            bottom_text,
            fontname=font,
            fontsize=bottom_size,
        )

    bottom_x = max(
        8,
        (width - bottom_width) / 2,
    )

    page.insert_text(
        fitz.Point(
            bottom_x,
            max(12, height - 14),
        ),
        bottom_text,
        fontsize=bottom_size,
        fontname=font,
        color=(0.4, 0.4, 0.4),
        overlay=True,
    )

    # ------------------------------------------------------
    # DIAGONAL WATERMARK
    # ------------------------------------------------------

    diagonal_text = (
        f"karaShop - {order_code} - {buyer_username}"
    )

    diagonal_size = 28

    diagonal_width = fitz.get_text_length(
        diagonal_text,
        fontname=font,
        fontsize=diagonal_size,
    )

    max_diagonal_width = max(
        width,
        height,
    ) * 0.82

    if diagonal_width > max_diagonal_width:

        diagonal_size *= (
            max_diagonal_width / diagonal_width
        )

        diagonal_width = fitz.get_text_length(
            diagonal_text,
            fontname=font,
            fontsize=diagonal_size,
        )

    center = fitz.Point(
        width / 2,
        height / 2,
    )

    origin = fitz.Point(
        center.x - diagonal_width / 2,
        center.y,
    )

    rotation = fitz.Matrix(
        1,
        1,
    ).prerotate(45)

    page.insert_text(
        origin,
        diagonal_text,
        fontsize=diagonal_size,
        fontname=font,
        color=(0.65, 0.65, 0.65),
        fill_opacity=0.15,
        morph=(
            center,
            rotation,
        ),
        overlay=True,
    )


# ==========================================================
# WATERMARK EVERY PAGE
# ==========================================================

def add_watermark(
    pdf_file,
    buyer_name,
    buyer_phone,
    buyer_username,
    order_code,
):
    """
    Add KaraShop branding and buyer information to every page.

    Returns:
        Watermarked PDF as bytes.
    """

    document = open_pdf(pdf_file)

    try:
        for page in document:

            insert_page_watermark(
                page=page,
                buyer_name=buyer_name,
                buyer_phone=buyer_phone,
                buyer_username=buyer_username,
                order_code=order_code,
            )

        return document.tobytes(
            garbage=4,
            deflate=True,
            clean=True,
        )

    finally:
        document.close()


# ==========================================================
# PDF HTTP RESPONSE WITH BYTE RANGE SUPPORT
# ==========================================================

def build_pdf_response(
    request,
    pdf_bytes,
    filename,
    inline=True,
):
    """
    Return a PDF response with single-byte-range support.

    inline=True:
        Browser PDF preview.

    inline=False:
        PDF attachment download.
    """

    from django.http import HttpResponse

    if not pdf_bytes:
        return HttpResponse(
            "PDF file is empty.",
            status=404,
        )

    if not isinstance(pdf_bytes, bytes):
        pdf_bytes = bytes(pdf_bytes)

    file_size = len(pdf_bytes)

    if file_size == 0:
        return HttpResponse(
            "PDF file is empty.",
            status=404,
        )

    safe_name = slugify(
        str(filename).rsplit(".", 1)[0]
    ) or "karashop-document"

    safe_filename = f"{safe_name}.pdf"

    disposition = (
        "inline"
        if inline
        else "attachment"
    )

    content_disposition = (
        f'{disposition}; filename="{safe_filename}"'
    )

    range_header = request.headers.get("Range")

    if range_header:

        # This implementation supports one byte range.
        if "," in range_header:

            response = HttpResponse(
                status=416,
            )

            response["Content-Range"] = (
                f"bytes */{file_size}"
            )

            response["Accept-Ranges"] = "bytes"

            return response

        match = re.fullmatch(
            r"bytes=(\d*)-(\d*)",
            range_header.strip(),
        )

        if not match:

            response = HttpResponse(
                status=416,
            )

            response["Content-Range"] = (
                f"bytes */{file_size}"
            )

            response["Accept-Ranges"] = "bytes"

            return response

        start_text, end_text = match.groups()

        if not start_text and not end_text:

            response = HttpResponse(
                status=416,
            )

            response["Content-Range"] = (
                f"bytes */{file_size}"
            )

            response["Accept-Ranges"] = "bytes"

            return response

        # Suffix range: bytes=-500
        if not start_text:

            suffix_length = int(end_text)

            if suffix_length <= 0:

                response = HttpResponse(
                    status=416,
                )

                response["Content-Range"] = (
                    f"bytes */{file_size}"
                )

                response["Accept-Ranges"] = "bytes"

                return response

            start = max(
                0,
                file_size - suffix_length,
            )

            end = file_size - 1

        # Normal range: bytes=0-500
        else:

            start = int(start_text)

            end = (
                int(end_text)
                if end_text
                else file_size - 1
            )

        if (
            start < 0
            or start >= file_size
            or end < start
        ):

            response = HttpResponse(
                status=416,
            )

            response["Content-Range"] = (
                f"bytes */{file_size}"
            )

            response["Accept-Ranges"] = "bytes"

            return response

        end = min(
            end,
            file_size - 1,
        )

        content = pdf_bytes[
            start:end + 1
        ]

        response = HttpResponse(
            content,
            status=206,
            content_type="application/pdf",
        )

        response["Content-Range"] = (
            f"bytes {start}-{end}/{file_size}"
        )

    else:

        response = HttpResponse(
            pdf_bytes,
            content_type="application/pdf",
        )

    response["Content-Disposition"] = content_disposition
    response["Content-Length"] = str(len(response.content))
    response["Accept-Ranges"] = "bytes"
    response["X-Content-Type-Options"] = "nosniff"

    response["Cache-Control"] = (
        "private, no-store, max-age=0"
    )

    response["Pragma"] = "no-cache"

    response["Access-Control-Expose-Headers"] = (
        "Content-Disposition, Content-Length, "
        "Accept-Ranges, Content-Range"
    )

    return response