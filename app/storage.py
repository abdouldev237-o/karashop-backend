import os

import cloudinary
import requests

from cloudinary_storage.storage import RawMediaCloudinaryStorage
from django.core.files.base import ContentFile
from django.utils.deconstruct import deconstructible


@deconstructible
class AuthenticatedRawMediaCloudinaryStorage(
    RawMediaCloudinaryStorage
):
    """
    Cloudinary storage for private original PDF files.

    New uploads:
        resource_type = raw
        type = authenticated

    Existing public PDFs:
        A temporary public fallback is supported during migration.
        Re-upload existing files to make them private.
    """

    def _upload(self, name, content):
        options = {
            "resource_type": "raw",
            "type": "authenticated",
            "use_filename": True,
            "unique_filename": True,
            "overwrite": False,
            "tags": self.TAG,
        }

        folder = os.path.dirname(name)

        if folder:
            options["folder"] = folder

        return cloudinary.uploader.upload(
            content,
            **options,
        )

    def _get_url(self, name):
        public_id = self._prepend_prefix(name)

        url, _ = cloudinary.utils.cloudinary_url(
            public_id,
            resource_type="raw",
            type="authenticated",
            sign_url=True,
            secure=True,
        )

        return url

    def _get_legacy_public_url(self, name):
        """
        Temporary compatibility with PDFs uploaded previously
        using the default public Cloudinary delivery type.
        """

        public_id = self._prepend_prefix(name)

        url, _ = cloudinary.utils.cloudinary_url(
            public_id,
            resource_type="raw",
            type="upload",
            secure=True,
        )

        return url

    def _open(self, name, mode="rb"):
        authenticated_url = self._get_url(name)

        response = requests.get(
            authenticated_url,
            timeout=(10, 60),
        )

        # Temporary fallback for existing public uploads.
        if response.status_code in (401, 403, 404):
            legacy_url = self._get_legacy_public_url(name)

            legacy_response = requests.get(
                legacy_url,
                timeout=(10, 60),
            )

            legacy_response.raise_for_status()
            response = legacy_response
        else:
            response.raise_for_status()

        stored_file = ContentFile(response.content)
        stored_file.name = name
        stored_file.mode = mode

        return stored_file

    def delete(self, name):
        public_id = self._prepend_prefix(name)

        # Try the new authenticated assets first, then older public assets.
        for delivery_type in ("authenticated", "upload"):
            result = cloudinary.uploader.destroy(
                public_id,
                resource_type="raw",
                type=delivery_type,
                invalidate=True,
            )

            if result.get("result") == "ok":
                return True

        return False