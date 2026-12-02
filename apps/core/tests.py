import io
import json
import os
import tempfile
import urllib.error
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import SuspiciousFileOperation
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from apps.content.models import Article
from apps.core.models import PublicPageContentStore
from apps.core.storage import (
    DynamicPublicMediaStorage,
    SupabasePrivateStorage,
    SupabasePublicStorage,
    _normalize_object_name,
)
from apps.public.page_content_store import (
    get_public_page_content,
    get_website_seo_settings,
    save_public_page_content,
    save_website_seo_settings,
)
from apps.submission.storage import PrivateManuscriptStorage


class _FakeHTTPResponse:
    def __init__(self, body=b'', status=200, headers=None):
        self._body = body
        self.status = status
        self.headers = headers or {}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class SupabaseStorageTests(TestCase):
    """Tests for Supabase Public & Private Storage backends and Dynamic/Private delegation."""

    def test_supabase_public_and_private_storage_crud_and_security(self):
        objects = {}

        def fake_urlopen(req, timeout=20):
            url = req.full_url
            method = req.get_method()
            marker = '/storage/v1/object/'
            idx = url.index(marker) + len(marker)
            tail = url[idx:]
            if method == 'DELETE':
                bucket = tail.split('/', 1)[0]
                payload = json.loads(req.data.decode('utf-8'))
                for prefix in payload.get('prefixes', []):
                    objects.pop((bucket, prefix), None)
                return _FakeHTTPResponse(b'{}', status=200)

            bucket, key = tail.split('/', 1)
            if method == 'POST':
                objects[(bucket, key)] = (req.data, req.headers.get('Content-type', 'application/octet-stream'))
                return _FakeHTTPResponse(b'{"Key":"ok"}', status=200)
            if method == 'HEAD':
                if (bucket, key) not in objects:
                    raise urllib.error.HTTPError(url, 404, 'Not Found', {}, io.BytesIO(b''))
                data, ctype = objects[(bucket, key)]
                return _FakeHTTPResponse(b'', status=200, headers={'Content-Length': str(len(data)), 'Content-Type': ctype})
            if method == 'GET':
                if (bucket, key) not in objects:
                    raise urllib.error.HTTPError(url, 404, 'Not Found', {}, io.BytesIO(b''))
                data, ctype = objects[(bucket, key)]
                return _FakeHTTPResponse(data, status=200, headers={'Content-Length': str(len(data)), 'Content-Type': ctype})
            raise AssertionError(f'Unexpected HTTP method: {method}')

        with override_settings(
            SUPABASE_URL='https://proj.supabase.co',
            SUPABASE_SERVICE_ROLE_KEY='service-secret-key',
            SUPABASE_PUBLIC_BUCKET='pub-bucket',
            SUPABASE_PRIVATE_BUCKET='priv-bucket',
            SUPABASE_STORAGE_ENABLED=True,
        ), patch('urllib.request.urlopen', side_effect=fake_urlopen):
            pub = SupabasePublicStorage()
            priv = SupabasePrivateStorage()

            saved_pub = pub.save('books/covers/2026/cover.png', SimpleUploadedFile('cover.png', b'\x89PNG\r\n\x1a\n', content_type='image/png'))
            self.assertEqual(saved_pub, 'books/covers/2026/cover.png')
            self.assertTrue(pub.exists(saved_pub))
            self.assertEqual(pub.size(saved_pub), 8)
            self.assertEqual(
                pub.url(saved_pub),
                'https://proj.supabase.co/storage/v1/object/public/pub-bucket/books/covers/2026/cover.png',
            )
            with pub.open(saved_pub, 'rb') as f:
                self.assertEqual(f.read(), b'\x89PNG\r\n\x1a\n')
            pub.delete(saved_pub)
            self.assertFalse(pub.exists(saved_pub))

            # Private storage delegates from PrivateManuscriptStorage & blocks .url()
            ms_storage = PrivateManuscriptStorage()
            saved_priv = ms_storage.save('manuscripts/IWR-2026-0001/v1_test.pdf', SimpleUploadedFile('v1_test.pdf', b'%PDF-1.4\n%%EOF\n'))
            self.assertTrue(ms_storage.exists(saved_priv))
            with ms_storage.open(saved_priv, 'rb') as f:
                self.assertEqual(f.read(), b'%PDF-1.4\n%%EOF\n')
            with self.assertRaises(ValueError):
                ms_storage.url(saved_priv)
            with self.assertRaises((ValueError, SuspiciousFileOperation)):
                priv.save('../../etc/passwd', SimpleUploadedFile('passwd', b'x'))
            with self.assertRaises(ValueError):
                _normalize_object_name('../../etc/passwd')

            # DynamicPublicMediaStorage delegates to SupabasePublicStorage when enabled
            dyn = DynamicPublicMediaStorage()
            dyn_name = dyn.save('avatars/test.png', SimpleUploadedFile('test.png', b'1234'))
            self.assertIn('https://proj.supabase.co/storage/v1/object/public/pub-bucket/', dyn.url(dyn_name))

    def test_modern_sb_secret_key_headers_and_publishable_key_rejection(self):
        captured_headers = {}

        def fake_urlopen(req, timeout=20):
            if req.get_method() == 'HEAD':
                raise urllib.error.HTTPError(req.full_url, 404, 'Not Found', {}, io.BytesIO(b''))
            captured_headers.update(dict(req.headers))
            return _FakeHTTPResponse(b'{"Key":"ok"}', status=200)

        with override_settings(
            SUPABASE_URL='https://proj.supabase.co',
            SUPABASE_SECRET_KEY='sb_secret_modern_example',
            SUPABASE_SERVICE_ROLE_KEY='',
            SUPABASE_PUBLIC_BUCKET='pub-bucket',
            SUPABASE_STORAGE_ENABLED=True,
        ), patch('urllib.request.urlopen', side_effect=fake_urlopen):
            pub = SupabasePublicStorage()
            pub.save('articles/modern.png', SimpleUploadedFile('modern.png', b'pngbytes'))
            self.assertEqual(captured_headers.get('Apikey'), 'sb_secret_modern_example')
            self.assertNotIn('Authorization', captured_headers)

        with override_settings(
            SUPABASE_URL='https://proj.supabase.co',
            SUPABASE_SECRET_KEY='sb_publishable_wrong_key',
            SUPABASE_SERVICE_ROLE_KEY='',
            SUPABASE_STORAGE_ENABLED=True,
        ):
            pub = SupabasePublicStorage()
            with self.assertRaises(ValueError):
                pub._headers()


