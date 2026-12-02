import tempfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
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
)
from apps.catalog.services import (
    InvalidPublicationTransition,
    add_publication_to_catalog,
    create_book_from_submission,
    toggle_catalog_listing_visibility,
    transition_publication_status,
)
from apps.submission.models import ManuscriptSubmission

User = get_user_model()


def make_test_cover(name='cover.png'):
    buf = BytesIO()
    Image.new('RGB', (120, 180), color=(30, 80, 140)).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


class BookPublicationDomainTests(TestCase):
    """Phase 03 domain tests for Book, BookAuthor, Publication lifecycle, and Submission handoff."""

    def setUp(self):
        self._tmp_root = tempfile.TemporaryDirectory()
        self._tmp_media = Path(self._tmp_root.name) / 'media'
        self._tmp_media.mkdir(parents=True, exist_ok=True)
        self._override = override_settings(MEDIA_ROOT=self._tmp_media)
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.addCleanup(self._tmp_root.cleanup)

        self.publisher = User.objects.create_user(
            email='publisher-cat@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            is_active=True,
            email_verified=True,
            first_name='Sinta',
            last_name='Penerbit',
        )
        self.editor = User.objects.create_user(
            email='editor-cat@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Andi',
            last_name='Editor',
        )
        self.author = User.objects.create_user(
            email='author-cat@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Budi',
            last_name='Penulis',
        )
        self.coauthor = User.objects.create_user(
            email='coauthor-cat@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Citra',
            last_name='Pendamping',
        )

        self.category = BookCategory.objects.create(
            name='Pendidikan & Literasi',
            description='Kategori literasi akademik dan pendidikan.',
            is_active=True,
        )

        self.accepted_submission = ManuscriptSubmission.objects.create(
            title='Metodologi Riset Literasi Modern',
            subtitle='Panduan Praktis Akademik',
            author=self.author,
            assigned_editor=self.editor,
            category='Pendidikan & Literasi',
            synopsis='Pembahasan komprehensif metodologi penelitian literasi di perguruan tinggi.',
            estimated_pages=240,
            current_status=ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
        )
        self.pending_submission = ManuscriptSubmission.objects.create(
            title='Naskah Belum Disetujui',
            subtitle='',
            author=self.author,
            category='Sains & Teknologi',
            synopsis='Masih berada pada tahap review editor.',
            estimated_pages=120,
            current_status=ManuscriptSubmission.STATUS_IN_REVIEW,
        )

    def test_create_book_from_recommended_accepted_submission_and_keep_submission_status(self):
        """Submission RECOMMENDED_ACCEPTED can handoff to Book + BookAuthor + Publication without mutating Submission status."""
        book, publication = create_book_from_submission(
            self.accepted_submission,
            self.publisher,
            start_production=True,
            publication_year=2026,
        )

        self.assertEqual(book.source_submission_id, self.accepted_submission.id)
        self.assertEqual(book.title, self.accepted_submission.title)
        self.assertEqual(book.subtitle, self.accepted_submission.subtitle)
        self.assertEqual(book.category.name, self.accepted_submission.category)

        authors = list(book.ordered_authors)
        self.assertEqual(len(authors), 1)
        self.assertEqual(authors[0].author_id, self.author.id)
        self.assertEqual(authors[0].role, BookAuthor.ROLE_PRIMARY)
        self.assertEqual(authors[0].display_order, 1)

        self.assertEqual(publication.production_status, Publication.STATUS_IN_PRODUCTION)
        self.assertEqual(publication.pages, 240)
        self.assertEqual(publication.publication_year, 2026)

        # Calling handoff twice returns the existing Book + Publication idempotently
        book_again, pub_again = create_book_from_submission(self.accepted_submission, self.publisher)
        self.assertEqual(book_again.id, book.id)
        self.assertEqual(pub_again.id, publication.id)

        # Submission status remains RECOMMENDED_ACCEPTED
        self.accepted_submission.refresh_from_db()
        self.assertEqual(
            self.accepted_submission.current_status,
            ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
        )

    def test_reject_create_book_from_non_accepted_submission(self):
        """Submissions not in RECOMMENDED_ACCEPTED must be rejected from Book handoff."""
        with self.assertRaises(ValidationError):
            create_book_from_submission(self.pending_submission, self.publisher)
        self.assertFalse(Book.objects.filter(source_submission=self.pending_submission).exists())

    def test_role_guard_prevents_editor_and_author_from_book_creation_and_publication_transitions(self):
        """Editor and Author cannot create Book from submission or mutate Publication status."""
        with self.assertRaises(PermissionDenied):
            create_book_from_submission(self.accepted_submission, self.editor)
        with self.assertRaises(PermissionDenied):
            create_book_from_submission(self.accepted_submission, self.author)

        _, publication = create_book_from_submission(
            self.accepted_submission,
            self.publisher,
            start_production=False,
        )
        with self.assertRaises(PermissionDenied):
            transition_publication_status(publication, Publication.STATUS_IN_PRODUCTION, self.editor)
        with self.assertRaises(PermissionDenied):
            transition_publication_status(publication, Publication.STATUS_IN_PRODUCTION, self.author)

    def test_multi_author_display_order_and_roles(self):
        """Book supports multiple BookAuthor entries ordered by display_order with distinct roles."""
        book = Book.objects.create(
            title='Kolaborasi Riset Terapan',
            category=self.category,
            description='Buku kolaborasi lintas peneliti dan penulis eksternal.',
            cover=make_test_cover('multi-author.png'),
        )
        BookAuthor.objects.create(
            book=book,
            author=self.coauthor,
            role=BookAuthor.ROLE_CO_AUTHOR,
            display_order=2,
        )
        BookAuthor.objects.create(
            book=book,
            author=self.author,
            role=BookAuthor.ROLE_PRIMARY,
            display_order=1,
        )
        BookAuthor.objects.create(
            book=book,
            author=None,
            author_name='Dr. External Guest',
            role=BookAuthor.ROLE_CONTRIBUTOR,
            display_order=3,
        )

        ordered = list(book.ordered_authors)
        self.assertEqual([a.display_order for a in ordered], [1, 2, 3])
        self.assertEqual([a.role for a in ordered], [
            BookAuthor.ROLE_PRIMARY,
            BookAuthor.ROLE_CO_AUTHOR,
            BookAuthor.ROLE_CONTRIBUTOR,
        ])
        self.assertEqual(
            book.author_display,
            f'{self.author.display_name}, {self.coauthor.display_name}, Dr. External Guest',
        )

    def test_publication_lifecycle_completeness_validation_and_published_submission_invariant(self):
        """Publication requires complete release data for READY_TO_PUBLISH/PUBLISHED and keeps Submission unchanged."""
        book, pub = create_book_from_submission(
            self.accepted_submission,
            self.publisher,
            start_production=False,
            publication_year=2026,
        )
        self.assertEqual(pub.production_status, Publication.STATUS_NOT_STARTED)

        # NOT_STARTED -> IN_PRODUCTION succeeds even before cover/ISBN are uploaded
        transition_publication_status(pub, Publication.STATUS_IN_PRODUCTION, self.publisher, notes='Layout dimulai')
        pub.refresh_from_db()
        self.assertEqual(pub.production_status, Publication.STATUS_IN_PRODUCTION)

        # Skipping directly IN_PRODUCTION -> PUBLISHED raises InvalidPublicationTransition
        with self.assertRaises(InvalidPublicationTransition):
            transition_publication_status(pub, Publication.STATUS_PUBLISHED, self.publisher)

        # Missing cover and ISBN blocks READY_TO_PUBLISH
        with self.assertRaises(ValidationError) as ctx:
            transition_publication_status(pub, Publication.STATUS_READY_TO_PUBLISH, self.publisher)
        self.assertIn('cover', ctx.exception.message_dict)
        self.assertIn('isbn', ctx.exception.message_dict)

        # Complete mandatory bibliographic & production metadata
        book.cover = make_test_cover('final-cover.png')
        book.save()
        pub.refresh_from_db()
        pub.isbn = '978-602-1234-56-3'
        pub.publication_year = 2026
        pub.pages = 240
        pub.format = '15.5 x 23 cm (UNESCO)'
        pub.paper = 'Bookpaper 72 GSM / Art Carton 260 GSM'
        pub.save()

        # IN_PRODUCTION -> READY_TO_PUBLISH -> PUBLISHED -> ARCHIVED
        transition_publication_status(pub, Publication.STATUS_READY_TO_PUBLISH, self.publisher)
        pub.refresh_from_db()
        self.assertEqual(pub.production_status, Publication.STATUS_READY_TO_PUBLISH)
        self.assertFalse(CatalogListing.objects.filter(publication=pub).exists())

        transition_publication_status(pub, Publication.STATUS_PUBLISHED, self.publisher)
        pub.refresh_from_db()
        self.assertEqual(pub.production_status, Publication.STATUS_PUBLISHED)
        self.assertIsNotNone(pub.published_at)

        # Phase 04 invariant: PUBLISHED does NOT automatically create or display CatalogListing
        self.assertFalse(CatalogListing.objects.filter(publication=pub).exists())

        # Source Submission remains RECOMMENDED_ACCEPTED (never PUBLISHED)
        self.accepted_submission.refresh_from_db()
        self.assertEqual(
            self.accepted_submission.current_status,
            ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
        )

        transition_publication_status(pub, Publication.STATUS_ARCHIVED, self.publisher, notes='Edisi lama diarsipkan')
        pub.refresh_from_db()
        self.assertEqual(pub.production_status, Publication.STATUS_ARCHIVED)

    def test_dashboard_create_book_action_on_submission_detail(self):
        """Publisher can trigger Create Book / Start Production from submission detail; Editor cannot."""
        url = reverse('dashboard:submission_detail', args=[self.accepted_submission.id])

        self.client.force_login(self.editor)
        res_editor = self.client.post(url, {'action_type': 'create_book_from_submission'})
        self.assertIn(res_editor.status_code, (302, 403))
        self.assertFalse(Book.objects.filter(source_submission=self.accepted_submission).exists())

        self.client.force_login(self.publisher)
        res_pub = self.client.post(url, {'action_type': 'create_book_from_submission'})
        self.assertEqual(res_pub.status_code, 302)
        created_book = Book.objects.get(source_submission=self.accepted_submission)
        self.assertRedirects(res_pub, reverse('dashboard:book_edit', args=[created_book.id]))


