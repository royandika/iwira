from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible

from apps.core.storage import SupabasePrivateStorage, is_supabase_storage_enabled

_DEFAULT_PRIVATE_ROOT = (Path(__file__).resolve().parent.parent.parent / 'private_media').resolve()


@deconstructible
class PrivateManuscriptStorage(Storage):
    """Stores manuscript & attachment uploads in Supabase private bucket or local PRIVATE_MEDIA_ROOT."""

    def __init__(self, location=None, base_url=None):
        self._explicit_location = location

    @property
    def base_location(self):
        if self._explicit_location is not None:
            return str(self._explicit_location)
        return str(getattr(settings, 'PRIVATE_MEDIA_ROOT', Path(settings.BASE_DIR) / 'private_media'))

    @property
    def location(self):
        return self.base_location

    def _use_supabase(self):
        if not is_supabase_storage_enabled():
            return False
        # Respect explicit local PRIVATE_MEDIA_ROOT overrides in tests unless explicitly forced.
        if self._explicit_location is not None:
            return False
        configured_root = Path(self.location).resolve()
        if configured_root != _DEFAULT_PRIVATE_ROOT and getattr(settings, 'SUPABASE_STORAGE_ENABLED', None) is not True:
            return False
        return True

    def _backend(self):
        if self._use_supabase():
            return SupabasePrivateStorage()
        return FileSystemStorage(location=self.location, base_url=None)

    def _open(self, name, mode='rb'):
        return self._backend()._open(name, mode=mode)

    def _save(self, name, content):
        return self._backend()._save(name, content)

    def delete(self, name):
        return self._backend().delete(name)

    def exists(self, name):
        return self._backend().exists(name)

    def size(self, name):
        return self._backend().size(name)

    def path(self, name):
        backend = self._backend()
        if hasattr(backend, 'path'):
            return backend.path(name)
        raise NotImplementedError('Berkas privat tersimpan di Supabase Storage dan tidak memiliki path lokal.')

    def url(self, name):
        raise ValueError('Berkas naskah bersifat privat dan hanya dapat diunduh melalui endpoint terotorisasi.')
