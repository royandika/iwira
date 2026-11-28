import tempfile
from pathlib import Path

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.test.client import RequestFactory
from django.urls import reverse

from apps.communication.models import attachment_upload_path
from apps.communication.services import send_conversation_message
from apps.submission.admin import (
    EditorAssignmentAdmin,
    EditorialReviewAdmin,
    ManuscriptSubmissionAdmin,
    ManuscriptVersionAdmin,
    SubmissionHistoryAdmin,
)
from apps.submission.models import (
    EditorAssignment,
    EditorialReview,
    ManuscriptSubmission,
    ManuscriptVersion,
    SubmissionHistory,
    manuscript_upload_path,
)
from apps.submission.workflow import create_author_submission

User = get_user_model()


class SecurityAuditAndDeploymentTests(TestCase):
    """Security, path-traversal, CSRF, XSS, SQLi, UI availability, and history-retention audit tests."""

    def setUp(self):
        self._tmp_root = tempfile.TemporaryDirectory()
        self._tmp_private = Path(self._tmp_root.name) / 'private_media'
        self._tmp_public = Path(self._tmp_root.name) / 'media'
        self._tmp_private.mkdir(parents=True, exist_ok=True)
        self._tmp_public.mkdir(parents=True, exist_ok=True)
        self._override = override_settings(
            PRIVATE_MEDIA_ROOT=self._tmp_private,
            MEDIA_ROOT=self._tmp_public,
        )
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.addCleanup(self._tmp_root.cleanup)

        self.admin = User.objects.create_user(
            email='audit-admin@iwira.test',
            password='Password123!',
            role=User.Role.ADMIN,
            is_active=True,
            is_staff=True,
            is_superuser=True,
            email_verified=True,
            first_name='Audit',
            last_name='Admin',
        )
        self.author = User.objects.create_user(
            email='audit-author@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Audit',
            last_name='Author',
        )

    def test_path_traversal_sanitized_on_upload_and_download(self):
        sub = create_author_submission(
            self.author,
            {
                'title': 'Uji Path Traversal',
                'subtitle': '',
                'category': 'Sains & Teknologi',
                'keywords': 'keamanan',
                'service_package': 'Akademik & Buku Ajar',
                'estimated_pages': 120,
                'synopsis': 'Pengujian keamanan path berkas.',
            },
            uploaded_file=SimpleUploadedFile(
                '..\\..\\etc\\passwd.pdf',
                b'%PDF-1.4\n%SAFE-CHECK%\n%%EOF\n',
                content_type='application/pdf',
            ),
            submit_now=True,
        )
        ver = sub.versions.first()
        self.assertNotIn('..', ver.file.name)
        self.assertNotIn('\\', ver.file.name)
        resolved = (Path(self._tmp_private) / ver.file.name).resolve()
        self.assertTrue(resolved.is_relative_to(Path(self._tmp_private).resolve()))

        # Direct helper verification
        dummy_ver = type('V', (), {'submission': sub, 'submission_id': sub.pk, 'version_number': 2})()
        cleaned = manuscript_upload_path(dummy_ver, '../../secret/../../evil name.pdf')
        self.assertNotIn('..', cleaned)
        self.assertTrue(cleaned.endswith('v2_evil_name.pdf'))

        msg = send_conversation_message(
            sub,
            self.author,
            'Lampiran aman',
            attachment_file=SimpleUploadedFile('../../../boot.ini.pdf', b'%PDF-1.4\n%ATT%\n%%EOF\n'),
        )
        att = msg.attachments.first()
        self.assertNotIn('..', att.file.name)
        self.assertTrue((Path(self._tmp_private) / att.file.name).resolve().is_relative_to(Path(self._tmp_private).resolve()))
        dummy_att = type('A', (), {'message': msg})()
        cleaned_att = attachment_upload_path(dummy_att, '..\\..\\hack.pdf')
        self.assertNotIn('..', cleaned_att)

        # Download header strips traversal characters
        self.client.force_login(self.author)
        dl = self.client.get(reverse('dashboard:download_manuscript', kwargs={'version_id': ver.pk}))
        self.assertEqual(dl.status_code, 200)
        self.assertIn(b'%SAFE-CHECK%', b''.join(dl.streaming_content))
        dl.close()
        self.assertNotIn('..', dl['Content-Disposition'])
        self.assertNotIn('\\', dl['Content-Disposition'])

    def test_csrf_protection_enforced_and_security_headers_present(self):
        csrf_client = Client(enforce_csrf_checks=True)
        resp_login = csrf_client.post(reverse('auth:login'), {'username': self.author.email, 'password': 'Password123!'})
        self.assertEqual(resp_login.status_code, 403)

        home_resp = self.client.get(reverse('public:home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertEqual(home_resp['X-Frame-Options'], 'DENY')
        self.assertEqual(home_resp['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(home_resp['Referrer-Policy'], 'same-origin')

    def test_xss_escaping_and_sql_injection_safety(self):
        xss_payload = '<script>alert("xss-iwira")</script>'
        sub = create_author_submission(
            self.author,
            {
                'title': f'Judul {xss_payload}',
                'subtitle': '',
                'category': 'Sains & Teknologi',
                'keywords': xss_payload,
                'service_package': 'Akademik & Buku Ajar',
                'estimated_pages': 120,
                'synopsis': f'Sinopsis aman {xss_payload}',
            },
            uploaded_file=SimpleUploadedFile('xss.pdf', b'%PDF-1.4\n%%EOF\n'),
            submit_now=True,
        )
        send_conversation_message(sub, self.author, f'Pesan {xss_payload}')

        self.client.force_login(self.author)
        html = self.client.get(reverse('dashboard:my_submission_detail', kwargs={'pk': sub.pk})).content.decode('utf-8')
        self.assertNotIn(xss_payload, html)
        self.assertIn('&lt;script&gt;alert(&quot;xss-iwira&quot;)&lt;/script&gt;', html)

        # SQL injection payloads in query filters handled cleanly via Django ORM parameterization
        sqli_resp = self.client.get(reverse('public:books'), {'q': "' OR 1=1; --", 'category': "'; DROP TABLE books;--"})
        self.assertEqual(sqli_resp.status_code, 200)

        self.client.force_login(self.admin)
        sub_sqli = self.client.get(reverse('dashboard:submissions'), {'status': "' OR '1'='1"})
        self.assertEqual(sub_sqli.status_code, 200)

    def test_admin_prevents_deleting_submission_history_and_submitted_records(self):
        sub = create_author_submission(
            self.author,
            {
                'title': 'Naskah Audit Trail',
                'subtitle': '',
                'category': 'Sains & Teknologi',
                'keywords': 'audit',
                'service_package': 'Akademik & Buku Ajar',
                'estimated_pages': 100,
                'synopsis': 'Menguji proteksi histori.',
            },
            uploaded_file=SimpleUploadedFile('audit.pdf', b'%PDF-1.4\n%%EOF\n'),
            submit_now=True,
        )
        draft = create_author_submission(
            self.author,
            {
                'title': 'Draft Boleh Dihapus Admin',
                'subtitle': '',
                'category': 'Sains & Teknologi',
                'keywords': 'draft',
                'service_package': 'Akademik & Buku Ajar',
                'estimated_pages': 100,
                'synopsis': 'Draft belum diajukan.',
            },
            submit_now=False,
        )

        rf = RequestFactory()
        req = rf.get('/admin/')
        req.user = self.admin
        site = AdminSite()

        sub_admin = ManuscriptSubmissionAdmin(ManuscriptSubmission, site)
        self.assertFalse(sub_admin.has_delete_permission(req, obj=sub))
        self.assertTrue(sub_admin.has_delete_permission(req, obj=draft))
        self.assertFalse(SubmissionHistoryAdmin(SubmissionHistory, site).has_delete_permission(req))
        self.assertFalse(ManuscriptVersionAdmin(ManuscriptVersion, site).has_delete_permission(req))
        self.assertFalse(EditorAssignmentAdmin(EditorAssignment, site).has_delete_permission(req))
        self.assertFalse(EditorialReviewAdmin(EditorialReview, site).has_delete_permission(req))

    def test_ui_public_auth_dashboard_routes_and_static_assets(self):
        # Public website & Auth pages
        for url in (
            reverse('public:home'),
            reverse('public:about'),
            reverse('public:services'),
            reverse('public:author_guide'),
            reverse('public:books'),
            reverse('public:authors'),
            reverse('public:announcements'),
            reverse('public:contact'),
            reverse('auth:login'),
            reverse('auth:register'),
            reverse('auth:password_reset'),
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Expected 200 for {url}')

        # Verify critical static CSS/JS files exist on disk
        for static_rel in (
            'dashboard/css/style.css',
            'dashboard/js/bundle.js',
            'public/css/MainLayout.CKfR9JkY.css',
            'public/js/page.B9rN1Mby.js',
        ):
            self.assertTrue((Path('static') / static_rel).is_file(), f'Missing static asset: {static_rel}')
