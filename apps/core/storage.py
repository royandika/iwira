"""Storage backends supporting local filesystem and Supabase Storage (for Vercel serverless)."""

import json
import mimetypes
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible

_DEFAULT_MEDIA_ROOT = (Path(__file__).resolve().parent.parent.parent / 'media').resolve()


def _get_supabase_api_key():
    return (
        getattr(settings, 'SUPABASE_SECRET_KEY', '')
        or getattr(settings, 'SUPABASE_SERVICE_ROLE_KEY', '')
        or ''
    ).strip()


def is_supabase_storage_enabled():
    """Return True when Supabase Storage credentials and toggle are active."""
    explicit = getattr(settings, 'SUPABASE_STORAGE_ENABLED', None)
    if explicit is not None:
        return bool(explicit)
    return bool(
        getattr(settings, 'SUPABASE_URL', '').strip()
        and _get_supabase_api_key()
    )


def _normalize_object_name(name):
    raw = str(name or '').replace('\\', '/').lstrip('/')
    parts = [part for part in raw.split('/') if part and part != '.']
    if not parts or any(part == '..' for part in parts):
        raise ValueError(f'Path objek penyimpanan tidak valid: {name!r}')
    return str(PurePosixPath(*parts))


@deconstructible
class BaseSupabaseStorage(Storage):
    """Minimal zero-dependency Django Storage backend backed by Supabase Storage REST API."""

    default_bucket_setting = 'SUPABASE_PUBLIC_BUCKET'
    default_bucket_fallback = 'iwira-public-media'

    def __init__(self, bucket_name=None, supabase_url=None, service_key=None):
        self._bucket_name = bucket_name
        self._supabase_url = supabase_url
        self._service_key = service_key

    @property
    def supabase_url(self):
        url = (self._supabase_url or getattr(settings, 'SUPABASE_URL', '') or '').strip().rstrip('/')
        if not url:
            raise ValueError('SUPABASE_URL belum dikonfigurasi.')
        return url

    @property
    def service_key(self):
        key = (self._service_key or _get_supabase_api_key() or '').strip()
        if not key:
            raise ValueError('SUPABASE_SECRET_KEY / SUPABASE_SERVICE_ROLE_KEY belum dikonfigurasi.')
        if key.startswith('sb_publishable_'):
            raise ValueError(
                'Publishable key (sb_publishable_...) tidak dapat digunakan untuk server-side storage; '
                'gunakan Secret key (sb_secret_...) atau legacy service_role key.'
            )
        return key

    @property
    def bucket_name(self):
        return (
            self._bucket_name
            or getattr(settings, self.default_bucket_setting, '')
            or self.default_bucket_fallback
        ).strip()

    @property
    def timeout(self):
        return int(getattr(settings, 'SUPABASE_STORAGE_TIMEOUT', 20) or 20)

    def _quote_path(self, name):
        normalized = _normalize_object_name(name)
        return '/'.join(urllib.parse.quote(part, safe='') for part in normalized.split('/'))

    def _object_endpoint(self, name):
        return f'{self.supabase_url}/storage/v1/object/{self.bucket_name}/{self._quote_path(name)}'

    def _headers(self, extra=None):
        key = self.service_key
        if key.startswith('sb_secret_'):
            # New Supabase secret keys (sb_secret_...) are not JWTs and must use the apikey header only.
            headers = {'apikey': key}
        else:
            headers = {
                'Authorization': f'Bearer {key}',
                'apikey': key,
            }
        if extra:
            headers.update(extra)
        return headers

    def _request(self, method, url, data=None, extra_headers=None):
        req = urllib.request.Request(
            url,
            data=data,
            headers=self._headers(extra_headers),
            method=method,
        )
        return urllib.request.urlopen(req, timeout=self.timeout)

    def _open(self, name, mode='rb'):
        normalized = _normalize_object_name(name)
        try:
            with self._request('GET', self._object_endpoint(normalized)) as resp:
                return ContentFile(resp.read(), name=normalized)
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404):
                raise FileNotFoundError(f'Berkas tidak ditemukan di Supabase Storage: {normalized}') from exc
            raise

    def _save(self, name, content):
        normalized = _normalize_object_name(name)
        if hasattr(content, 'seek'):
            content.seek(0)
        payload = content.read()
        if isinstance(payload, str):
            payload = payload.encode('utf-8')
        content_type = (
            getattr(content, 'content_type', None)
            or mimetypes.guess_type(normalized)[0]
            or 'application/octet-stream'
        )
        self._request(
            'POST',
            self._object_endpoint(normalized),
            data=payload,
            extra_headers={
                'Content-Type': content_type,
                'x-upsert': 'true',
            },
        )
        return normalized

    def exists(self, name):
        normalized = _normalize_object_name(name)
        try:
            with self._request('HEAD', self._object_endpoint(normalized)):
                return True
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404):
                return False
            if exc.code == 405:
                info_url = (
                    f'{self.supabase_url}/storage/v1/object/info/'
                    f'{self.bucket_name}/{self._quote_path(normalized)}'
                )
                try:
                    with self._request('GET', info_url):
                        return True
                except urllib.error.HTTPError as info_exc:
                    if info_exc.code in (400, 404):
                        return False
                    raise
            raise

    def size(self, name):
        normalized = _normalize_object_name(name)
        try:
            with self._request('HEAD', self._object_endpoint(normalized)) as resp:
                length = resp.headers.get('Content-Length')
                return int(length) if length is not None else 0
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404):
                raise FileNotFoundError(f'Berkas tidak ditemukan di Supabase Storage: {normalized}') from exc
            raise

    def delete(self, name):
        if not name:
            return
        normalized = _normalize_object_name(name)
        endpoint = f'{self.supabase_url}/storage/v1/object/{self.bucket_name}'
        body = json.dumps({'prefixes': [normalized]}).encode('utf-8')
        try:
            with self._request('DELETE', endpoint, data=body, extra_headers={'Content-Type': 'application/json'}):
                return
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404):
                return
            raise


