import tempfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from PIL import Image

from apps.catalog.models import (
    Book,
    BookAuthor,
    BookCategory,
    CatalogListing,
    CatalogListingChannel,
    Publication,
    SalesChannel,
    ensure_default_sales_channels,
)
from apps.submission.models import ManuscriptSubmission

User = get_user_model()


def _make_cover(name='qa-cover.png'):
    buf = BytesIO()
    Image.new('RGB', (120, 180), color=(40, 100, 160)).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


class Phase06RegressionAndPerformanceQATests(TestCase):
    """Phase 06 negative permission assertions, auth regression, and N+1 constant-query verification."""

    def setUp(self):
        self._tmp_root = tempfile.TemporaryDirectory()
        self._tmp_media = Path(self._tmp_root.name) / 'media'
        self._tmp_media.mkdir(parents=True, exist_ok=True)
        self._override = override_settings(MEDIA_ROOT=self._tmp_media)
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.addCleanup(self._tmp_root.cleanup)

        self.publisher = User.objects.create_user(
            email='pub-qa@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            is_active=True,
            email_verified=True,
            first_name='Sinta',
            last_name='Penerbit',
        )
        self.editor = User.objects.create_user(
            email='ed-qa@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Andi',
            last_name='Editor',
        )
        self.author = User.objects.create_user(
            email='auth-qa@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Budi',
            last_name='Penulis',
        )
        self.category = BookCategory.objects.create(name='QA Teknologi', is_active=True)
        ensure_default_sales_channels()

    def test_anonymous_dashboard_access_blocked_and_auth_login_logout_flow(self):
        """Unauthenticated users cannot view dashboard routes; login/logout works cleanly."""
        for url_name in (
            'dashboard:index',
            'dashboard:publisher_home',
            'dashboard:editor_home',
            'dashboard:author_home',
            'dashboard:submissions',
            'dashboard:books',
            'dashboard:catalog',
        ):
            res = self.client.get(reverse(url_name))
            self.assertEqual(res.status_code, 302, f'{url_name} must redirect anonymous users')
            self.assertIn(reverse('auth:login'), res.url)

        # Signup page renders cleanly (200) and login -> dashboard -> logout -> blocked
        self.assertEqual(self.client.get(reverse('auth:register')).status_code, 200)
        login_res = self.client.post(reverse('auth:login'), {
            'username': self.author.email,
            'password': 'Password123!',
        }, follow=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:author_home')).status_code, 200)

        self.client.post(reverse('auth:logout'))
        after_logout = self.client.get(reverse('dashboard:author_home'))
        self.assertEqual(after_logout.status_code, 302)
        self.assertIn(reverse('auth:login'), after_logout.url)

    def test_negative_permission_matrix_for_author_editor_publisher_and_hidden_catalog(self):
        """Verify all negative tests required by Phase 06."""
        sub = ManuscriptSubmission.objects.create(
            title='Naskah Negative QA',
            author=self.author,
            assigned_editor=self.editor,
            category='Sains & Teknologi',
            synopsis='Sinopsis QA.',
            current_status=ManuscriptSubmission.STATUS_SUBMITTED,
        )
        book = Book.objects.create(
            title='Buku Negative QA',
            slug='buku-negative-qa',
            category=self.category,
            description='Deskripsi QA.',
            cover=_make_cover('neg-qa.png'),
        )
        BookAuthor.objects.create(book=book, author=self.author, role=BookAuthor.ROLE_PRIMARY, display_order=1)
        pub = Publication.objects.create(
            book=book,
            isbn='978-602-441-123-7',
            publication_year=2026,
            pages=180,
            format='15.5 x 23 cm',
            paper='Bookpaper 72 GSM',
            production_status=Publication.STATUS_PUBLISHED,
        )
        listing = CatalogListing.objects.create(publication=pub, is_visible=False, price=80000)

        # 1. Published + hidden book MUST NOT appear in public catalog or detail
        self.assertNotContains(self.client.get(reverse('public:books')), book.title)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[book.slug])).status_code, 404)

        # 2. Author cannot publish or assign editor
        self.client.force_login(self.author)
        self.assertEqual(
            self.client.post(reverse('dashboard:book_edit', args=[book.pk]), {
                'action_type': 'publication_transition',
                'target_status': Publication.STATUS_PUBLISHED,
            }).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('dashboard:submission_detail', args=[sub.pk]), {
                'action_type': 'assign_editor',
                'assigned_editor': self.editor.pk,
            }).status_code,
            403,
        )

        # 3. Editor cannot publish or change catalog price
        self.client.force_login(self.editor)
        self.assertEqual(
            self.client.post(reverse('dashboard:book_edit', args=[book.pk]), {
                'action_type': 'publication_transition',
                'target_status': Publication.STATUS_PUBLISHED,
            }).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse('dashboard:catalog_manage', args=[listing.pk]), {
                'price': '50000',
                'is_visible': 'on',
            }).status_code,
            403,
        )
        listing.refresh_from_db()
        self.assertEqual(int(listing.price), 80000)
        self.assertFalse(listing.is_visible)

        # 4. Publisher cannot modify sensitive Admin settings/users unless granted permission
        self.client.force_login(self.publisher)
        for admin_url in ('dashboard:settings', 'dashboard:users', 'dashboard:user_create', 'dashboard:activity_logs'):
            self.assertEqual(
                self.client.get(reverse(admin_url)).status_code,
                403,
                f'Publisher should receive 403 on admin endpoint {admin_url}',
            )

    def _seed_dataset(self, count, start_idx):
        shopee = SalesChannel.objects.get(code='shopee')
        for idx in range(start_idx, start_idx + count):
            sub = ManuscriptSubmission.objects.create(
                title=f'Naskah Perf {idx}',
                author=self.author,
                assigned_editor=self.editor,
                category='Sains & Teknologi',
                synopsis='Sinopsis performa.',
                current_status=ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
            )
            book = Book.objects.create(
                title=f'Buku Perf {idx}',
                slug=f'buku-perf-{idx}',
                category=self.category,
                description='Deskripsi performa.',
                cover=_make_cover(f'perf-{idx}.png'),
                source_submission=sub,
            )
            BookAuthor.objects.create(book=book, author=self.author, role=BookAuthor.ROLE_PRIMARY, display_order=1)
            isbn_num = 10 + idx
            # Compute valid ISBN-13 check digit dynamically for 9786024411{idx:02d}
            prefix = f'9786024411{isbn_num:02d}'
            total = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(prefix))
            check = (10 - (total % 10)) % 10
            pub = Publication.objects.create(
                book=book,
                isbn=f'{prefix[:3]}-{prefix[3:6]}-{prefix[6:9]}-{prefix[9:]}-{check}',
                publication_year=2026,
                pages=200,
                format='15.5 x 23 cm',
                paper='Bookpaper 72 GSM',
                production_status=Publication.STATUS_PUBLISHED,
            )
            listing = CatalogListing.objects.create(
                publication=pub,
                is_visible=True,
                display_order=idx,
                price=90000,
            )
            CatalogListingChannel.objects.create(
                catalog_listing=listing,
                channel=shopee,
                url=f'https://shopee.co.id/perf-{idx}',
            )

    def _measure_queries(self, url, params=None):
        with CaptureQueriesContext(connection) as ctx:
            res = self.client.get(url, params or {})
        self.assertEqual(res.status_code, 200)
        return len(ctx)

    def test_no_n_plus_one_queries_across_list_and_catalog_views(self):
        """Query count on submission, book, publication, catalog, and public catalog pages stays bounded (O(1))."""
        self._seed_dataset(1, start_idx=1)
        self.client.force_login(self.publisher)
        sub_first = ManuscriptSubmission.objects.first()

        baseline = {
            'dt_submissions': self._measure_queries(reverse('dashboard:dt_submissions'), {'draw': 1, 'start': 0, 'length': 20}),
            'submission_detail': self._measure_queries(reverse('dashboard:submission_detail', args=[sub_first.pk])),
            'dt_books': self._measure_queries(reverse('dashboard:dt_books'), {'draw': 1, 'start': 0, 'length': 20}),
            'dt_isbn': self._measure_queries(reverse('dashboard:dt_isbn'), {'draw': 1, 'start': 0, 'length': 20}),
            'catalog_list': self._measure_queries(reverse('dashboard:catalog')),
            'public_books': self._measure_queries(reverse('public:books')),
        }

        # Add 6 more complete records (7x data size); query counts must not scale linearly
        self._seed_dataset(6, start_idx=2)
        scaled = {
            'dt_submissions': self._measure_queries(reverse('dashboard:dt_submissions'), {'draw': 1, 'start': 0, 'length': 20}),
            'submission_detail': self._measure_queries(reverse('dashboard:submission_detail', args=[sub_first.pk])),
            'dt_books': self._measure_queries(reverse('dashboard:dt_books'), {'draw': 1, 'start': 0, 'length': 20}),
            'dt_isbn': self._measure_queries(reverse('dashboard:dt_isbn'), {'draw': 1, 'start': 0, 'length': 20}),
            'catalog_list': self._measure_queries(reverse('dashboard:catalog')),
            'public_books': self._measure_queries(reverse('public:books')),
        }

        for endpoint in baseline:
            delta = scaled[endpoint] - baseline[endpoint]
            self.assertLessEqual(
                delta,
                1,
                f'N+1 regression detected on {endpoint}: baseline={baseline[endpoint]}, scaled={scaled[endpoint]}',
            )