class CatalogListingDomainTests(TestCase):
    """Phase 04 tests separating Publication.PUBLISHED from CatalogListing visibility and extensible sales channels."""

    def setUp(self):
        self._tmp_root = tempfile.TemporaryDirectory()
        self._tmp_media = Path(self._tmp_root.name) / 'media'
        self._tmp_media.mkdir(parents=True, exist_ok=True)
        self._override = override_settings(MEDIA_ROOT=self._tmp_media)
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.addCleanup(self._tmp_root.cleanup)

        self.publisher = User.objects.create_user(
            email='publisher-p4@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            is_active=True,
            email_verified=True,
            first_name='Sinta',
            last_name='Penerbit',
        )
        self.editor = User.objects.create_user(
            email='editor-p4@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Andi',
            last_name='Editor',
        )
        self.category = BookCategory.objects.create(
            name='Sains & Teknologi',
            description='Buku sains dan teknologi terapan.',
            is_active=True,
        )

    def _create_book_with_publication(self, *, title, slug, isbn=None, status=Publication.STATUS_PUBLISHED, cover_name='cover.png'):
        book = Book.objects.create(
            title=title,
            slug=slug,
            category=self.category,
            description=f'Sinopsis lengkap untuk {title}.',
            cover=make_test_cover(cover_name) if cover_name else None,
        )
        BookAuthor.objects.create(
            book=book,
            author_name=f'Penulis {title}',
            role=BookAuthor.ROLE_PRIMARY,
            display_order=1,
        )
        pub = Publication.objects.create(
            book=book,
            isbn=isbn,
            publication_year=2026,
            pages=200,
            format='15.5 x 23 cm (UNESCO)',
            paper='Bookpaper 72 GSM / Art Carton 260 GSM',
            production_status=status,
        )
        return book, pub

    def test_unpublished_publication_cannot_enter_catalog_listing_and_never_displays(self):
        """Production/unready publications are blocked from CatalogListing and hidden on public website."""
        draft_book, draft_pub = self._create_book_with_publication(
            title='Naskah Belum Terbit',
            slug='naskah-belum-terbit',
            isbn=None,
            status=Publication.STATUS_IN_PRODUCTION,
            cover_name=None,
        )
        with self.assertRaises(ValidationError):
            CatalogListing(publication=draft_pub, is_visible=False).full_clean()
        with self.assertRaises(ValidationError):
            add_publication_to_catalog(draft_pub, self.publisher)
        with self.assertRaises(PermissionDenied):
            add_publication_to_catalog(draft_pub, self.editor)

        self.assertNotContains(self.client.get(reverse('public:books')), draft_book.title)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[draft_book.slug])).status_code, 404)

    def test_published_unlisted_and_published_hidden_do_not_appear_publicly(self):
        """Books with Publication=PUBLISHED remain off public site unless CatalogListing.is_visible=True."""
        unlisted_book, _ = self._create_book_with_publication(
            title='Published Belum Masuk Katalog',
            slug='published-belum-masuk',
            isbn='978-602-441-123-7',
            status=Publication.STATUS_PUBLISHED,
        )
        hidden_book, hidden_pub = self._create_book_with_publication(
            title='Published Tapi Hidden',
            slug='published-tapi-hidden',
            isbn='978-602-441-124-4',
            status=Publication.STATUS_PUBLISHED,
        )
        listing = add_publication_to_catalog(hidden_pub, self.publisher)
        self.assertFalse(listing.is_visible)

        res_catalog = self.client.get(reverse('public:books'))
        self.assertEqual(res_catalog.status_code, 200)
        self.assertEqual(res_catalog.context['books'], [])
        self.assertNotContains(res_catalog, unlisted_book.title)
        self.assertNotContains(res_catalog, hidden_book.title)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[unlisted_book.slug])).status_code, 404)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[hidden_book.slug])).status_code, 404)

    def test_catalog_workflow_visibility_pricing_extensible_channels_and_display_order(self):
        """Publisher curates CatalogListing via Dashboard with prices, extensible channels, featured, order, and visibility."""
        book_second, pub_second = self._create_book_with_publication(
            title='Buku Urutan Kedua',
            slug='buku-urutan-kedua',
            isbn='978-602-441-123-7',
            status=Publication.STATUS_PUBLISHED,
            cover_name='cover-2.png',
        )
        book_first, pub_first = self._create_book_with_publication(
            title='Buku Urutan Pertama',
            slug='buku-urutan-pertama',
            isbn='978-602-441-124-4',
            status=Publication.STATUS_PUBLISHED,
            cover_name='cover-1.png',
        )

        self.client.force_login(self.publisher)

        # 1. Add a custom SalesChannel dynamically without DB schema changes
        ch_res = self.client.post(reverse('dashboard:sales_channels'), {
            'name': 'Gramedia Digital',
            'code': 'gramedia_digital',
            'display_order': 10,
            'is_active': 'on',
        }, follow=True)
        self.assertEqual(ch_res.status_code, 200)
        self.assertTrue(SalesChannel.objects.filter(code='gramedia_digital').exists())

        # 2. Publisher views unlisted published books on dashboard:catalog and clicks Tambahkan ke Katalog
        cat_dash = self.client.get(reverse('dashboard:catalog'))
        self.assertContains(cat_dash, book_second.title)
        self.assertContains(cat_dash, 'Tambahkan ke Katalog')

        add_res = self.client.post(reverse('dashboard:catalog_add', args=[pub_second.pk]))
        listing_second = CatalogListing.objects.get(publication=pub_second)
        self.assertRedirects(add_res, reverse('dashboard:catalog_manage', args=[listing_second.pk]))
        self.assertFalse(listing_second.is_visible)

        # 3. Configure price, catalog_description, featured, display_order=2, extensible channel URLs, and activate visibility
        manage_res = self.client.post(reverse('dashboard:catalog_manage', args=[listing_second.pk]), {
            'is_visible': 'on',
            'featured': 'on',
            'display_order': 2,
            'price': '125000',
            'ebook_price': '75000',
            'catalog_description': 'Deskripsi kurasi katalog khusus untuk Buku Urutan Kedua.',
            'channel_url_shopee': 'https://shopee.co.id/buku-kedua-iwira',
            'channel_url_tokopedia': 'https://www.tokopedia.com/iwira/buku-kedua',
            'channel_url_website': 'https://penerbitiwira.com/order/buku-kedua',
            'channel_url_google_play_books': 'https://play.google.com/store/books/details?id=iwira2',
            'channel_url_gramedia_digital': 'https://ebooks.gramedia.com/books/buku-kedua-iwira',
        }, follow=True)
        self.assertEqual(manage_res.status_code, 200)
        listing_second.refresh_from_db()
        self.assertTrue(listing_second.is_visible)
        self.assertTrue(listing_second.featured)
        self.assertEqual(listing_second.channel_links.count(), 5)

        # 4. Add book_first with display_order=1 (featured=False) and enable visibility
        listing_first = add_publication_to_catalog(
            pub_first,
            self.publisher,
            is_visible=True,
            price='85000',
            ebook_price='45000',
            featured=False,
            display_order=1,
            channel_urls={'shopee': 'https://shopee.co.id/buku-pertama-iwira'},
        )
        self.assertTrue(CatalogListingChannel.objects.filter(catalog_listing=listing_first).exists())

        # 5. Public catalog: both visible, ordered by display_order (1 before 2), accurate pricing
        public_cat = self.client.get(reverse('public:books'))
        self.assertEqual(public_cat.status_code, 200)
        returned_slugs = [b['slug'] for b in public_cat.context['books']]
        self.assertEqual(returned_slugs, [book_first.slug, book_second.slug])
        self.assertContains(public_cat, 'Rp 85.000')
        self.assertContains(public_cat, 'Rp 125.000')

        # 6. Homepage featured_books puts featured=True first
        public_home = self.client.get(reverse('public:home'))
        self.assertEqual(public_home.status_code, 200)
        self.assertEqual(public_home.context['featured_books'][0]['slug'], book_second.slug)

        # 7. Public detail shows extensible marketplace links & prices accurately
        detail_res = self.client.get(reverse('public:book_detail', args=[book_second.slug]))
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, 'Rp 125.000')
        self.assertContains(detail_res, 'Rp 75.000')
        self.assertContains(detail_res, 'https://shopee.co.id/buku-kedua-iwira')
        self.assertContains(detail_res, 'https://www.tokopedia.com/iwira/buku-kedua')
        self.assertContains(detail_res, 'https://penerbitiwira.com/order/buku-kedua')
        self.assertContains(detail_res, 'https://play.google.com/store/books/details?id=iwira2')
        self.assertContains(detail_res, 'https://ebooks.gramedia.com/books/buku-kedua-iwira')
        self.assertContains(detail_res, 'Gramedia Digital')

        # 8. Quick visibility toggle hides listing immediately
        self.client.post(reverse('dashboard:catalog_toggle_visibility', args=[listing_first.pk]), follow=True)
        listing_first.refresh_from_db()
        self.assertFalse(listing_first.is_visible)
        hidden_check = self.client.get(reverse('public:books'))
        self.assertEqual([b['slug'] for b in hidden_check.context['books']], [book_second.slug])
        self.assertNotContains(hidden_check, book_first.title)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[book_first.slug])).status_code, 404)

        # 9. Archiving Publication automatically hides its CatalogListing and removes from public site
        transition_publication_status(pub_second, Publication.STATUS_ARCHIVED, self.publisher)
        listing_second.refresh_from_db()
        self.assertFalse(listing_second.is_visible)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[book_second.slug])).status_code, 404)

    def test_normalized_isbn_uniqueness_and_datatables_distinct_search(self):
        """Duplicate ISBN/E-ISBN across hyphen formatting is rejected and multi-author DataTables search returns distinct rows."""
        author1 = User.objects.create_user(
            email='author1-isbn@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Budi',
            last_name='Penulis',
        )
        author2 = User.objects.create_user(
            email='author2-isbn@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Citra',
            last_name='Penulis',
        )
        book_a = Book.objects.create(
            title='Buku Normalisasi ISBN',
            category=self.category,
            description='Deskripsi buku normalisasi ISBN.',
            cover=make_test_cover('isbn-a.png'),
        )
        BookAuthor.objects.create(book=book_a, author=author1, role=BookAuthor.ROLE_PRIMARY, display_order=1)
        BookAuthor.objects.create(book=book_a, author=author2, role=BookAuthor.ROLE_CO_AUTHOR, display_order=2)
        pub_a = Publication(
            book=book_a,
            isbn='978-602-441-123-7',
            e_isbn='978-602-441-124-4',
            publication_year=2026,
            pages=180,
            production_status=Publication.STATUS_PUBLISHED,
        )
        pub_a.full_clean()
        pub_a.save()
        self.assertEqual(pub_a.isbn_normalized, '9786024411237')
        self.assertEqual(pub_a.e_isbn_normalized, '9786024411244')

        book_b = Book.objects.create(
            title='Buku Duplikat ISBN',
            category=self.category,
            description='Deskripsi buku kedua.',
            cover=make_test_cover('isbn-b.png'),
        )
        BookAuthor.objects.create(book=book_b, author=author1, role=BookAuthor.ROLE_PRIMARY, display_order=1)
        pub_dup_isbn = Publication(
            book=book_b,
            isbn='9786024411237',
            publication_year=2026,
            pages=150,
            production_status=Publication.STATUS_IN_PRODUCTION,
        )
        with self.assertRaises(ValidationError):
            pub_dup_isbn.full_clean()

        pub_dup_eisbn = Publication(
            book=book_b,
            e_isbn='9786024411244',
            publication_year=2026,
            pages=150,
            production_status=Publication.STATUS_IN_PRODUCTION,
        )
        with self.assertRaises(ValidationError):
            pub_dup_eisbn.full_clean()

        # DataTables dt_books and dt_isbn must return distinct book rows (no duplicates from multi-author join)
        self.client.force_login(self.publisher)
        dt_books_penulis = self.client.get(
            reverse('dashboard:dt_books'),
            {'draw': 1, 'start': 0, 'length': 10, 'search[value]': 'Penulis'},
        )
        self.assertEqual(dt_books_penulis.status_code, 200)
        self.assertEqual(dt_books_penulis.json()['recordsFiltered'], 2)
        self.assertEqual(len(dt_books_penulis.json()['data']), 2)

        dt_books_res = self.client.get(
            reverse('dashboard:dt_books'),
            {'draw': 1, 'start': 0, 'length': 10, 'search[value]': 'Normalisasi'},
        )
        self.assertEqual(dt_books_res.status_code, 200)
        self.assertEqual(dt_books_res.json()['recordsFiltered'], 1)
        self.assertEqual(len(dt_books_res.json()['data']), 1)

        dt_isbn_res = self.client.get(
            reverse('dashboard:dt_isbn'),
            {'draw': 1, 'start': 0, 'length': 10, 'search[value]': 'Normalisasi'},
        )
        self.assertEqual(dt_isbn_res.status_code, 200)
        self.assertEqual(dt_isbn_res.json()['recordsFiltered'], 1)
        self.assertEqual(len(dt_isbn_res.json()['data']), 1)