@deconstructible
class SupabasePublicStorage(BaseSupabaseStorage):
    """Public media storage on Supabase Storage (book covers, article images, user avatars)."""

    default_bucket_setting = 'SUPABASE_PUBLIC_BUCKET'
    default_bucket_fallback = 'iwira-public-media'

    def url(self, name):
        return (
            f'{self.supabase_url}/storage/v1/object/public/'
            f'{self.bucket_name}/{self._quote_path(name)}'
        )


@deconstructible
class SupabasePrivateStorage(BaseSupabaseStorage):
    """Private media storage on Supabase Storage without public URL exposure."""

    default_bucket_setting = 'SUPABASE_PRIVATE_BUCKET'
    default_bucket_fallback = 'iwira-private-media'

    def url(self, name):
        raise ValueError('Berkas naskah bersifat privat dan hanya dapat diunduh melalui endpoint terotorisasi.')


@deconstructible
class DynamicPublicMediaStorage(Storage):
    """Routes default FileField/ImageField storage to Supabase Public Bucket or local MEDIA_ROOT."""

    def _use_supabase(self):
        if not is_supabase_storage_enabled():
            return False
        configured_root = Path(getattr(settings, 'MEDIA_ROOT', _DEFAULT_MEDIA_ROOT)).resolve()
        if configured_root != _DEFAULT_MEDIA_ROOT and getattr(settings, 'SUPABASE_STORAGE_ENABLED', None) is not True:
            return False
        return True

    def _backend(self):
        if self._use_supabase():
            return SupabasePublicStorage()
        return FileSystemStorage(
            location=getattr(settings, 'MEDIA_ROOT', _DEFAULT_MEDIA_ROOT),
            base_url=getattr(settings, 'MEDIA_URL', '/media/'),
        )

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

    def url(self, name):
        return self._backend().url(name)

    def path(self, name):
        backend = self._backend()
        if hasattr(backend, 'path'):
            return backend.path(name)
        raise NotImplementedError('Backend penyimpanan jarak jauh tidak memiliki path lokal.')
