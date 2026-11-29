import tempfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.catalog.models import Book, BookAuthor, BookCategory, CatalogListing, Publication
from apps.submission.models import EditorialReview, ManuscriptSubmission

User = get_user_model()


def _make_pdf(name='manuscript.pdf'):
    return SimpleUploadedFile(name, b'%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF\n', content_type='application/pdf')


def _make_cover(name='cover.png'):
    buf = BytesIO()
    Image.new('RGB', (140, 210), color=(20, 60, 120)).save(buf, format='PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


class Phase05EndToEndWorkflowTests(TestCase):
    """End-to-end Phase 05 integration tests from Author submission through Public Catalog display."""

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

        self.publisher = User.objects.create_user(
            email='publisher-e2e@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            is_active=True,
            email_verified=True,
            first_name='Sinta',
            last_name='Penerbit',
        )
        self.editor = User.objects.create_user(
            email='editor-e2e@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Andi',
            last_name='Editor',
        )
        self.other_editor = User.objects.create_user(
            email='editor2-e2e@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Rina',
            last_name='Editor',
        )
        self.author = User.objects.create_user(
            email='author-e2e@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Budi',
            last_name='Penulis',
        )
        self.other_author = User.objects.create_user(
            email='author2-e2e@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Deni',
            last_name='Penulis',
        )

    def test_full_end_to_end_publishing_workflow_and_separated_ui_statuses(self):
        """Author -> Submission -> Editor Review/Revision -> Recommended Accepted -> Book -> Production -> Publish -> Catalog -> Public."""
        # 1. Author creates & submits manuscript
        self.client.force_login(self.author)
        author_dash = self.client.get(reverse('dashboard:author_home'))
        self.assertEqual(author_dash.status_code, 200)

        submit_res = self.client.post(reverse('dashboard:submit_manuscript'), {
            'title': 'Arsitektur Data Terdistribusi',
            'subtitle': 'Panduan Praktis Sistem Modern',
            'category': 'Sains & Teknologi',
            'keywords': 'distributed, architecture, python',
            'service_package': 'Akademik & Buku Ajar',
            'estimated_pages': 260,
            'synopsis': 'Pembahasan menyeluruh perancangan sistem terdistribusi skala produksi.',
            'manuscript_file': _make_pdf('v1_naskah.pdf'),
            'author_note': 'Versi awal pengajuan naskah.',
            'action': 'submit',
        }, follow=True)
        self.assertEqual(submit_res.status_code, 200)
        submission = ManuscriptSubmission.objects.get(title='Arsitektur Data Terdistribusi')
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_SUBMITTED)
        self.assertEqual(submission.versions.count(), 1)

        # Separated UI statuses visible cleanly on Author detail
        author_detail = self.client.get(reverse('dashboard:my_submission_detail', args=[submission.pk]))
        self.assertContains(author_detail, 'Editorial Status')
        self.assertContains(author_detail, 'Production Status')
        self.assertContains(author_detail, 'Publication Status')
        self.assertContains(author_detail, 'Catalog Status')
        self.assertNotContains(author_detail, 'Create Production')

        # 2. Publisher assigns Editor (while SUBMITTED) and confirms Create Production blocked before RECOMMENDED_ACCEPTED
        self.client.force_login(self.publisher)
        pub_detail_url = reverse('dashboard:submission_detail', args=[submission.pk])
        pub_detail = self.client.get(pub_detail_url)
        self.assertContains(pub_detail, 'Assign / Reassign Editor')
        self.assertNotContains(pub_detail, 'Create Production')

        # Server-side rejection if Publisher tries to create Book while SUBMITTED
        premature_book = self.client.post(pub_detail_url, {'action_type': 'create_book_from_submission'}, follow=True)
        self.assertEqual(premature_book.status_code, 200)
        self.assertFalse(Book.objects.filter(source_submission=submission).exists())

        self.client.post(pub_detail_url, {
            'action_type': 'assign_editor',
            'assigned_editor': self.editor.pk,
            'assignment_note': 'Mohon tinjau kedalaman materi teknis.',
        }, follow=True)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_ASSIGNED)

        # 3. Assigned Editor accepts assignment -> downloads version -> requests revision with secret internal note
        self.client.force_login(self.editor)
        ed_detail_url = reverse('dashboard:editor_submission_detail', args=[submission.pk])
        self.client.post(ed_detail_url, {
            'action_type': 'assignment_response',
            'decision': 'accept',
            'response_note': 'Siap menelaah.',
        }, follow=True)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_IN_REVIEW)

        v1 = submission.versions.get(version_number=1)
        dl_res = self.client.get(reverse('dashboard:download_manuscript', args=[v1.pk]))
        self.assertEqual(dl_res.status_code, 200)
        dl_res.close()

        self.client.post(ed_detail_url, {
            'action_type': 'submit_review',
            'decision': EditorialReview.RECOMMENDATION_MINOR,
            'review_note': 'Tambahkan diagram arsitektur pada Bab 3.',
            'internal_note': 'RAHASIA REDAKSI: Perlu cek kesesuaian bab 3 sebelum terbit.',
        }, follow=True)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_REVISION_REQUIRED)

        # 4. Author sees review_note ONLY (never internal_note), then uploads revision v2 (RESUBMITTED)
        self.client.force_login(self.author)
        author_rev_view = self.client.get(reverse('dashboard:my_submission_detail', args=[submission.pk]))
        self.assertContains(author_rev_view, 'Tambahkan diagram arsitektur pada Bab 3.')
        self.assertNotContains(author_rev_view, 'RAHASIA REDAKSI')
        self.assertContains(author_rev_view, 'Submit Manuscript Revision')

        self.client.post(reverse('dashboard:my_submission_revision', args=[submission.pk]), {
            'manuscript_file': _make_pdf('v2_revisi.pdf'),
            'author_note': 'Diagram arsitektur sudah ditambahkan di Bab 3.',
        }, follow=True)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_RESUBMITTED)
        self.assertEqual(submission.versions.count(), 2)

        # 5. Editor uses explicit Start Review action (RESUBMITTED -> IN_REVIEW) then recommends ACCEPT (RECOMMENDED_ACCEPTED)
        self.client.force_login(self.editor)
        ed_resub_view = self.client.get(ed_detail_url)
        self.assertContains(ed_resub_view, 'Start Review')
        self.client.post(ed_detail_url, {'action_type': 'start_review'}, follow=True)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_IN_REVIEW)

        self.client.post(ed_detail_url, {
            'action_type': 'submit_review',
            'decision': EditorialReview.RECOMMENDATION_ACCEPT,
            'review_note': 'Revisi lengkap dan layak direkomendasikan diterima.',
            'internal_note': 'Siap masuk tahap produksi buku.',
        }, follow=True)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED)

        # 6. Publisher creates Book + starts Production (NOT_STARTED/IN_PRODUCTION) while Editorial stays RECOMMENDED_ACCEPTED
        self.client.force_login(self.publisher)
        pub_acc_view = self.client.get(pub_detail_url)
        self.assertContains(pub_acc_view, 'Create Production')

        create_book_res = self.client.post(pub_detail_url, {'action_type': 'create_book_from_submission'})
        book = Book.objects.get(source_submission=submission)
        publication = book.primary_publication
        self.assertRedirects(create_book_res, reverse('dashboard:book_edit', args=[book.pk]))
        self.assertEqual(publication.production_status, Publication.STATUS_IN_PRODUCTION)
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED)

        # Server-side rejects invalid direct jump IN_PRODUCTION -> PUBLISHED
        book_edit_url = reverse('dashboard:book_edit', args=[book.pk])
        bad_jump = self.client.post(book_edit_url, {
            'action_type': 'publication_transition',
            'target_status': Publication.STATUS_PUBLISHED,
        }, follow=True)
        self.assertEqual(bad_jump.status_code, 200)
        publication.refresh_from_db()
        self.assertEqual(publication.production_status, Publication.STATUS_IN_PRODUCTION)

        # Publisher completes Book cover + ISBN + bibliographic metadata while IN_PRODUCTION
        self.client.post(book_edit_url, {
            'title': book.title,
            'subtitle': book.subtitle,
            'slug': book.slug,
            'author': self.author.display_name,
            'co_authors_text': 'Dr. Sari Lestari | CO_AUTHOR',
            'category': book.category_id,
            'cover': _make_cover('arsitektur-cover.png'),
            'description': book.description,
            'isbn': '978-602-441-123-7',
            'e_isbn': '978-602-441-124-4',
            'publication_year': 2026,
            'pages': 260,
            'format': '15.5 x 23 cm (UNESCO)',
            'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM',
            'production_status': Publication.STATUS_IN_PRODUCTION,
        }, follow=True)
        book.refresh_from_db()
        self.assertEqual(book.book_authors.count(), 2)

        # Status-driven transitions: Mark Ready to Publish -> Publish
        self.client.post(book_edit_url, {
            'action_type': 'publication_transition',
            'target_status': Publication.STATUS_READY_TO_PUBLISH,
        }, follow=True)
        publication.refresh_from_db()
        self.assertEqual(publication.production_status, Publication.STATUS_READY_TO_PUBLISH)

        ready_view = self.client.get(book_edit_url)
        self.assertContains(ready_view, 'Publish')

        self.client.post(book_edit_url, {
            'action_type': 'publication_transition',
            'target_status': Publication.STATUS_PUBLISHED,
        }, follow=True)
        publication.refresh_from_db()
        self.assertEqual(publication.production_status, Publication.STATUS_PUBLISHED)
        submission.refresh_from_db()
        self.assertEqual(submission.current_status, ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED)

        # Still hidden from public website BEFORE adding to CatalogListing
        self.assertEqual(CatalogListing.objects.count(), 0)
        self.assertEqual(self.client.get(reverse('public:book_detail', args=[book.slug])).status_code, 404)

        # 7. Publisher adds Publication to CatalogListing -> sets price, channels, featured, display_order & is_visible=True
        add_cat = self.client.post(reverse('dashboard:catalog_add', args=[publication.pk]))
        listing = CatalogListing.objects.get(publication=publication)
        self.assertRedirects(add_cat, reverse('dashboard:catalog_manage', args=[listing.pk]))
        self.assertFalse(listing.is_visible)

        self.client.post(reverse('dashboard:catalog_manage', args=[listing.pk]), {
            'is_visible': 'on',
            'featured': 'on',
            'display_order': 1,
            'price': '110000',
            'ebook_price': '65000',
            'channel_url_shopee': 'https://shopee.co.id/arsitektur-data-iwira',
            'channel_url_tokopedia': 'https://www.tokopedia.com/iwira/arsitektur-data',
            'channel_url_google_play_books': 'https://play.google.com/store/books/details?id=arsitektur1',
        }, follow=True)
        listing.refresh_from_db()
        self.assertTrue(listing.is_visible)

        # 8. Unauthenticated Public Website shows the book, Book.cover, prices & extensible channels
        self.client.logout()
        pub_catalog = self.client.get(reverse('public:books'))
        self.assertEqual(pub_catalog.status_code, 200)
        self.assertContains(pub_catalog, 'Arsitektur Data Terdistribusi')
        self.assertContains(pub_catalog, 'Rp 110.000')
        self.assertContains(pub_catalog, book.cover.url)

        pub_home = self.client.get(reverse('public:home'))
        self.assertEqual(pub_home.context['featured_books'][0]['slug'], book.slug)

        pub_detail_page = self.client.get(reverse('public:book_detail', args=[book.slug]))
        self.assertEqual(pub_detail_page.status_code, 200)
        self.assertContains(pub_detail_page, '978-602-441-123-7')
        self.assertContains(pub_detail_page, 'https://shopee.co.id/arsitektur-data-iwira')
        self.assertContains(pub_detail_page, 'https://www.tokopedia.com/iwira/arsitektur-data')
        self.assertContains(pub_detail_page, 'https://play.google.com/store/books/details?id=arsitektur1')

        # 9. Verify separated final badges on Author dashboard detail
        self.client.force_login(self.author)
        author_final = self.client.get(reverse('dashboard:my_submission_detail', args=[submission.pk]))
        badges = author_final.context['workflow_badges']
        self.assertEqual(badges['editorial_status']['code'], ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED)
        self.assertEqual(badges['production_status']['code'], 'COMPLETED')
        self.assertEqual(badges['publication_status']['code'], 'PUBLISHED')
        self.assertEqual(badges['catalog_status']['code'], 'DISPLAYED')

    def test_server_side_role_and_ownership_permissions_enforced_on_direct_urls(self):
        """Server-side RBAC and object ownership must block direct URL/POST access across all workflow endpoints."""
        cat = BookCategory.objects.create(name='Teknologi', is_active=True)
        submission = ManuscriptSubmission.objects.create(
            title='Naskah Terproteksi RBAC',
            author=self.author,
            assigned_editor=self.editor,
            category='Sains & Teknologi',
            synopsis='Sinopsis.',
            current_status=ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
        )
        book = Book.objects.create(
            title='Buku Terproteksi RBAC',
            category=cat,
            description='Deskripsi.',
            source_submission=submission,
        )
        BookAuthor.objects.create(book=book, author=self.author, role=BookAuthor.ROLE_PRIMARY, display_order=1)
        pub = Publication.objects.create(
            book=book,
            isbn='978-602-441-123-7',
            publication_year=2026,
            pages=150,
            format='15.5 x 23 cm (UNESCO)',
            paper='Bookpaper 72 GSM',
            production_status=Publication.STATUS_PUBLISHED,
        )
        listing = CatalogListing.objects.create(publication=pub, is_visible=False)

        # Author blocked from Publisher, Editor, Book Production, and Catalog endpoints
        self.client.force_login(self.author)
        for method, url_name, args, data in [
            ('get', 'dashboard:submission_detail', [submission.pk], {}),
            ('post', 'dashboard:submission_detail', [submission.pk], {'action_type': 'create_book_from_submission'}),
            ('get', 'dashboard:editor_submission_detail', [submission.pk], {}),
            ('get', 'dashboard:book_edit', [book.pk], {}),
            ('post', 'dashboard:book_edit', [book.pk], {'action_type': 'publication_transition', 'target_status': 'ARCHIVED'}),
            ('get', 'dashboard:catalog', [], {}),
            ('post', 'dashboard:catalog_add', [pub.pk], {}),
            ('post', 'dashboard:catalog_manage', [listing.pk], {'is_visible': 'on'}),
            ('post', 'dashboard:catalog_toggle_visibility', [listing.pk], {}),
        ]:
            url = reverse(url_name, args=args)
            res = getattr(self.client, method)(url, data)
            self.assertEqual(res.status_code, 403, f'Author should be blocked (403) on {method.upper()} {url_name}')

        # Other author cannot access self.author's submission
        self.client.force_login(self.other_author)
        self.assertEqual(
            self.client.get(reverse('dashboard:my_submission_detail', args=[submission.pk])).status_code,
            403,
        )

        # Editor & Other Editor blocked from Publisher Book / Catalog / Assign actions
        self.client.force_login(self.editor)
        for url_name, args in [
            ('dashboard:submission_detail', [submission.pk]),
            ('dashboard:book_create', []),
            ('dashboard:book_edit', [book.pk]),
            ('dashboard:catalog', []),
            ('dashboard:catalog_add', [pub.pk]),
            ('dashboard:catalog_manage', [listing.pk]),
        ]:
            self.assertEqual(self.client.get(reverse(url_name, args=args)).status_code, 403)

        self.client.force_login(self.other_editor)
        self.assertEqual(
            self.client.get(reverse('dashboard:editor_submission_detail', args=[submission.pk])).status_code,
            403,
        )

        # Publisher cannot hit Author-only submit_manuscript or Editor-only editor_submission_detail
        self.client.force_login(self.publisher)
        self.assertEqual(self.client.get(reverse('dashboard:submit_manuscript')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:editor_submission_detail', args=[submission.pk])).status_code, 403)

    def test_phase07_ui_role_separation_pipeline_empty_and_validation_states(self):
        """Phase 07 UI checks: Publisher 5-stage pipeline, Editor editorial focus, Publication/Catalog forms, and empty state."""
        cat = BookCategory.objects.create(name='Literasi UI', is_active=True)
        submission = ManuscriptSubmission.objects.create(
            title='Naskah UI Phase 07',
            author=self.author,
            assigned_editor=self.editor,
            category='Sains & Teknologi',
            synopsis='Sinopsis UI.',
            current_status=ManuscriptSubmission.STATUS_IN_REVIEW,
        )
        book = Book.objects.create(
            title='Buku UI Phase 07',
            slug='buku-ui-phase-07',
            category=cat,
            description='Sinopsis buku UI.',
            cover=_make_cover('ui-cover.png'),
        )
        BookAuthor.objects.create(book=book, author=self.author, role=BookAuthor.ROLE_PRIMARY, display_order=1)
        pub = Publication.objects.create(
            book=book,
            isbn='978-602-441-123-7',
            edition='Cetakan Kedua Revisi',
            publication_year=2026,
            pages=190,
            format='15.5 x 23 cm (UNESCO)',
            paper='Bookpaper 72 GSM',
            production_status=Publication.STATUS_PUBLISHED,
        )
        listing = CatalogListing.objects.create(publication=pub, is_visible=False, price=99000)

        # 1. Public website empty state when all PUBLISHED books have CatalogListing.is_visible=False
        empty_pub = self.client.get(reverse('public:books'))
        self.assertEqual(empty_pub.status_code, 200)
        self.assertContains(empty_pub, 'Belum Ada Buku di Katalog Publik')

        # 2. Publisher home renders the 5-stage workflow pipeline & responsive/dark classes
        self.client.force_login(self.publisher)
        pub_home = self.client.get(reverse('dashboard:publisher_home'))
        self.assertEqual(pub_home.status_code, 200)
        self.assertContains(pub_home, 'Publishing Workflow Pipeline')
        self.assertContains(pub_home, '1. Submission')
        self.assertContains(pub_home, '2. Editorial')
        self.assertContains(pub_home, '3. Production')
        self.assertContains(pub_home, '4. Publication')
        self.assertContains(pub_home, '5. Catalog')
        self.assertContains(pub_home, 'dark:border-gray-800')

        # Publication form displays all required fields + error alert on invalid submit
        book_edit_res = self.client.get(reverse('dashboard:book_edit', args=[book.pk]))
        for field_marker in ('isbn', 'e_isbn', 'publication_year', 'publication_date', 'pages', 'width', 'height', 'format', 'paper', 'publication_cover', 'edition', 'production_notes'):
            self.assertContains(book_edit_res, f'name="{field_marker}"')
        bad_book_post = self.client.post(reverse('dashboard:book_edit', args=[book.pk]), {'title': ''})
        self.assertContains(bad_book_post, 'role="alert"')

        # Catalog manage UI exposes visibility, price, ebook_price, purchase links, featured, display_order
        cat_manage_res = self.client.get(reverse('dashboard:catalog_manage', args=[listing.pk]))
        for field_marker in ('is_visible', 'price', 'ebook_price', 'channel_url_shopee', 'featured', 'display_order'):
            self.assertContains(cat_manage_res, f'name="{field_marker}"')

        # 3. Editor dashboard & detail omit Production/Catalog controls
        self.client.force_login(self.editor)
        ed_home = self.client.get(reverse('dashboard:editor_home'))
        self.assertEqual(ed_home.status_code, 200)
        self.assertNotContains(ed_home, 'Catalog Management')
        self.assertNotContains(ed_home, 'Publishing Workflow Pipeline')
        ed_detail = self.client.get(reverse('dashboard:editor_submission_detail', args=[submission.pk]))
        self.assertContains(ed_detail, 'Editorial Status:')
        self.assertNotContains(ed_detail, 'Create Production')
        self.assertNotContains(ed_detail, 'Catalog Status')

        # 4. Make visible & check custom edition on public book_detail
        listing.is_visible = True
        listing.save(update_fields=['is_visible', 'updated_at'])
        self.client.logout()
        detail_res = self.client.get(reverse('public:book_detail', args=[book.slug]))
        self.assertEqual(detail_res.status_code, 200)
        self.assertContains(detail_res, 'Cetakan Kedua Revisi')
