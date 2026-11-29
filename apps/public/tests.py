import re
from pathlib import Path
from urllib.parse import quote

from django.apps import apps
from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from apps.communication.models import ContactMessage
from apps.public.data import ANNOUNCEMENTS, AUTHORS, BOOKS
from apps.public.services import get_missing_model_dependencies


class PublicWebsiteViewsTestCase(TestCase):
    """Integration and regression tests for all Penerbit Iwira public pages."""

    PUBLIC_NAMED_PAGES = [
        ('public:home', {}),
        ('public:about', {}),
        ('public:books', {}),
        ('public:book_detail', {'slug': BOOKS[0]['slug']}),
        ('public:services', {}),
        ('public:author_guide', {}),
        ('public:articles', {}),
        ('public:article_detail', {'slug': ANNOUNCEMENTS[0]['slug']}),
        ('public:blog', {}),
        ('public:blog_detail', {'slug': 'post-1'}),
        ('public:authors', {}),
        ('public:author_detail', {'slug': AUTHORS[0]['slug']}),
        ('public:contact', {}),
    ]

    def test_all_public_pages_accessible_without_login(self):
        for url_name, kwargs in self.PUBLIC_NAMED_PAGES:
            url = reverse(url_name, kwargs=kwargs)
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, f'Expected 200 for {url_name} ({url})')
            html = response.content.decode('utf-8')
            self.assertNotIn('tailadmin', html.lower(), f'Dashboard asset leaked into {url_name}')

    def test_seo_title_meta_description_and_slug_present(self):
        for url_name, kwargs in self.PUBLIC_NAMED_PAGES:
            url = reverse(url_name, kwargs=kwargs)
            response = self.client.get(url)
            html = response.content.decode('utf-8')
            self.assertRegex(html, r'<title>[^<]+</title>', f'Missing <title> on {url}')
            self.assertRegex(html, r'<meta content="[^"]+" name="description">', f'Missing meta description on {url}')
            self.assertRegex(html, r'<meta name="slug" content="[^"]+">', f'Missing slug meta on {url}')

    def test_unknown_slugs_return_404(self):
        for url_name in ('public:book_detail', 'public:author_detail', 'public:article_detail', 'public:blog_detail'):
            response = self.client.get(reverse(url_name, kwargs={'slug': 'tidak-ada-slug-ini'}))
            self.assertEqual(response.status_code, 404)

    def test_static_assets_images_fonts_and_no_broken_relative_links(self):
        static_pattern = re.compile(r'["\'](/static/([^"\']+))["\']')
        checked_urls = [reverse(name, kwargs=kw) for name, kw in self.PUBLIC_NAMED_PAGES]

        for url in checked_urls:
            response = self.client.get(url)
            html = response.content.decode('utf-8')
            self.assertIn('Cinzel+Decorative', html, f'Missing Cinzel Decorative font on {url}')
            self.assertIn('Dancing+Script', html, f'Missing Dancing Script font on {url}')
            self.assertIn('MainLayout.CKfR9JkY.css', html, f'Missing public stylesheet on {url}')
            self.assertNotIn('../layanan/', html, f'Broken relative link found on {url}')
            self.assertNotIn('./katalog/', html, f'Broken relative link found on {url}')
            self.assertNotIn("url('/banner-pattern.svg')", html, f'Broken root SVG URL found on {url}')

            for _full, rel_path in static_pattern.findall(html):
                asset_file = Path(settings.BASE_DIR) / 'static' / rel_path
                self.assertTrue(asset_file.is_file(), f'Referenced static asset missing on disk: {asset_file} (from {url})')

    def test_responsive_and_navigation_markers(self):
        response = self.client.get(reverse('public:home'))
        html = response.content.decode('utf-8')
        self.assertIn('hs-collapse-toggle', html)
        self.assertIn('md:flex', html)
        self.assertIn('sm:px-6', html)
        self.assertIn('lg:px-8', html)
        for nav_target in ('public:home', 'public:about', 'public:books', 'public:services', 'public:author_guide', 'public:articles', 'public:contact'):
            self.assertIn(f'href="{reverse(nav_target)}"', html)

    def test_catalog_pagination_and_category_filter(self):
        url = reverse('public:books')
        page1 = self.client.get(url)
        page2 = self.client.get(f'{url}?page=2')
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page1.context['books']), 4)
        self.assertEqual(len(page2.context['books']), 4)
        slugs_p1 = {b['slug'] for b in page1.context['books']}
        slugs_p2 = {b['slug'] for b in page2.context['books']}
        self.assertTrue(slugs_p1.isdisjoint(slugs_p2))
        self.assertContains(page1, '?page=2')
        self.assertContains(page2, '?page=1')

        filtered = self.client.get(f"{url}?category={quote('Sains & Teknologi')}")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.context['books']), 2)
        self.assertTrue(all(b['category'] == 'Sains & Teknologi' for b in filtered.context['books']))

    def test_announcements_pagination(self):
        url = reverse('public:articles')
        self.assertEqual(url, '/artikel/')
        page1 = self.client.get(url)
        self.assertContains(page1, 'Artikel dan Ruang Literasi')
        page2 = self.client.get(f'{url}?page=2')
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page1.context['articles']), 2)
        self.assertEqual(len(page2.context['articles']), 2)
        slugs_p1 = {a['slug'] for a in page1.context['articles']}
        slugs_p2 = {a['slug'] for a in page2.context['articles']}
        self.assertTrue(slugs_p1.isdisjoint(slugs_p2))
        self.assertContains(page1, '?page=2')
        self.assertContains(page2, '?page=1')

    def test_contact_form_prefill_validation_and_persistence(self):
        url = reverse('public:contact')
        prefill_res = self.client.get(f'{url}?naskah=buku-ajar')
        self.assertEqual(prefill_res.status_code, 200)
        self.assertIn('Buku Ajar', prefill_res.context['form'].initial.get('subject', ''))
        self.assertContains(prefill_res, 'vendor/quill/quill.snow.css')
        self.assertContains(prefill_res, 'vendor/quill/quill-handlers.js')

        invalid_res = self.client.post(url, {
            'first_name': 'A',
            'last_name': '',
            'email': 'bukan-email',
            'phone': '123',
            'subject': 'Test',
            'message': 'Pendek',
        })
        self.assertEqual(invalid_res.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertTrue(invalid_res.context['form'].errors)

        valid_res = self.client.post(url, {
            'first_name': 'Siti',
            'last_name': 'Rahmawati, M.Pd.',
            'email': 'siti.rahma@example.com',
            'phone': '081234567890',
            'subject': 'Penerbitan Buku Ajar',
            'message': 'Saya ingin menerbitkan naskah buku ajar Metodologi Pembelajaran ber-ISBN.',
        }, follow=True)
        self.assertEqual(valid_res.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)
        saved = ContactMessage.objects.first()
        self.assertEqual(saved.first_name, 'Siti')
        self.assertEqual(saved.email, 'siti.rahma@example.com')
        self.assertEqual(saved.status, ContactMessage.STATUS_NEW)
        self.assertContains(valid_res, 'Terima kasih, Siti')

    def test_no_duplicate_models_in_public_and_missing_dependencies_reported(self):
        public_models = list(apps.get_app_config('public').get_models())
        self.assertEqual(public_models, [])
        self.assertEqual(get_missing_model_dependencies(), [])
