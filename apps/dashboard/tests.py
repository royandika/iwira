import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.permissions import ensure_role_groups
from apps.accounts.services import create_privileged_user
from apps.communication.models import EditorialMessage
from apps.core.models import ActivityLog
from apps.submission.models import EditorialReview, ManuscriptSubmission

User = get_user_model()


class DashboardRoleAccessTests(TestCase):
    """Pengujian lengkap Dashboard Shell, Role Landing, Dynamic Sidebar, dan Server-Side Access Control."""

    def setUp(self):
        ensure_role_groups()
        self.admin = User.objects.create_superuser(
            email='admin-dash@iwira.test',
            password='Password123!',
            first_name='Admin',
            last_name='Utama',
        )
        self.publisher = create_privileged_user(
            self.admin,
            email='publisher-dash@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            first_name='Tim',
            last_name='Penerbit',
        )
        self.editor1 = create_privileged_user(
            self.admin,
            email='editor1-dash@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            first_name='Andi',
            last_name='EditorSatu',
        )
        self.editor2 = create_privileged_user(
            self.admin,
            email='editor2-dash@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            first_name='Rina',
            last_name='EditorDua',
        )
        self.author1 = User.objects.create_user(
            email='author1-dash@iwira.test',
            password='Password123!',
            first_name='Budi',
            last_name='PenulisSatu',
            is_active=True,
            email_verified=True,
        )
        self.author2 = User.objects.create_user(
            email='author2-dash@iwira.test',
            password='Password123!',
            first_name='Citra',
            last_name='PenulisDua',
            is_active=True,
            email_verified=True,
        )

        self.sub_assigned_to_e1 = ManuscriptSubmission.objects.create(
            author=self.author1,
            assigned_editor=self.editor1,
            title='Naskah AI untuk Dosen',
            category='Sains & Teknologi',
            service_package='Akademik & Buku Ajar',
            synopsis='Sinopsis lengkap penelitian kecerdasan buatan terapan.',
            estimated_pages=180,
            status=ManuscriptSubmission.STATUS_UNDER_REVIEW,
        )
        self.sub_assigned_to_e2 = ManuscriptSubmission.objects.create(
            author=self.author2,
            assigned_editor=self.editor2,
            title='Naskah Kebijakan Daerah',
            category='Sosial & Humaniora',
            service_package='Konversi Tesis / Disertasi',
            synopsis='Sinopsis kebijakan tata kelola pemerintah daerah.',
            estimated_pages=150,
            status=ManuscriptSubmission.STATUS_UNDER_REVIEW,
        )
        self.sub_unassigned = ManuscriptSubmission.objects.create(
            author=self.author1,
            assigned_editor=None,
            title='Naskah Belum Ditugaskan',
            category='Ekonomi & Bisnis',
            service_package='Self-Publishing / Populer',
            synopsis='Sinopsis naskah UMKM kreatif.',
            estimated_pages=130,
            status=ManuscriptSubmission.STATUS_SUBMITTED,
        )

    def _url_matrix(self):
        return {
            'admin': [
                reverse('dashboard:admin_home'),
                reverse('dashboard:users'),
                reverse('dashboard:settings'),
                reverse('dashboard:activity_logs'),
            ],
            'publisher': [
                reverse('dashboard:publisher_home'),
                reverse('dashboard:books'),
                reverse('dashboard:categories'),
                reverse('dashboard:announcements'),
                reverse('dashboard:services'),
                reverse('dashboard:guidelines'),
                reverse('dashboard:submissions'),
                reverse('dashboard:submission_detail', kwargs={'pk': self.sub_assigned_to_e1.pk}),
                reverse('dashboard:editors'),
                reverse('dashboard:authors'),
                reverse('dashboard:isbn'),
                reverse('dashboard:publisher'),
            ],
            'editor': [
                reverse('dashboard:editor_home'),
                reverse('dashboard:editor_submissions'),
                reverse('dashboard:editor_reviews'),
            ],
            'author': [
                reverse('dashboard:author_home'),
                reverse('dashboard:my_submissions'),
                reverse('dashboard:submit_manuscript'),
            ],
            'shared': [
                reverse('dashboard:messages'),
                reverse('dashboard:profile'),
            ],
        }

    def test_unauthenticated_users_redirected_to_login(self):
        matrix = self._url_matrix()
        all_urls = [reverse('dashboard:index')] + [u for group in matrix.values() for u in group]
        all_urls.append(reverse('dashboard:editor_submission_detail', kwargs={'pk': self.sub_assigned_to_e1.pk}))
        all_urls.append(reverse('dashboard:my_submission_detail', kwargs={'pk': self.sub_assigned_to_e1.pk}))
        for url in all_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302, f'Expected redirect to login for {url}')
            self.assertIn(reverse('auth:login'), resp['Location'])

    def test_author_cannot_access_publisher_editor_or_admin_urls(self):
        matrix = self._url_matrix()
        self.client.force_login(self.author1)

        for url in matrix['author'] + matrix['shared']:
            self.assertEqual(self.client.get(url).status_code, 200, f'Author should access {url}')

        for url in matrix['publisher'] + matrix['editor'] + matrix['admin']:
            self.assertEqual(self.client.get(url).status_code, 403, f'Author must get 403 on {url}')

        # Author can open own submission, must get 403 on other author's submission
        own_url = reverse('dashboard:my_submission_detail', kwargs={'pk': self.sub_assigned_to_e1.pk})
        other_url = reverse('dashboard:my_submission_detail', kwargs={'pk': self.sub_assigned_to_e2.pk})
        self.assertEqual(self.client.get(own_url).status_code, 200)
        self.assertEqual(self.client.get(other_url).status_code, 403)

    def test_editor_cannot_access_unassigned_submission_or_other_role_urls(self):
        matrix = self._url_matrix()
        self.client.force_login(self.editor1)

        for url in matrix['editor'] + matrix['shared']:
            self.assertEqual(self.client.get(url).status_code, 200, f'Editor should access {url}')

        for url in matrix['publisher'] + matrix['author'] + matrix['admin']:
            self.assertEqual(self.client.get(url).status_code, 403, f'Editor must get 403 on {url}')

        # Assigned submission allowed -> 200
        assigned_url = reverse('dashboard:editor_submission_detail', kwargs={'pk': self.sub_assigned_to_e1.pk})
        self.assertEqual(self.client.get(assigned_url).status_code, 200)

        # Unassigned & other editor's submission blocked -> 403 (both GET and POST)
        other_editor_url = reverse('dashboard:editor_submission_detail', kwargs={'pk': self.sub_assigned_to_e2.pk})
        unassigned_url = reverse('dashboard:editor_submission_detail', kwargs={'pk': self.sub_unassigned.pk})
        self.assertEqual(self.client.get(other_editor_url).status_code, 403)
        self.assertEqual(self.client.get(unassigned_url).status_code, 403)
        self.assertEqual(
            self.client.post(
                other_editor_url,
                {'action_type': 'submit_review', 'decision': EditorialReview.RECOMMENDATION_ACCEPT, 'review_note': 'Hack'},
            ).status_code,
            403,
        )

    def test_publisher_cannot_access_admin_config_without_permission(self):
        matrix = self._url_matrix()
        self.client.force_login(self.publisher)

        for url in matrix['publisher'] + matrix['shared']:
            self.assertEqual(self.client.get(url).status_code, 200, f'Publisher should access {url}')

        for url in matrix['admin'] + matrix['editor'] + matrix['author']:
            self.assertEqual(self.client.get(url).status_code, 403, f'Publisher must get 403 on {url}')

    def test_admin_can_access_admin_and_operational_urls(self):
        matrix = self._url_matrix()
        self.client.force_login(self.admin)

        for group in ('admin', 'publisher', 'editor', 'author', 'shared'):
            for url in matrix[group]:
                self.assertEqual(self.client.get(url).status_code, 200, f'Admin should access {url}')

    def test_dynamic_sidebar_menus_per_role(self):
        # ADMIN sidebar items
        self.client.force_login(self.admin)
        admin_sidebar = self.client.get(reverse('dashboard:admin_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'Users', 'System Settings', 'Activity Logs'):
            self.assertIn(label, admin_sidebar)
        self.assertNotIn('Submit Manuscript', admin_sidebar)

        # PUBLISHER sidebar items
        self.client.force_login(self.publisher)
        pub_sidebar = self.client.get(reverse('dashboard:publisher_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'Books', 'Categories', 'Announcements', 'Services', 'Guidelines', 'Submissions', 'Editors', 'Authors'):
            self.assertIn(label, pub_sidebar)
        for hidden in ('System Settings', 'Activity Logs', 'Submit Manuscript', 'Assigned Submissions'):
            self.assertNotIn(hidden, pub_sidebar)

        # EDITOR sidebar items
        self.client.force_login(self.editor1)
        ed_sidebar = self.client.get(reverse('dashboard:editor_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'Assigned Submissions', 'Reviews', 'Messages'):
            self.assertIn(label, ed_sidebar)
        for hidden in ('Books', 'Users', 'System Settings', 'Submit Manuscript'):
            self.assertNotIn(hidden, ed_sidebar)

        # AUTHOR sidebar items
        self.client.force_login(self.author1)
        au_sidebar = self.client.get(reverse('dashboard:author_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'My Submissions', 'Submit Manuscript', 'Messages', 'Profile'):
            self.assertIn(label, au_sidebar)
        for hidden in ('Books', 'Users', 'System Settings', 'Assigned Submissions', 'Editors'):
            self.assertNotIn(hidden, au_sidebar)

    def test_tailadmin_shell_components_and_assets_present(self):
        self.client.force_login(self.publisher)
        resp = self.client.get(reverse('dashboard:publisher_home'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('dashboard/css/style.css', html)
        self.assertIn('dashboard/js/bundle.js', html)
        self.assertIn('aria-label="sidebar navigation"', html)
        self.assertIn('aria-label="Breadcrumb"', html)
        self.assertIn('aria-label="Toggle notifications"', html)
        self.assertIn('<main id="main-content"', html)
        self.assertIn('<footer', html)

        for rel_path in ('dashboard/css/style.css', 'dashboard/js/bundle.js'):
            self.assertTrue((Path(settings.BASE_DIR) / 'static' / rel_path).is_file())

    def test_end_to_end_submission_assignment_review_and_messaging(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        # 1. Author submits new manuscript with valid PDF file
        self.client.force_login(self.author1)
        pdf_file = SimpleUploadedFile('riset-modern.pdf', b'%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF\n', content_type='application/pdf')
        sub_res = self.client.post(reverse('dashboard:submit_manuscript'), {
            'title': 'Panduan Praktis Riset Modern',
            'subtitle': 'Pendekatan Terintegrasi',
            'category': 'Sains & Teknologi',
            'keywords': 'riset, metodologi',
            'service_package': 'Akademik & Buku Ajar',
            'estimated_pages': 160,
            'synopsis': 'Panduan praktis riset akademik lengkap dengan studi kasus.',
            'manuscript_file': pdf_file,
            'author_note': 'Versi pertama naskah lengkap.',
            'action': 'submit',
        }, follow=True)
        self.assertEqual(sub_res.status_code, 200)
        new_sub = ManuscriptSubmission.objects.get(title='Panduan Praktis Riset Modern')
        self.assertEqual(new_sub.author, self.author1)
        self.assertEqual(new_sub.current_status, ManuscriptSubmission.STATUS_SUBMITTED)
        self.assertEqual(new_sub.versions.count(), 1)
        self.assertIsNone(new_sub.assigned_editor)

        # 2. Publisher assigns editor1
        self.client.force_login(self.publisher)
        assign_res = self.client.post(
            reverse('dashboard:submission_detail', kwargs={'pk': new_sub.pk}),
            {
                'action_type': 'assign_editor',
                'assigned_editor': self.editor1.pk,
                'assignment_note': 'Mohon telaah kelayakan akademik.',
            },
            follow=True,
        )
        self.assertEqual(assign_res.status_code, 200)
        new_sub.refresh_from_db()
        self.assertEqual(new_sub.assigned_editor, self.editor1)
        self.assertEqual(new_sub.current_status, ManuscriptSubmission.STATUS_ASSIGNED)

        # 3. Editor2 still forbidden, Editor1 accepts assignment & submits review
        self.client.force_login(self.editor2)
        self.assertEqual(
            self.client.get(reverse('dashboard:editor_submission_detail', kwargs={'pk': new_sub.pk})).status_code,
            403,
        )

        self.client.force_login(self.editor1)
        rev_res = self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': new_sub.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_MINOR,
                'review_note': 'Perbaiki penomoran tabel pada Bab 2.',
                'internal_note': 'Catatan internal rahasia editor.',
            },
            follow=True,
        )
        self.assertEqual(rev_res.status_code, 200)
        new_sub.refresh_from_db()
        self.assertEqual(new_sub.current_status, ManuscriptSubmission.STATUS_REVISION_REQUIRED)

        msg_res = self.client.post(reverse('dashboard:messages'), {
            'recipient': self.author1.pk,
            'submission': new_sub.pk,
            'subject': 'Catatan Review Bab 2',
            'body': 'Mohon tinjau catatan revisi ringan pada Bab 2.',
        }, follow=True)
        self.assertEqual(msg_res.status_code, 200)
        self.assertTrue(EditorialMessage.objects.filter(recipient=self.author1, subject='Catatan Review Bab 2').exists())
        self.assertTrue(ActivityLog.objects.filter(action='ASSIGN_EDITOR').exists())
