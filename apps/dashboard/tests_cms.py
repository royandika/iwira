import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.permissions import ensure_role_groups
from apps.accounts.services import create_privileged_user
from apps.catalog.models import Book, BookCategory
from apps.communication.models import ContactMessage
from apps.content.models import Announcement
from apps.publisher.models import AuthorGuideline, PublisherProfile, PublishingService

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
            reverse('dashboard:announcements'),
            reverse('dashboard:announcement_create'),
            reverse('dashboard:services'),
            reverse('dashboard:guidelines'),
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
            author='Budi',
            category=cat,
            description='Deskripsi',
            pages=100,
        )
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
            # 1. Create two DRAFT books WITHOUT ISBN -> both must succeed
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
                    'price': '',
                    'ebook_price': '',
                    'publication_status': Book.STATUS_DRAFT,
                }, follow=True)
                self.assertEqual(res_draft.status_code, 200)
            self.assertEqual(Book.objects.filter(publication_status=Book.STATUS_DRAFT, isbn__isnull=True).count(), 2)

            # DRAFT book must NOT appear in public catalog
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
                'publication_status': Book.STATUS_PUBLISHED,
            })
            self.assertEqual(invalid_isbn_res.status_code, 200)
            self.assertIn('isbn', invalid_isbn_res.context['form'].errors)

            # 3. Create PUBLISHED book with valid ISBN-13 and uploaded cover image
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
                'price': '95000',
                'ebook_price': '59000',
                'publication_status': Book.STATUS_PUBLISHED,
            }, follow=True)
            self.assertEqual(pub_res.status_code, 200)
            published_book = Book.objects.get(slug='kecerdasan-buatan-terapan')
            self.assertTrue(bool(published_book.cover))
            self.assertEqual(published_book.isbn, '978-602-441-123-7')

            # Public website immediately displays published book and its uploaded cover
            public_cat = self.client.get(reverse('public:books'))
            self.assertContains(public_cat, 'Kecerdasan Buatan Terapan')
            self.assertContains(public_cat, published_book.cover.url)
            public_detail = self.client.get(reverse('public:book_detail', kwargs={'slug': published_book.slug}))
            self.assertEqual(public_detail.status_code, 200)
            self.assertContains(public_detail, '978-602-441-123-7')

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
                'publication_status': Book.STATUS_DRAFT,
            })
            self.assertEqual(dup_res.status_code, 200)
            self.assertIn('isbn', dup_res.context['form'].errors)
            self.assertIn('slug', dup_res.context['form'].errors)

            # 5. Update book to ARCHIVED -> hidden again from public catalog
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
                'price': '98000',
                'ebook_price': '',
                'publication_status': Book.STATUS_ARCHIVED,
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
            # Create scheduled future announcement -> should NOT be visible publicly yet
            res_sched = self.client.post(reverse('dashboard:announcement_create'), {
                'title': 'Pengumuman Terjadwal Masa Depan',
                'slug': '',
                'category': 'Pengumuman Redaksi',
                'author_name': 'Redaksi Iwira',
                'excerpt': 'Ringkasan pengumuman terjadwal.',
                'content': 'Konten lengkap pengumuman masa depan.',
                'cover_image': _make_test_image('ann.png'),
                'is_published': True,
                'scheduled_for': future_dt,
            }, follow=True)
            self.assertEqual(res_sched.status_code, 200)
            sched_ann = Announcement.objects.get(title='Pengumuman Terjadwal Masa Depan')
            self.assertTrue(sched_ann.is_scheduled_future)
            self.assertFalse(sched_ann.is_live)
            self.assertEqual(
                self.client.get(reverse('public:announcement_detail', kwargs={'slug': sched_ann.slug})).status_code,
                404,
            )

            # Edit schedule to immediate & keep published -> visible on public website
            res_live = self.client.post(reverse('dashboard:announcement_edit', kwargs={'pk': sched_ann.pk}), {
                'title': 'Pengumuman Penerimaan Naskah 2026',
                'slug': sched_ann.slug,
                'category': 'Pengumuman Redaksi',
                'author_name': 'Redaksi Iwira',
                'excerpt': 'Penerimaan naskah resmi dibuka.',
                'content': 'Paragraf pengumuman penerimaan naskah 2026.',
                'is_published': True,
                'scheduled_for': '',
            }, follow=True)
            self.assertEqual(res_live.status_code, 200)
            sched_ann.refresh_from_db()
            self.assertTrue(sched_ann.is_live)

            pub_list = self.client.get(reverse('public:announcements'))
            self.assertContains(pub_list, 'Pengumuman Penerimaan Naskah 2026')
            pub_detail = self.client.get(reverse('public:announcement_detail', kwargs={'slug': sched_ann.slug}))
            self.assertEqual(pub_detail.status_code, 200)
            self.assertContains(pub_detail, sched_ann.cover_image.url)

            # Toggle publish -> unpublishes -> 404 on public
            self.client.post(reverse('dashboard:announcement_toggle_publish', kwargs={'pk': sched_ann.pk}))
            sched_ann.refresh_from_db()
            self.assertFalse(sched_ann.is_published)
            self.assertEqual(
                self.client.get(reverse('public:announcement_detail', kwargs={'slug': sched_ann.slug})).status_code,
                404,
            )

            # Toggle publish again -> live again
            self.client.post(reverse('dashboard:announcement_toggle_publish', kwargs={'pk': sched_ann.pk}))
            self.assertEqual(
                self.client.get(reverse('public:announcement_detail', kwargs={'slug': sched_ann.slug})).status_code,
                200,
            )

            # Delete announcement
            self.client.post(reverse('dashboard:announcement_delete', kwargs={'pk': sched_ann.pk}))
            self.assertFalse(Announcement.objects.filter(pk=sched_ann.pk).exists())

    def test_services_guidelines_profile_and_contact_messages_reflect_on_public(self):
        self.client.force_login(self.publisher)

        # 1. Publishing Service CRUD + display order
        self.client.post(reverse('dashboard:services'), {
            'name': 'Paket Kilat ISBN',
            'badge': 'Akademik',
            'description': 'Layanan cepat penerbitan buku ajar.',
            'price': '1750000',
            'features_text': 'ISBN Resmi\nLayout UNESCO',
            'display_order': 2,
            'is_published': True,
        }, follow=True)
        self.client.post(reverse('dashboard:services'), {
            'name': 'Paket Utama Dosen',
            'badge': 'Unggulan',
            'description': 'Paket penerbitan prioritas untuk dosen.',
            'price': '',
            'features_text': 'Editing Penuh\nHKI Resmi',
            'display_order': 1,
            'is_published': True,
        }, follow=True)
        svc_hidden = PublishingService.objects.create(
            name='Layanan Internal Tersembunyi',
            description='Tidak dipublikasikan.',
            display_order=3,
            is_published=False,
        )
        services_pub_html = self.client.get(reverse('public:services')).content.decode('utf-8')
        self.assertIn('Paket Utama Dosen', services_pub_html)
        self.assertIn('Paket Kilat ISBN', services_pub_html)
        self.assertNotIn('Layanan Internal Tersembunyi', services_pub_html)
        self.assertLess(services_pub_html.index('Paket Utama Dosen'), services_pub_html.index('Paket Kilat ISBN'))

        # Edit & delete service
        svc_kilat = PublishingService.objects.get(name='Paket Kilat ISBN')
        self.client.post(reverse('dashboard:service_edit', kwargs={'pk': svc_kilat.pk}), {
            'name': 'Paket Kilat ISBN Plus',
            'slug': svc_kilat.slug,
            'badge': 'Akademik',
            'description': 'Diperbarui.',
            'price': '1850000',
            'features_text': 'ISBN Resmi',
            'display_order': 2,
            'is_published': True,
        })
        self.assertContains(self.client.get(reverse('public:services')), 'Paket Kilat ISBN Plus')
        self.client.post(reverse('dashboard:service_delete', kwargs={'pk': svc_hidden.pk}))
        self.assertFalse(PublishingService.objects.filter(pk=svc_hidden.pk).exists())

        # 2. Author Guidelines CRUD
        self.client.post(reverse('dashboard:guidelines'), {
            'title': 'Ketentuan Format Naskah Terbaru',
            'section_group': AuthorGuideline.GROUP_REQUIREMENT,
            'summary': 'Standar Microsoft Word terkini',
            'content': 'Gunakan font Times New Roman 12 pt.\nSertakan kata pengantar dan daftar pustaka.',
            'display_order': 1,
            'is_published': True,
        })
        guide_obj = AuthorGuideline.objects.get(title='Ketentuan Format Naskah Terbaru')
        self.assertContains(self.client.get(reverse('public:author_guide')), 'Ketentuan Format Naskah Terbaru')
        self.client.post(reverse('dashboard:guideline_edit', kwargs={'pk': guide_obj.pk}), {
            'title': 'Ketentuan Format Naskah 2026',
            'slug': guide_obj.slug,
            'section_group': AuthorGuideline.GROUP_REQUIREMENT,
            'summary': 'Updated',
            'content': 'Gunakan template Word resmi Penerbit Iwira.',
            'display_order': 1,
            'is_published': True,
        })
        self.assertContains(self.client.get(reverse('public:author_guide')), 'Ketentuan Format Naskah 2026')
        self.client.post(reverse('dashboard:guideline_delete', kwargs={'pk': guide_obj.pk}))
        self.assertFalse(AuthorGuideline.objects.filter(pk=guide_obj.pk).exists())

        # 3. PublisherProfile update reflects on About & Contact public pages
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