class DatabasePageContentStoreAndCleanupTests(TestCase):
    """Tests for DB-backed PublicPageContentStore (Vercel-safe) and post-commit media cleanup."""

    def test_db_page_content_store_persists_without_filesystem_writes_on_vercel(self):
        with patch.dict(os.environ, {'VERCEL': '1'}):
            save_public_page_content(
                'layanan',
                ['title', 'lead'],
                {'title': 'Layanan Serverless DB', 'lead': 'Tersimpan aman di PostgreSQL/SQLite'},
            )
            save_website_seo_settings({'site_name': 'Iwira Serverless'})

            row = PublicPageContentStore.objects.get(key='layanan')
            self.assertEqual(row.data['title'], 'Layanan Serverless DB')
            self.assertEqual(get_public_page_content('layanan')['title'], 'Layanan Serverless DB')
            self.assertEqual(get_website_seo_settings()['site_name'], 'Iwira Serverless')

    def test_article_cover_cleanup_on_replace_and_delete(self):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)

        def _img(name):
            buf = io.BytesIO()
            Image.new('RGB', (60, 60), color=(10, 20, 30)).save(buf, format='PNG')
            return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')

        with override_settings(MEDIA_ROOT=Path(tmp_dir.name)):
            with self.captureOnCommitCallbacks(execute=True):
                art = Article.objects.create(
                    title='Artikel Uji Cleanup Media',
                    content='Konten uji cleanup.',
                    cover_image=_img('first.png'),
                )
            first_path = Path(tmp_dir.name) / art.cover_image.name
            self.assertTrue(first_path.is_file())

            with self.captureOnCommitCallbacks(execute=True):
                art.cover_image = _img('second.png')
                art.save()
            second_path = Path(tmp_dir.name) / art.cover_image.name
            self.assertFalse(first_path.exists())
            self.assertTrue(second_path.is_file())

            with self.captureOnCommitCallbacks(execute=True):
                art.delete()
            self.assertFalse(second_path.exists())
