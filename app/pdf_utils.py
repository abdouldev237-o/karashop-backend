import uuid
import requests
import fitz

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils.text import slugify

from rest_framework.exceptions import ValidationError

import logging


logger = logging.getLogger(__name__)
DEFAULT_MAX_PDF_SIZE_MB = 30


def inspect_pdf(uploaded_file, generate_preview=False):
    """
    Inspect an uploaded PDF and optionally generate a preview.

    Returns:
        (page_count, preview_bytes)

    Preview contains at most the first three pages.
    The upload pointer is reset so Django can upload the original file.
    """

    if not uploaded_file:
        raise ValidationError({
            "pdf_file": "Un fichier PDF est obligatoire."
        })

    try:
        uploaded_file.seek(0)

        # Check upload size before reading the complete file.
        file_size = getattr(uploaded_file, "size", None)

        max_size_mb = getattr(
            settings,
            "KARASHOP_MAX_PDF_SIZE_MB",
            DEFAULT_MAX_PDF_SIZE_MB,
        )

        max_size_bytes = max_size_mb * 1024 * 1024

        if file_size is not None and file_size > max_size_bytes:
            raise ValidationError({
                "pdf_file": (
                    f"Le PDF ne doit pas dépasser {max_size_mb} Mo."
                )
            })

        pdf_bytes = uploaded_file.read()

        if not pdf_bytes:
            raise ValidationError({
                "pdf_file": "Le fichier PDF est vide."
            })

        if not isinstance(pdf_bytes, bytes):
            pdf_bytes = bytes(pdf_bytes)

        if len(pdf_bytes) > max_size_bytes:
            raise ValidationError({
                "pdf_file": (
                    f"Le PDF ne doit pas dépasser {max_size_mb} Mo."
                )
            })

        # PyMuPDF works from bytes; no local PDF path is required.
        try:
            with fitz.open(
                stream=pdf_bytes,
                filetype="pdf",
            ) as source_document:

                if source_document.needs_pass:
                    raise ValidationError({
                        "pdf_file": (
                            "Les PDF protégés par mot de passe "
                            "ne sont pas acceptés."
                        )
                    })

                page_count = source_document.page_count

                if page_count < 1:
                    raise ValidationError({
                        "pdf_file": "Le PDF ne contient aucune page."
                    })

                preview_bytes = None

                if generate_preview:
                    with fitz.open() as preview_document:
                        last_page = min(2, page_count - 1)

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
                    "Le fichier PDF est invalide, corrompu "
                    "ou impossible à lire."
                )
            }) from exc

    finally:
        # Essential: the upload must be readable again when
        # Django's FileField saves it to Cloudinary.
        try:
            uploaded_file.seek(0)
        except (AttributeError, OSError, ValueError):
            pass


def read_stored_file(file_field):
    """
    Read a Django FileField through its configured storage backend.

    Works with:
    - Cloudinary storage
    - Local Django FileSystemStorage
    - Other Django storage backends

    Returns file contents as bytes.
    """

    if not file_field:
        raise FileNotFoundError("Aucun fichier n'est associé au produit.")

    if not getattr(file_field, "name", None):
        raise FileNotFoundError("Le nom du fichier est introuvable.")

    storage = file_field.storage
    stored_name = file_field.name

    try:
        with storage.open(stored_name, "rb") as stored_file:
            file_bytes = stored_file.read()

    except requests.HTTPError as exc:
        response = exc.response

        status = response.status_code if response else "unknown"
        cloudinary_error = (
            response.headers.get("X-Cld-Error")
            if response
            else None
        )

        logger.exception(
            "Cloudinary read failed. File=%s Status=%s Cloudinary error=%s",
            stored_name,
            status,
            cloudinary_error,
        )

        raise OSError(
            f"Could not retrieve stored file: {stored_name}. "
            f"HTTP status: {status}. "
            f"Cloudinary error: {cloudinary_error or 'Unknown'}"
        ) from exc

    if not file_bytes:
        raise ValueError("Le fichier stocké est vide.")

    return file_bytes if isinstance(file_bytes, bytes) else bytes(file_bytes)




def save_product_preview(product, preview_bytes):
    """
    Save the generated PDF preview through the configured
    Django storage backend (Cloudinary in production).
    """

    if not preview_bytes:
        raise ValueError("Preview PDF is empty.")

    old_name = (
        product.preview_file.name
        if product.preview_file
        else None
    )

    filename = f"pdf-preview-{uuid.uuid4().hex}.pdf"

    # Upload using the storage configured on preview_file.
    product.preview_file.save(
        filename,
        ContentFile(preview_bytes),
        save=False,
    )

    new_name = product.preview_file.name

    # Save the new file reference in the database.
    product.save(update_fields=["preview_file"])

    # Remove the old preview after the new one has been saved.
    if old_name and old_name != new_name:
        try:
            product.preview_file.storage.delete(old_name)
        except Exception:
            logger.exception(
                "Could not delete old preview: %s",
                old_name,
            )

    return product.preview_file