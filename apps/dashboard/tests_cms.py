import json
import shutil
import tempfile
from datetime import timedelta
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.permissions import ensure_role_groups
from apps.accounts.services import create_privileged_user
from apps.catalog.models import Book, BookAuthor, BookCategory, CatalogListing, Publication, SalesChannel
from apps.communication.models import ContactMessage
from apps.content.models import Article
from apps.core.models import ActivityLog
from apps.dashboard.page_editor import (
    EDITABLE_PAGES,
    extract_editable_collections,
    extract_editable_fields,
    extract_website_seo_fields,
)
from apps.public.page_content_store import (
    WEBSITE_SEO_FIELDS_META,
    WEBSITE_SEO_KEY,
    load_all_pages_content,
    resolve_json_store_path,
)
from apps.publisher.models import PublisherProfile

User = get_user_model()


def _make_test_image(filename='cover.png'):
    buf = BytesIO()
    img = Image.new('RGB', (120, 160), color=(234, 179, 8))
    img.save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(filename, buf.read(), content_type='image/png')


class PublisherContentManagementTests(TestCase):
    """Pengujian lengkap modul CMS Publisher/Admin (Prompt 07) & refleksinya ke website publik."""

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.addCleanup(lambda: shutil.rmtree(self.temp_media, ignore_errors=True))

        ensure_role_groups()
        self.admin = User.objects.create_superuser(
            email='admin-cms@iwira.test',
            password='Password123!',
            first_name='Admin',
            last_name='CMS',
        )
        self.publisher = create_privileged_user(
            self.admin,
            email='publisher-cms@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            first_name='Penerbit',
            last_name='CMS',
        )
        self.editor = create_privileged_user(
            self.admin,
            email='editor-cms@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            first_name='Editor',
            last_name='CMS',
        )
        self.author = User.objects.create_user(
            email='author-cms@iwira.test',
            password='Password123!',
            first_name='Author',
            last_name='CMS',
            is_active=True,
            email_verified=True,
        )
        self.category = BookCategory.objects.create(
            name='Sains & Teknologi',
            description='Buku sains dan teknologi modern.',
            display_order=1,
        )

    def test_permissions_enforce_only_admin_and_publisher_can_manage_content(self):
        protected_get_urls = [
            reverse('dashboard:books'),
            reverse('dashboard:book_create'),
            reverse('dashboard:categories'),
            reverse('dashboard:articles'),
            reverse('dashboard:article_create'),
            reverse('dashboard:page_contents'),
            reverse('dashboard:publisher'),
            reverse('dashboard:contact_messages'),
        ]

        # Unauthenticated redirects to login
        for url in protected_get_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('auth:login'), resp['Location'])

        # Author and Editor get HTTP 403
        for denied_user in (self.author, self.editor):
            self.client.force_login(denied_user)
            for url in protected_get_urls:
                self.assertEqual(self.client.get(url).status_code, 403, f'{denied_user.role} must be blocked on {url}')

        # Publisher WITHOUT manage_publisher_data permission gets 403
        self.client.force_login(self.publisher)
        Group.objects.get(name=User.Role.PUBLISHER).permissions.clear()
        self.assertEqual(self.client.get(reverse('dashboard:books')).status_code, 403)

        # Admin & authorized Publisher get 200
        ensure_role_groups()
        for allowed_user in (self.publisher, self.admin):
            self.client.force_login(allowed_user)
            for url in protected_get_urls:
                self.assertEqual(self.client.get(url).status_code, 200, f'{allowed_user.role} should open {url}')

    def test_category_crud_and_protected_delete(self):
        self.client.force_login(self.publisher)
        # Create
        create_res = self.client.post(reverse('dashboard:categories'), {
            'name': 'Ekonomi Kreatif',
            'slug': '',
            'description': 'Kategori ekonomi kreatif dan bisnis digital.',
            'display_order': 2,
            'is_active': True,
        }, follow=True)
        self.assertEqual(create_res.status_code, 200)
        cat = BookCategory.objects.get(name='Ekonomi Kreatif')
        self.assertEqual(cat.slug, 'ekonomi-kreatif')

        # Update
        edit_res = self.client.post(reverse('dashboard:category_edit', kwargs={'pk': cat.pk}), {
            'name': 'Ekonomi & Bisnis',
            'slug': 'ekonomi-bisnis',
            'description': 'Diperbarui.',
            'display_order': 3,
            'is_active': True,
        }, follow=True)
        self.assertEqual(edit_res.status_code, 200)
        cat.refresh_from_db()
        self.assertEqual(cat.name, 'Ekonomi & Bisnis')
        self.assertEqual(cat.slug, 'ekonomi-bisnis')

        # Delete blocked when a Book references the category
        book = Book.objects.create(
            title='Buku Bisnis Terproteksi',
            category=cat,
            description='Deskripsi',
        )
        BookAuthor.objects.create(book=book, author_name='Budi', role=BookAuthor.ROLE_PRIMARY, display_order=1)
        del_blocked = self.client.post(reverse('dashboard:category_delete', kwargs={'pk': cat.pk}), follow=True)
        self.assertTrue(BookCategory.objects.filter(pk=cat.pk).exists())
        self.assertContains(del_blocked, 'masih digunakan oleh buku')

        # Delete succeeds after book removed
        book.delete()
        del_ok = self.client.post(reverse('dashboard:category_delete', kwargs={'pk': cat.pk}), follow=True)
        self.assertEqual(del_ok.status_code, 200)
        self.assertFalse(BookCategory.objects.filter(pk=cat.pk).exists())

    def test_book_crud_isbn_validation_cover_upload_and_public_reflection(self):
        self.client.force_login(self.publisher)

        with override_settings(MEDIA_ROOT=self.temp_media):
            # 1. Create two IN_PRODUCTION books WITHOUT ISBN -> both must succeed
            for idx in (1, 2):
                res_draft = self.client.post(reverse('dashboard:book_create'), {
                    'title': f'Naskah Draft {idx}',
                    'subtitle': 'Tahap Penyuntingan',
                    'slug': '',
                    'isbn': '',
                    'e_isbn': '',
                    'author': 'Dr. Penulis Draft',
                    'category': self.category.pk,
                    'description': 'Sinopsis naskah draft yang belum memiliki ISBN.',
                    'publication_year': 2026,
                    'pages': 140,
                    'format': '15.5 x 23 cm (UNESCO)',
                    'pub-price': '',
                    'pub-ebook_price': '',
                    'production_status': Publication.STATUS_IN_PRODUCTION,
                }, follow=True)
                self.assertEqual(res_draft.status_code, 200)
            self.assertEqual(Publication.objects.filter(production_status=Publication.STATUS_IN_PRODUCTION, isbn__isnull=True).count(), 2)

            # IN_PRODUCTION book must NOT appear in public catalog
            self.assertEqual(self.client.get(reverse('public:books')).status_code, 200)
            self.assertNotContains(self.client.get(reverse('public:books')), 'Naskah Draft 1')
            self.assertEqual(
                self.client.get(reverse('public:book_detail', kwargs={'slug': 'naskah-draft-1'})).status_code,
                404,
            )

            # 2. Invalid ISBN checksum rejected
            invalid_isbn_res = self.client.post(reverse('dashboard:book_create'), {
                'title': 'Buku ISBN Salah',
                'author': 'Penulis Uji',
                'category': self.category.pk,
                'description': 'Deskripsi buku uji.',
                'isbn': '978-602-441-123-0',
                'pages': 150,
                'format': '15.5 x 23 cm (UNESCO)',
                'production_status': Publication.STATUS_PUBLISHED,
            })
            self.assertEqual(invalid_isbn_res.status_code, 200)
            self.assertIn('isbn', invalid_isbn_res.context['publication_form'].errors)

            # 3. Create PUBLISHED book with valid ISBN-13 and uploaded cover -> NOT yet visible on public website until added to CatalogListing
            pub_res = self.client.post(reverse('dashboard:book_create'), {
                'title': 'Kecerdasan Buatan Terapan',
                'subtitle': 'Implementasi Python dan Django',
                'slug': 'kecerdasan-buatan-terapan',
                'isbn': '978-602-441-123-7',
                'e_isbn': '978-602-441-124-4',
                'author': 'Dr. Hendra Gunawan, M.Kom.',
                'category': self.category.pk,
                'description': 'Buku panduan lengkap AI untuk dosen dan peneliti.',
                'cover': _make_test_image('ai-cover.png'),
                'publication_year': 2026,
                'pages': 220,
                'format': '15.5 x 23 cm (UNESCO)',
                'production_status': Publication.STATUS_PUBLISHED,
            }, follow=True)
            self.assertEqual(pub_res.status_code, 200)
            published_book = Book.objects.get(slug='kecerdasan-buatan-terapan')
            publication = published_book.primary_publication
            self.assertTrue(bool(published_book.cover))
            self.assertEqual(publication.isbn, '978-602-441-123-7')

            # Phase 04 rule: PUBLISHED does not auto-create or auto-display CatalogListing
            self.assertEqual(CatalogListing.objects.count(), 0)
            self.assertNotContains(self.client.get(reverse('public:books')), 'Kecerdasan Buatan Terapan')
            self.assertEqual(
                self.client.get(reverse('public:book_detail', kwargs={'slug': published_book.slug})).status_code,
                404,
            )

            # Attempting to attach CatalogListing to an IN_PRODUCTION publication fails validation
            from django.core.exceptions import ValidationError as DjangoValidationError
            draft_pub = Book.objects.get(slug='naskah-draft-1').primary_publication
            with self.assertRaises(DjangoValidationError):
                CatalogListing(publication=draft_pub).full_clean()

            # Explicitly add Publication to CatalogListing -> defaults to Hidden, then manage pricing, channels & activate visibility
            add_cat_res = self.client.post(reverse('dashboard:catalog_add', kwargs={'pub_pk': publication.pk}))
            catalog_listing = publication.catalog_listing
            self.assertRedirects(add_cat_res, reverse('dashboard:catalog_manage', kwargs={'pk': catalog_listing.pk}))
            self.assertFalse(catalog_listing.is_visible)

            self.client.post(reverse('dashboard:catalog_manage', kwargs={'pk': catalog_listing.pk}), {
                'is_visible': 'on',
                'featured': 'on',
                'display_order': 1,
                'price': '95000',
                'ebook_price': '59000',
                'channel_url_shopee': 'https://shopee.co.id/kecerdasan-buatan-terapan-iwira',
                'channel_url_tokopedia': 'https://www.tokopedia.com/iwira/kecerdasan-buatan-terapan',
                'pages_full': 'xii + 220 Halaman',
                'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
                'format_note': 'Format UNESCO | Bookpaper 72 GSM',
                'meta_description': 'Buku panduan AI terapan terbitan Penerbit Iwira.',
                'author_role': 'Dosen Sistem Cerdas',
                'author_bio': 'Peneliti kecerdasan buatan dan rekayasa perangkat lunak.',
                'highlights_text': 'Studi Kasus Nyata | Dilengkapi implementasi Python modern.',
                'chapters_text': 'Bab 1 | Pengantar AI | Konsep dasar kecerdasan buatan.',
            }, follow=True)
            catalog_listing.refresh_from_db()
            self.assertTrue(catalog_listing.is_visible)
            self.assertEqual(CatalogListing._meta.db_table, 'catalog_cataloglisting')
            self.assertEqual(catalog_listing.shopee_url, 'https://shopee.co.id/kecerdasan-buatan-terapan-iwira')
            self.assertEqual(catalog_listing.tokopedia_url, 'https://www.tokopedia.com/iwira/kecerdasan-buatan-terapan')
            self.assertEqual(catalog_listing.highlights, [['Studi Kasus Nyata', 'Dilengkapi implementasi Python modern.']])
            self.assertEqual(catalog_listing.chapters, [['Bab 1', 'Pengantar AI', 'Konsep dasar kecerdasan buatan.']])

            # Single cover source Book.cover used in BOTH dashboard dt_books and public catalog
            dt_books_res = self.client.get(reverse('dashboard:dt_books'), {'draw': 1, 'start': 0, 'length': 10})
            self.assertEqual(dt_books_res.status_code, 200)
            self.assertIn(published_book.cover.url, str(dt_books_res.json()['data']))

            # Public website now displays published + visible book, Book.cover, and extensible channels
            public_cat = self.client.get(reverse('public:books'))
            self.assertContains(public_cat, 'Kecerdasan Buatan Terapan')
            self.assertContains(public_cat, published_book.cover.url)
            public_detail = self.client.get(reverse('public:book_detail', kwargs={'slug': published_book.slug}))
            self.assertEqual(public_detail.status_code, 200)
            self.assertContains(public_detail, '978-602-441-123-7')
            self.assertContains(public_detail, published_book.cover.url)
            self.assertContains(public_detail, 'https://shopee.co.id/kecerdasan-buatan-terapan-iwira')
            self.assertContains(public_detail, 'https://www.tokopedia.com/iwira/kecerdasan-buatan-terapan')
            self.assertContains(public_detail, 'xii + 220 Halaman')
            self.assertContains(public_detail, 'Studi Kasus Nyata')
            self.assertContains(public_detail, 'Pengantar AI')

            # 4. Duplicate ISBN (normalized) and duplicate slug must be rejected
            dup_res = self.client.post(reverse('dashboard:book_create'), {
                'title': 'Buku Duplikat',
                'slug': 'kecerdasan-buatan-terapan',
                'isbn': '9786024411237',
                'author': 'Lain',
                'category': self.category.pk,
                'description': 'Deskripsi.',
                'pages': 120,
                'format': '15.5 x 23 cm',
                'production_status': Publication.STATUS_IN_PRODUCTION,
            })
            self.assertEqual(dup_res.status_code, 200)
            self.assertIn('isbn', dup_res.context['publication_form'].errors)
            self.assertIn('slug', dup_res.context['form'].errors)

            # 5. Update publication to ARCHIVED -> hidden again from public catalog
            edit_res = self.client.post(reverse('dashboard:book_edit', kwargs={'pk': published_book.pk}), {
                'title': 'Kecerdasan Buatan Terapan Edisi Revisi',
                'subtitle': 'Implementasi Python dan Django',
                'slug': 'kecerdasan-buatan-terapan',
                'isbn': '978-602-441-123-7',
                'e_isbn': '978-602-441-124-4',
                'author': 'Dr. Hendra Gunawan, M.Kom.',
                'category': self.category.pk,
                'description': 'Buku panduan revisi.',
                'publication_year': 2026,
                'pages': 230,
                'format': '15.5 x 23 cm (UNESCO)',
                'pub-price': '98000',
                'pub-ebook_price': '',
                'production_status': Publication.STATUS_ARCHIVED,
            }, follow=True)
            self.assertEqual(edit_res.status_code, 200)
            self.assertEqual(
                self.client.get(reverse('public:book_detail', kwargs={'slug': published_book.slug})).status_code,
                404,
            )

            # 6. Delete draft book
            draft = Book.objects.get(slug='naskah-draft-1')
            del_res = self.client.post(reverse('dashboard:book_delete', kwargs={'pk': draft.pk}), follow=True)
            self.assertEqual(del_res.status_code, 200)
            self.assertFalse(Book.objects.filter(pk=draft.pk).exists())

    def test_announcement_crud_publish_toggle_schedule_and_public_integration(self):
        self.client.force_login(self.publisher)
        future_dt = (timezone.now() + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')

        with override_settings(MEDIA_ROOT=self.temp_media):
            # Verify article URL path, category dropdown choices & modal form author_id capture
            articles_url = reverse('dashboard:articles')
            self.assertEqual(articles_url, '/dashboard/articles/')
            self.assertEqual(Article._meta.db_table, 'content_article')

            list_res = self.client.get(articles_url)
            self.assertEqual(list_res.status_code, 200)
            list_html = list_res.content.decode('utf-8')
            self.assertIn('Articles', list_html)
            for cat_opt in ('Berita', 'Pengumuman', 'Literasi'):
                self.assertIn(f'<option value="{cat_opt}"', list_html)

            res_modal = self.client.post(articles_url, {
                'title': 'Berita Literasi Terbaru',
                'category': 'Literasi',
                'excerpt': 'Ringkasan berita literasi.',
                'content': 'Konten lengkap artikel literasi.',
                'is_published': True,
            }, follow=True)
            self.assertEqual(res_modal.status_code, 200)
            modal_art = Article.objects.get(title='Berita Literasi Terbaru')
            self.assertEqual(modal_art.category, 'Literasi')
            self.assertEqual(modal_art.author_id, self.publisher.pk)

            # Invalid category not in Berita/Pengumuman/Literasi should fail validation
            res_invalid_cat = self.client.post(reverse('dashboard:article_create'), {
                'title': 'Artikel Kategori Invalid',
                'slug': '',
                'category': 'Kategori Tidak Valid',
                'author_name': 'Redaksi Iwira',
                'excerpt': 'Ringkasan.',
                'content': 'Konten.',
                'is_published': True,
            })
            self.assertEqual(res_invalid_cat.status_code, 200)
            self.assertFalse(Article.objects.filter(title='Artikel Kategori Invalid').exists())

            # Create scheduled future article -> should NOT be visible publicly yet
            res_sched = self.client.post(reverse('dashboard:article_create'), {
                'title': 'Pengumuman Terjadwal Masa Depan',
                'slug': '',
                'category': 'Pengumuman',
                'author_name': 'Redaksi Iwira',
                'excerpt': 'Ringkasan pengumuman terjadwal.',
                'content': 'Konten lengkap pengumuman masa depan.',
                'cover_image': _make_test_image('ann.png'),
                'is_published': True,
                'scheduled_for': future_dt,
            }, follow=True)
            self.assertEqual(res_sched.status_code, 200)
            sched_ann = Article.objects.get(title='Pengumuman Terjadwal Masa Depan')
            self.assertEqual(sched_ann.author_id, self.publisher.pk)
            self.assertTrue(sched_ann.is_scheduled_future)
            self.assertFalse(sched_ann.is_live)
            self.assertEqual(
                self.client.get(reverse('public:article_detail', kwargs={'slug': sched_ann.slug})).status_code,
                404,
            )

            # Edit schedule to immediate & keep published -> visible on public website
            res_live = self.client.post(reverse('dashboard:article_edit', kwargs={'pk': sched_ann.pk}), {
                'title': 'Pengumuman Penerimaan Naskah 2026',
                'slug': sched_ann.slug,
                'category': 'Berita',
                'author_name': 'Redaksi Iwira',
                'excerpt': 'Penerimaan naskah resmi dibuka.',
                'content': 'Paragraf pengumuman penerimaan naskah 2026.',
                'is_published': True,
                'scheduled_for': '',
            }, follow=True)
            self.assertEqual(res_live.status_code, 200)
            sched_ann.refresh_from_db()
            self.assertEqual(sched_ann.category, 'Berita')
            self.assertEqual(sched_ann.author_id, self.publisher.pk)
            self.assertTrue(sched_ann.is_live)

            pub_list = self.client.get(reverse('public:articles'))
            self.assertContains(pub_list, 'Artikel dan Ruang Literasi')
            self.assertContains(pub_list, 'Pengumuman Penerimaan Naskah 2026')
            pub_detail = self.client.get(reverse('public:article_detail', kwargs={'slug': sched_ann.slug}))
            self.assertEqual(pub_detail.status_code, 200)
            self.assertContains(pub_detail, sched_ann.cover_image.url)

            # Toggle publish -> unpublishes -> 404 on public
            self.client.post(reverse('dashboard:article_toggle_publish', kwargs={'pk': sched_ann.pk}))
            sched_ann.refresh_from_db()
            self.assertFalse(sched_ann.is_published)
            self.assertEqual(
                self.client.get(reverse('public:article_detail', kwargs={'slug': sched_ann.slug})).status_code,
                404,
            )

            # Toggle publish again -> live again
            self.client.post(reverse('dashboard:article_toggle_publish', kwargs={'pk': sched_ann.pk}))
            self.assertEqual(
                self.client.get(reverse('public:article_detail', kwargs={'slug': sched_ann.slug})).status_code,
                200,
            )

            # Delete article
            self.client.post(reverse('dashboard:article_delete', kwargs={'pk': sched_ann.pk}))
            self.assertFalse(Article.objects.filter(pk=sched_ann.pk).exists())

            # Test seed_dummy_articles command & DataTables search by author name
            from django.core.management import call_command

            Article.objects.all().delete()
            call_command('seed_dummy_articles')
            self.assertEqual(Article.objects.count(), 10)
            self.assertEqual(
                set(Article.objects.values_list('category', flat=True)),
                {'Berita', 'Pengumuman', 'Literasi'},
            )
            self.assertTrue(all(art.author_id == self.publisher.pk and bool(art.cover_image) for art in Article.objects.all()))

            dt_res = self.client.get(reverse('dashboard:dt_articles'), {'draw': 1, 'start': 0, 'length': 10, 'search[value]': 'Penerbit'})
            self.assertEqual(dt_res.status_code, 200)
            self.assertEqual(dt_res.json()['recordsFiltered'], 10)

    def test_profile_and_contact_messages_reflect_on_public(self):
        self.client.force_login(self.publisher)

        # 1. PublisherProfile update reflects on About & Contact public pages
        self.client.post(reverse('dashboard:publisher'), {
            'imprint_name': 'Penerbit Iwira Utama',
            'legal_name': 'PT Iwira Media Solusi Nusantara',
            'tagline': 'Mitra penerbitan buku ber-ISBN tepercaya se-Indonesia.',
            'philosophy': 'Menulis untuk Peradaban',
            'email': 'redaksi@iwira.web.id',
            'phone': '+62 812-3456-7890',
            'city': 'Pontianak & Jakarta, Indonesia',
            'nib_status': 'NIB Terverifikasi OSS',
            'perpusnas_status': 'Anggota IKAPI & Perpusnas RI',
            'description': 'Profil penerbit terbaru dari dashboard.',
            'vision': 'Visi baru penerbitan nasional.',
            'missions_text': 'Misi Satu\nMisi Dua',
        }, follow=True)
        self.assertEqual(PublisherProfile.objects.filter(is_active=True).count(), 1)
        about_res = self.client.get(reverse('public:about'))
        self.assertContains(about_res, 'PT Iwira Media Solusi Nusantara')
        self.assertContains(about_res, 'Visi baru penerbitan nasional.')
        contact_res = self.client.get(reverse('public:contact'))
        self.assertContains(contact_res, 'redaksi@iwira.web.id')
        self.assertContains(contact_res, 'Pontianak &amp; Jakarta, Indonesia')

        # 4. ContactMessage status update in Publisher dashboard
        cm = ContactMessage.objects.create(
            first_name='Dewi',
            last_name='Lestari',
            email='dewi@example.com',
            phone='081234567890',
            subject='Konsultasi Buku Ajar',
            message='Ingin menerbitkan buku ajar semester depan.',
        )
        self.client.post(reverse('dashboard:contact_message_status', kwargs={'pk': cm.pk}), {
            'status': ContactMessage.STATUS_REPLIED,
        })
        cm.refresh_from_db()
        self.assertEqual(cm.status, ContactMessage.STATUS_REPLIED)


class StaticPageContentEditorTests(TestCase):
    """Pengujian editor konten teks statis HTML (tentang-kami, layanan, panduan-penulis) untuk role Penerbit."""

    def setUp(self):
        ensure_role_groups()
        self.admin = User.objects.create_superuser(
            email='admin-pages@iwira.test',
            password='Password123!',
            first_name='Admin',
            last_name='Pages',
        )
        self.publisher = create_privileged_user(
            self.admin,
            email='publisher-pages@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            first_name='Penerbit',
            last_name='Pages',
        )
        self.editor = create_privileged_user(
            self.admin,
            email='editor-pages@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            first_name='Editor',
            last_name='Pages',
        )
        self.author = User.objects.create_user(
            email='author-pages@iwira.test',
            password='Password123!',
            first_name='Author',
            last_name='Pages',
            is_active=True,
            email_verified=True,
        )

    def test_permissions_and_sidebar_for_static_page_editor(self):
        urls = [
            reverse('dashboard:page_contents'),
            reverse('dashboard:website_seo_settings'),
            reverse('dashboard:page_content_edit', kwargs={'page_slug': 'tentang-kami'}),
            reverse('dashboard:page_content_edit', kwargs={'page_slug': 'layanan'}),
            reverse('dashboard:page_content_edit', kwargs={'page_slug': 'panduan-penulis'}),
        ]

        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('auth:login'), resp['Location'])

        for denied in (self.author, self.editor):
            self.client.force_login(denied)
            for url in urls:
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)

        self.client.force_login(self.publisher)
        Group.objects.get(name=User.Role.PUBLISHER).permissions.clear()
        self.assertEqual(self.client.get(urls[0]).status_code, 403)
        self.assertEqual(self.client.get(urls[1]).status_code, 403)

        ensure_role_groups()
        self.client.force_login(self.publisher)
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)
        overview_resp = self.client.get(urls[0])
        self.assertContains(overview_resp, 'Website Settings')
        self.assertContains(overview_resp, 'Metadata &amp; SEO')
        self.assertContains(overview_resp, 'About Us')
        self.assertContains(overview_resp, 'Services')
        self.assertContains(overview_resp, 'Author Guide')

        seo_resp = self.client.get(urls[1])
        self.assertContains(seo_resp, 'data-swal-confirm="edit"')
        self.assertContains(seo_resp, 'menu-dropdown-item-active')
        self.assertContains(seo_resp, 'Website Metadata &amp; SEO Settings')

        about_resp = self.client.get(urls[2])
        self.assertContains(about_resp, 'data-swal-confirm="edit"')
        self.assertContains(about_resp, 'menu-dropdown-item-active')
        self.assertContains(self.client.get(urls[3]), 'Edit Page Content: Services')
        self.assertContains(self.client.get(urls[4]), 'Edit Page Content: Author Guide')
        self.assertEqual(
            self.client.get(reverse('dashboard:page_content_edit', kwargs={'page_slug': 'halaman-tidak-ada'})).status_code,
            404,
        )

    def test_private_json_store_and_public_templates_match_all_editable_fields(self):
        store_path = resolve_json_store_path()
        self.assertTrue(store_path.is_file(), f'Missing private JSON store at {store_path}')
        # Verify JSON store is outside publicly served static/media roots and blocked on HTTP
        for public_root in (*settings.STATICFILES_DIRS, settings.MEDIA_ROOT, settings.STATIC_ROOT):
            self.assertNotIn(Path(public_root).resolve(), store_path.resolve().parents)

        for probe_url in (
            '/private_data/public_pages_content.json',
            '/private_data/.htaccess',
            '/static/private_data/public_pages_content.json',
        ):
            self.assertEqual(self.client.get(probe_url).status_code, 404)

        template_map = {
            'tentang-kami': Path(settings.BASE_DIR) / 'templates/public/pages/about.html',
            'layanan': Path(settings.BASE_DIR) / 'templates/public/pages/services.html',
            'panduan-penulis': Path(settings.BASE_DIR) / 'templates/public/pages/author_guide.html',
        }
        stored_json = load_all_pages_content()
        self.assertIn(WEBSITE_SEO_KEY, stored_json)
        self.assertEqual(list(stored_json[WEBSITE_SEO_KEY].keys()), list(WEBSITE_SEO_FIELDS_META.keys()))
        for slug, cfg in EDITABLE_PAGES.items():
            self.assertIn(slug, stored_json)
            expected_keys = list(cfg['fields_meta'].keys())
            collection_keys = list(cfg.get('collections', {}).keys())
            self.assertEqual(list(stored_json[slug].keys()), expected_keys + collection_keys)
            extracted = extract_editable_fields(slug)
            self.assertEqual([item['key'] for item in extracted], expected_keys)
            for item in extracted:
                self.assertTrue(item['value'], f'Empty initial value for {slug}.{item["key"]}')

            raw_tpl = template_map[slug].read_text(encoding='utf-8')
            self.assertNotIn('<!-- EDITABLE:', raw_tpl)
            for key in expected_keys:
                if slug == 'tentang-kami' and key == 'intro_paragraph':
                    self.assertIn('about_intro_paragraphs', raw_tpl)
                else:
                    self.assertIn(f'page_content.{key}', raw_tpl)
            for col_key in collection_keys:
                self.assertIn(f'page_content.{col_key}', raw_tpl)

    def test_publisher_updates_private_json_and_public_pages_retrieve_dynamically(self):
        temp_root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(temp_root, ignore_errors=True))
        shutil.copytree(Path(settings.BASE_DIR) / 'private_data', temp_root / 'private_data')
        temp_json_path = temp_root / 'private_data' / 'public_pages_content.json'

        template_files = {
            'tentang-kami': Path(settings.BASE_DIR) / 'templates/public/pages/about.html',
            'layanan': Path(settings.BASE_DIR) / 'templates/public/pages/services.html',
            'panduan-penulis': Path(settings.BASE_DIR) / 'templates/public/pages/author_guide.html',
        }
        initial_templates = {
            slug: path.read_text(encoding='utf-8')
            for slug, path in template_files.items()
        }

        self.client.force_login(self.publisher)

        with override_settings(
            BASE_DIR=temp_root,
            PRIVATE_DATA_ROOT=temp_root / 'private_data',
            PUBLIC_PAGES_CONTENT_FILE=temp_json_path,
        ):
            for slug, public_url_name, updated_lead, expected_class_marker in (
                (
                    'tentang-kami',
                    'public:about',
                    'Lead Tentang Kami Baru <script>alert(1)</script> {{ secret }}',
                    'border-yellow-500',
                ),
                (
                    'layanan',
                    'public:services',
                    'Lead Layanan Baru & Terpercaya untuk Penulis Nasional.',
                    'rounded-xl border border-neutral-200/90',
                ),
                (
                    'panduan-penulis',
                    'public:author_guide',
                    'Lead Panduan Penulis Edisi 2026 yang Ringkas & Jelas.',
                    'rounded-xl border border-yellow-500/20',
                ),
            ):
                current_fields = extract_editable_fields(slug, base_dir=temp_root)
                post_data = {item['key']: item['value'] for item in current_fields}
                post_data['lead'] = updated_lead
                post_data['unexpected_injected_key'] = 'should_be_ignored'
                if slug == 'tentang-kami':
                    collections = extract_editable_collections(slug, base_dir=temp_root)
                    post_data['missions[]'] = collections['missions']
                    post_data['legal_labels[]'] = [item['label'] for item in collections['legal_items']]
                    post_data['legal_values[]'] = [item['value'] for item in collections['legal_items']]
                    post_data['core_value_titles[]'] = [item['title'] for item in collections['core_values']]
                    post_data['core_value_descs[]'] = [item['desc'] for item in collections['core_values']]

                edit_url = reverse('dashboard:page_content_edit', kwargs={'page_slug': slug})
                resp = self.client.post(edit_url, post_data, follow=True)
                self.assertEqual(resp.status_code, 200)
                self.assertContains(resp, 'berhasil diperbarui pada file JSON privat')

                # Verify private JSON file persisted changes & rejected unknown keys
                stored = json.loads(temp_json_path.read_text(encoding='utf-8'))
                self.assertEqual(stored[slug]['lead'], updated_lead)
                self.assertNotIn('unexpected_injected_key', stored[slug])

                # Verify HTML templates were never mutated on disk
                self.assertEqual(template_files[slug].read_text(encoding='utf-8'), initial_templates[slug])

                # Verify public page retrieves updated plain text from private JSON & escapes safely
                public_resp = self.client.get(reverse(public_url_name))
                self.assertEqual(public_resp.status_code, 200)
                public_html = public_resp.content.decode('utf-8')
                self.assertIn(expected_class_marker, public_html)
                self.assertNotIn('<script>alert(1)</script>', public_html)
                if '<script>' in updated_lead:
                    self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', public_html)
                    self.assertIn('{{ secret }}', public_html)
                else:
                    self.assertIn(updated_lead.replace('&', '&amp;'), public_html)

                # Verify form re-reads plain text directly from private JSON store
                reloaded_fields = {
                    item['key']: item['value']
                    for item in extract_editable_fields(slug, base_dir=temp_root)
                }
                self.assertEqual(reloaded_fields['lead'], updated_lead)

            self.assertEqual(
                ActivityLog.objects.filter(actor=self.publisher, action='UPDATE_STATIC_PAGE').count(),
                3,
            )

    def test_about_page_editor_single_intro_inline_vision_and_dynamic_collections(self):
        temp_root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(temp_root, ignore_errors=True))
        shutil.copytree(Path(settings.BASE_DIR) / 'private_data', temp_root / 'private_data')
        temp_json_path = temp_root / 'private_data' / 'public_pages_content.json'

        self.client.force_login(self.publisher)
        edit_url = reverse('dashboard:page_content_edit', kwargs={'page_slug': 'tentang-kami'})

        with override_settings(
            BASE_DIR=temp_root,
            PRIVATE_DATA_ROOT=temp_root / 'private_data',
            PUBLIC_PAGES_CONTENT_FILE=temp_json_path,
        ):
            form_resp = self.client.get(edit_url)
            self.assertEqual(form_resp.status_code, 200)
            form_html = form_resp.content.decode('utf-8')
            self.assertIn('Intro Paragraph', form_html)
            self.assertNotIn('Intro Paragraph 1', form_html)
            self.assertNotIn('Intro Paragraph 2', form_html)
            self.assertIn('md:grid-cols-2', form_html)
            self.assertIn('+ Add Mission', form_html)
            self.assertIn('+ Add Legality Item', form_html)
            self.assertIn('+ Add Core Value', form_html)
            self.assertIn('dashboard/js/about-collections.js', form_html)

            base_post = {
                item['key']: item['value']
                for item in extract_editable_fields('tentang-kami', base_dir=temp_root)
            }

            # Validation: missions cannot be empty / omitted
            empty_missions_resp = self.client.post(edit_url, {
                **base_post,
                'missions[]': [],
                'legal_labels[]': [],
                'legal_values[]': [],
                'core_value_titles[]': [],
                'core_value_descs[]': [],
            })
            self.assertEqual(empty_missions_resp.status_code, 200)
            self.assertContains(empty_missions_resp, 'Daftar Misi wajib diisi minimal 1 poin')

            blank_mission_resp = self.client.post(edit_url, {
                **base_post,
                'missions[]': ['Misi Pertama', '   '],
            })
            self.assertEqual(blank_mission_resp.status_code, 200)
            self.assertContains(blank_mission_resp, 'Daftar Misi wajib diisi minimal 1 poin')

            # Save merged multi-paragraph intro, 2 missions, 0 legal items, and 2 core values
            valid_resp = self.client.post(
                edit_url,
                {
                    **base_post,
                    'intro_paragraph': 'Paragraf Intro Gabungan A.\n\nParagraf Intro Gabungan B.',
                    'missions[]': ['Misi Dinamis Pertama', 'Misi Dinamis Kedua'],
                    'legal_labels[]': [],
                    'legal_values[]': [],
                    'core_value_titles[]': ['Nilai Satu', 'Nilai Dua'],
                    'core_value_descs[]': ['Deskripsi Nilai Satu', 'Deskripsi Nilai Dua'],
                },
                follow=True,
            )
            self.assertEqual(valid_resp.status_code, 200)
            self.assertContains(valid_resp, 'berhasil diperbarui pada file JSON privat')

            stored_about = json.loads(temp_json_path.read_text(encoding='utf-8'))['tentang-kami']
            self.assertEqual(stored_about['missions'], ['Misi Dinamis Pertama', 'Misi Dinamis Kedua'])
            self.assertEqual(stored_about['legal_items'], [])
            self.assertEqual(len(stored_about['core_values']), 2)

            public_resp = self.client.get(reverse('public:about'))
            self.assertEqual(public_resp.status_code, 200)
            public_html = public_resp.content.decode('utf-8')
            self.assertIn('Paragraf Intro Gabungan A.', public_html)
            self.assertIn('Paragraf Intro Gabungan B.', public_html)
            self.assertIn('Misi Dinamis Pertama', public_html)
            self.assertIn('Misi Dinamis Kedua', public_html)
            self.assertNotIn('<dl class="divide-y', public_html)
            self.assertIn('Nilai Satu', public_html)
            self.assertIn('Deskripsi Nilai Dua', public_html)

    def test_publisher_updates_website_metadata_and_seo_in_private_json(self):
        temp_root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(temp_root, ignore_errors=True))
        shutil.copytree(Path(settings.BASE_DIR) / 'private_data', temp_root / 'private_data')
        temp_json_path = temp_root / 'private_data' / 'public_pages_content.json'

        self.client.force_login(self.publisher)
        seo_url = reverse('dashboard:website_seo_settings')

        with override_settings(
            PRIVATE_DATA_ROOT=temp_root / 'private_data',
            PUBLIC_PAGES_CONTENT_FILE=temp_json_path,
        ):
            fields = extract_website_seo_fields(base_dir=temp_root)
            post_data = {item['key']: item['value'] for item in fields}

            # Validation rejects invalid canonical URL scheme
            invalid_data = {**post_data, 'site_base_url': 'iwiramediasolusi.web.id'}
            invalid_resp = self.client.post(seo_url, invalid_data)
            self.assertEqual(invalid_resp.status_code, 200)
            self.assertContains(invalid_resp, 'http:// atau https://')

            post_data.update({
                'site_name': 'Iwira Press Custom',
                'meta_keywords': 'penerbit akademik, buku ajar, isbn resmi',
                'meta_author': 'Tim Iwira Media <script>alert(1)</script>',
                'robots': 'index, follow',
                'site_base_url': 'https://penerbitiwira.id/',
                'google_site_verification': 'verify-token-2026',
                'home_meta_title': 'Beranda Iwira Press Custom | ISBN Resmi',
                'home_meta_description': 'Deskripsi SEO beranda terbaru dari JSON privat.',
                'about_meta_title': 'Tentang Iwira SEO Custom',
                'about_meta_description': 'Meta deskripsi khusus halaman tentang kami.',
                'services_meta_title': 'Layanan Iwira SEO Custom',
                'author_guide_meta_title': 'Panduan Penulis SEO Custom',
                'unexpected_seo_key': 'ignored',
            })

            resp = self.client.post(seo_url, post_data, follow=True)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'Pengaturan Metadata &amp; SEO website berhasil diperbarui pada file JSON privat.')

            stored = json.loads(temp_json_path.read_text(encoding='utf-8'))
            self.assertEqual(stored[WEBSITE_SEO_KEY]['site_name'], 'Iwira Press Custom')
            self.assertEqual(stored[WEBSITE_SEO_KEY]['site_base_url'], 'https://penerbitiwira.id')
            self.assertNotIn('unexpected_seo_key', stored[WEBSITE_SEO_KEY])
            # Existing static page contents stay intact in the same JSON file
            self.assertIn('tentang-kami', stored)
            self.assertIn('layanan', stored)
            self.assertIn('panduan-penulis', stored)

            home_html = self.client.get(reverse('public:home')).content.decode('utf-8')
            self.assertIn('<title>Beranda Iwira Press Custom | ISBN Resmi</title>', home_html)
            self.assertIn('<meta content="Deskripsi SEO beranda terbaru dari JSON privat." name="description">', home_html)
            self.assertIn('<meta name="keywords" content="penerbit akademik, buku ajar, isbn resmi">', home_html)
            self.assertIn('<meta name="google-site-verification" content="verify-token-2026">', home_html)
            self.assertIn('<link rel="canonical" href="https://penerbitiwira.id/">', home_html)
            self.assertIn('<meta property="og:site_name" content="Iwira Press Custom">', home_html)
            self.assertNotIn('<script>alert(1)</script>', home_html)
            self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', home_html)

            about_html = self.client.get(reverse('public:about')).content.decode('utf-8')
            self.assertIn('<title>Tentang Iwira SEO Custom</title>', about_html)
            self.assertIn('<link rel="canonical" href="https://penerbitiwira.id/tentang-kami/">', about_html)

            self.assertEqual(
                ActivityLog.objects.filter(actor=self.publisher, action='UPDATE_WEBSITE_SEO').count(),
                1,
            )
