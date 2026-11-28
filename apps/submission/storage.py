from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateManuscriptStorage(FileSystemStorage):
    """Stores manuscript uploads outside public MEDIA_ROOT so direct media URLs cannot expose files."""

    def __init__(self, location=None, base_url=None):
        super().__init__(
            location=location or getattr(settings, 'PRIVATE_MEDIA_ROOT', settings.BASE_DIR / 'private_media'),
            base_url=None,
        )

    @property
    def base_location(self):
        return str(getattr(settings, 'PRIVATE_MEDIA_ROOT', Path(settings.BASE_DIR) / 'private_media'))

    @property
    def location(self):
        return str(getattr(settings, 'PRIVATE_MEDIA_ROOT', Path(settings.BASE_DIR) / 'private_media'))

    def url(self, name):
        raise ValueError('Berkas naskah bersifat privat dan hanya dapat diunduh melalui endpoint terotorisasi.')
