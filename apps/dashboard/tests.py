import re
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.permissions import ensure_role_groups
from apps.accounts.services import create_privileged_user
from apps.communication.models import EditorialMessage
from apps.core.models import ActivityLog, SystemSettings
from apps.submission.models import EditorialReview, ManuscriptSubmission

User = get_user_model()


class DashboardRoleAccessTests(TestCase):
    """Pengujian lengkap Dashboard Shell, Role Landing, Dynamic Sidebar, dan Server-Side Access Control."""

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
            status=ManuscriptSubmission.STATUS_IN_REVIEW,
        )
        self.sub_assigned_to_e2 = ManuscriptSubmission.objects.create(
            author=self.author2,
            assigned_editor=self.editor2,
            title='Naskah Kebijakan Daerah',
            category='Sosial & Humaniora',
            service_package='Konversi Tesis / Disertasi',
            synopsis='Sinopsis kebijakan tata kelola pemerintah daerah.',
            estimated_pages=150,
            status=ManuscriptSubmission.STATUS_IN_REVIEW,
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
                reverse('dashboard:articles'),
                reverse('dashboard:website_seo_settings'),
                reverse('dashboard:submissions'),
                reverse('dashboard:submission_detail', kwargs={'pk': self.sub_assigned_to_e1.pk}),
                reverse('dashboard:editors'),
                reverse('dashboard:authors'),
                reverse('dashboard:isbn'),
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
        for hidden in ('Submit Manuscript', 'Website Settings', 'Page Contents'):
            self.assertNotIn(hidden, admin_sidebar)

        # PUBLISHER sidebar items
        self.client.force_login(self.publisher)
        pub_sidebar = self.client.get(reverse('dashboard:publisher_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'Books', 'Categories', 'Articles', 'Submissions', 'Editors', 'Authors', 'Website Settings', 'Metadata &amp; SEO'):
            self.assertIn(label, pub_sidebar)
        self.assertIn(f'href="{reverse("dashboard:articles")}"', pub_sidebar)
        self.assertNotIn('/dashboard/announcements/', pub_sidebar)
        self.assertNotIn('>Announcements<', pub_sidebar)
        others_section = pub_sidebar.split('OTHERS', 1)[1]
        for label in ('Website Settings', 'Metadata &amp; SEO'):
            self.assertIn(label, others_section)
        self.assertIn(reverse('dashboard:website_seo_settings'), pub_sidebar)
        for hidden in (
            'System Settings',
            'Activity Logs',
            'Submit Manuscript',
            'Assigned Submissions',
            'Publisher Profile',
            'Page Contents',
            'Guidelines',
            '/dashboard/publisher/',
            '/dashboard/page-contents/',
        ):
            self.assertNotIn(hidden, pub_sidebar)

        # EDITOR sidebar items
        self.client.force_login(self.editor1)
        ed_sidebar = self.client.get(reverse('dashboard:editor_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'Assigned Submissions', 'Reviews', 'Messages'):
            self.assertIn(label, ed_sidebar)
        for hidden in ('Books', 'Users', 'System Settings', 'Submit Manuscript', 'Website Settings'):
            self.assertNotIn(hidden, ed_sidebar)

        # AUTHOR sidebar items
        self.client.force_login(self.author1)
        au_sidebar = self.client.get(reverse('dashboard:author_home')).content.decode('utf-8').split('</aside>')[0]
        for label in ('Dashboard', 'My Submissions', 'Submit Manuscript', 'Messages', 'Profile'):
            self.assertIn(label, au_sidebar)
        for hidden in ('Books', 'Users', 'System Settings', 'Assigned Submissions', 'Editors', 'Website Settings'):
            self.assertNotIn(hidden, au_sidebar)

    def test_tailadmin_shell_components_and_assets_present(self):
        self.client.force_login(self.publisher)
        resp = self.client.get(reverse('dashboard:publisher_home'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('dashboard/css/style.css', html)
        self.assertIn('dashboard/js/bundle.js', html)
        self.assertIn('dashboard/vendor/sweetalert2/sweetalert2.min.css', html)
        self.assertIn('dashboard/vendor/sweetalert2/sweetalert2.all.min.js', html)
        self.assertIn('dashboard/js/swal-handlers.js', html)
        self.assertIn('dashboard/vendor/datatables/dataTables.dataTables.min.css', html)
        self.assertIn('dashboard/vendor/datatables/datatables-theme.css', html)
        self.assertIn('dashboard/vendor/datatables/jquery.min.js', html)
        self.assertIn('dashboard/vendor/datatables/dataTables.min.js', html)
        self.assertIn('dashboard/vendor/datatables/dataTables.dataTables.min.js', html)
        self.assertIn('dashboard/js/datatables-handlers.js', html)
        self.assertIn('vendor/quill/quill.snow.css', html)
        self.assertIn('vendor/quill/quill-theme.css', html)
        self.assertIn('vendor/quill/quill.js', html)
        self.assertIn('vendor/quill/quill-handlers.js', html)
        self.assertIn('data-swal-confirm="logout"', html)
        self.assertIn('aria-label="sidebar navigation"', html)
        self.assertIn('aria-label="Breadcrumb"', html)
        self.assertIn('aria-label="Toggle notifications"', html)
        self.assertIn('<main id="main-content"', html)
        self.assertIn('<footer', html)
        self.assertIn(f'href="{reverse("public:home")}"', html)
        self.assertIn('View Public Website', html)
        self.assertNotIn('View Public Catalog', html)

        for rel_path in (
            'dashboard/css/style.css',
            'dashboard/js/bundle.js',
            'dashboard/vendor/sweetalert2/sweetalert2.min.css',
            'dashboard/vendor/sweetalert2/sweetalert2.all.min.js',
            'dashboard/js/swal-handlers.js',
            'dashboard/vendor/datatables/dataTables.dataTables.min.css',
            'dashboard/vendor/datatables/datatables-theme.css',
            'dashboard/vendor/datatables/jquery.min.js',
            'dashboard/vendor/datatables/dataTables.min.js',
            'dashboard/vendor/datatables/dataTables.dataTables.min.js',
            'dashboard/js/datatables-handlers.js',
            'vendor/quill/quill.snow.css',
            'vendor/quill/quill-theme.css',
            'vendor/quill/quill.js',
            'vendor/quill/quill-handlers.js',
        ):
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


class AdminUserManagementTests(TestCase):
    """Pengujian fitur CRUD Manajemen Pengguna (Tambah, Ubah, Hapus User) untuk role Admin."""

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

        ensure_role_groups()
        self.superuser = User.objects.create_superuser(
            email='superadmin-users@iwira.test',
            password='SuperPassword123!',
            first_name='Super',
            last_name='Admin',
        )
        self.admin = create_privileged_user(
            self.superuser,
            email='admin-users@iwira.test',
            password='AdminPassword123!',
            role=User.Role.ADMIN,
            first_name='Admin',
            last_name='Biasa',
        )
        self.publisher = create_privileged_user(
            self.superuser,
            email='publisher-users@iwira.test',
            password='PublisherPassword123!',
            role=User.Role.PUBLISHER,
            first_name='Tim',
            last_name='Penerbit',
        )
        self.editor = create_privileged_user(
            self.superuser,
            email='editor-users@iwira.test',
            password='EditorPassword123!',
            role=User.Role.EDITOR,
            first_name='Andi',
            last_name='Editor',
        )
        self.author = User.objects.create_user(
            email='author-users@iwira.test',
            password='AuthorPassword123!',
            first_name='Budi',
            last_name='Penulis',
            phone='081234567890',
            is_active=True,
            email_verified=True,
        )

    def test_only_admin_with_manage_users_can_access_user_crud(self):
        urls = [
            reverse('dashboard:users'),
            reverse('dashboard:user_create'),
            reverse('dashboard:user_edit', kwargs={'pk': self.author.pk}),
        ]
        delete_url = reverse('dashboard:user_delete', kwargs={'pk': self.author.pk})

        # Unauthenticated redirected to login
        for url in urls + [delete_url]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('auth:login'), resp['Location'])

        # Non-admin roles blocked with 403
        for denied_user in (self.publisher, self.editor, self.author):
            self.client.force_login(denied_user)
            for url in urls:
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)
            self.assertEqual(self.client.post(delete_url).status_code, 403)

        # Admin without manage_users permission blocked with 403
        from django.contrib.auth.models import Group
        self.client.force_login(self.admin)
        Group.objects.get(name=User.Role.ADMIN).permissions.clear()
        self.assertEqual(self.client.get(reverse('dashboard:users')).status_code, 403)

        ensure_role_groups()
        self.client.force_login(self.admin)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_can_create_user_via_modal_and_dedicated_form(self):
        self.client.force_login(self.admin)

        # Create via modal POST on dashboard:users
        resp = self.client.post(
            reverse('dashboard:users'),
            {
                'first_name': 'Siti',
                'last_name': 'Rahma',
                'email': 'Siti.Rahma@Iwira.Test',
                'phone': '081299998888',
                'role': User.Role.EDITOR,
                'password1': 'StrongUserPass987!',
                'password2': 'StrongUserPass987!',
                'email_verified': 'on',
                'is_active': 'on',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        new_editor = User.objects.get(email='siti.rahma@iwira.test')
        self.assertEqual(new_editor.role, User.Role.EDITOR)
        self.assertFalse(new_editor.is_staff)
        self.assertFalse(new_editor.is_superuser)
        self.assertTrue(new_editor.email_verified)
        self.assertTrue(new_editor.is_active)
        self.assertTrue(new_editor.check_password('StrongUserPass987!'))
        self.assertTrue(new_editor.groups.filter(name=User.Role.EDITOR).exists())
        self.assertTrue(ActivityLog.objects.filter(action='CREATE_USER', target_label='siti.rahma@iwira.test').exists())

        # Create ADMIN user via dedicated user_create view
        resp_admin = self.client.post(
            reverse('dashboard:user_create'),
            {
                'first_name': 'Dewi',
                'last_name': '',
                'email': 'dewi.admin@iwira.test',
                'phone': '',
                'role': User.Role.ADMIN,
                'password1': 'AdminCreatePass987!',
                'password2': 'AdminCreatePass987!',
                'email_verified': 'on',
                'is_active': 'on',
            },
            follow=True,
        )
        self.assertEqual(resp_admin.status_code, 200)
        new_admin = User.objects.get(email='dewi.admin@iwira.test')
        self.assertEqual(new_admin.role, User.Role.ADMIN)
        self.assertTrue(new_admin.is_staff)
        self.assertFalse(new_admin.is_superuser)
        self.assertTrue(new_admin.groups.filter(name=User.Role.ADMIN).exists())

        # Duplicate email rejected
        dup_resp = self.client.post(
            reverse('dashboard:user_create'),
            {
                'first_name': 'Duplikat',
                'last_name': 'User',
                'email': 'SITI.RAHMA@iwira.test',
                'phone': '',
                'role': User.Role.AUTHOR,
                'password1': 'StrongUserPass987!',
                'password2': 'StrongUserPass987!',
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'Email ini sudah terdaftar')

    def test_admin_can_update_user_role_status_and_optional_password(self):
        self.client.force_login(self.admin)
        edit_url = reverse('dashboard:user_edit', kwargs={'pk': self.author.pk})

        # Update user without changing password
        resp = self.client.post(
            edit_url,
            {
                'first_name': 'Budi Updated',
                'last_name': 'Santoso',
                'email': 'budi.updated@iwira.test',
                'phone': '085566778899',
                'role': User.Role.PUBLISHER,
                'email_verified': 'on',
                'is_active': 'on',
                'new_password1': '',
                'new_password2': '',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.author.refresh_from_db()
        self.assertEqual(self.author.first_name, 'Budi Updated')
        self.assertEqual(self.author.email, 'budi.updated@iwira.test')
        self.assertEqual(self.author.role, User.Role.PUBLISHER)
        self.assertFalse(self.author.is_staff)
        self.assertTrue(self.author.groups.filter(name=User.Role.PUBLISHER).exists())
        self.assertTrue(self.author.check_password('AuthorPassword123!'))
        self.assertTrue(ActivityLog.objects.filter(action='UPDATE_USER', target_label='budi.updated@iwira.test').exists())

        # Update role to ADMIN and change password
        resp2 = self.client.post(
            edit_url,
            {
                'first_name': 'Budi Updated',
                'last_name': 'Santoso',
                'email': 'budi.updated@iwira.test',
                'phone': '085566778899',
                'role': User.Role.ADMIN,
                'email_verified': 'on',
                'is_active': '',
                'new_password1': 'NewPassword456!',
                'new_password2': 'NewPassword456!',
            },
            follow=True,
        )
        self.assertEqual(resp2.status_code, 200)
        self.author.refresh_from_db()
        self.assertEqual(self.author.role, User.Role.ADMIN)
        self.assertTrue(self.author.is_staff)
        self.assertFalse(self.author.is_active)
        self.assertTrue(self.author.check_password('NewPassword456!'))
        self.assertTrue(self.author.groups.filter(name=User.Role.ADMIN).exists())

    def test_admin_self_and_superuser_edit_guards(self):
        self.client.force_login(self.admin)

        # Non-superuser admin cannot edit superuser
        self.assertEqual(
            self.client.get(reverse('dashboard:user_edit', kwargs={'pk': self.superuser.pk})).status_code,
            403,
        )

        # Admin cannot deactivate or demote themselves
        own_edit_url = reverse('dashboard:user_edit', kwargs={'pk': self.admin.pk})
        resp = self.client.post(
            own_edit_url,
            {
                'first_name': 'Admin',
                'last_name': 'Biasa',
                'email': self.admin.email,
                'phone': '',
                'role': User.Role.AUTHOR,
                'email_verified': 'on',
                'is_active': '',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.ADMIN)
        self.assertTrue(self.admin.is_active)

    def test_admin_can_delete_user_with_safety_guards(self):
        self.client.force_login(self.admin)

        # GET not allowed
        self.assertEqual(
            self.client.get(reverse('dashboard:user_delete', kwargs={'pk': self.author.pk})).status_code,
            405,
        )

        # Cannot delete self
        self_del = self.client.post(reverse('dashboard:user_delete', kwargs={'pk': self.admin.pk}), follow=True)
        self.assertEqual(self_del.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertContains(self_del, 'tidak dapat menghapus akun Anda sendiri')

        # Non-superuser admin cannot delete superuser
        sup_del = self.client.post(reverse('dashboard:user_delete', kwargs={'pk': self.superuser.pk}), follow=True)
        self.assertEqual(sup_del.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.superuser.pk).exists())

        # Can delete regular user
        target_email = self.author.email
        ok_del = self.client.post(reverse('dashboard:user_delete', kwargs={'pk': self.author.pk}), follow=True)
        self.assertEqual(ok_del.status_code, 200)
        self.assertFalse(User.objects.filter(pk=self.author.pk).exists())
        self.assertTrue(ActivityLog.objects.filter(action='DELETE_USER', target_label=target_email).exists())

    def test_users_page_role_filter(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('dashboard:users'), {'role': User.Role.EDITOR})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, f"{reverse('dashboard:dt_users')}?role={User.Role.EDITOR}")

        dt_resp = self.client.get(
            reverse('dashboard:dt_users'),
            {'role': User.Role.EDITOR, 'draw': 1, 'start': 0, 'length': 10},
        )
        self.assertEqual(dt_resp.status_code, 200)
        payload = dt_resp.json()
        joined = ' '.join(' '.join(row) for row in payload['data'])
        self.assertIn(self.editor.email, joined)
        self.assertNotIn(self.author.email, joined)

    def test_users_and_edit_forms_include_swal_confirmations(self):
        self.client.force_login(self.admin)
        users_html = self.client.get(reverse('dashboard:users')).content.decode('utf-8')
        self.assertIn('data-swal-confirm="add"', users_html)
        self.assertIn('data-swal-confirm="logout"', users_html)

        dt_payload = self.client.get(
            reverse('dashboard:dt_users'),
            {'draw': 1, 'start': 0, 'length': 10},
        ).json()
        dt_html = ' '.join(' '.join(row) for row in dt_payload['data'])
        self.assertIn('data-swal-confirm="delete"', dt_html)
        self.assertIn('name="csrfmiddlewaretoken"', dt_html)

        edit_html = self.client.get(reverse('dashboard:user_edit', kwargs={'pk': self.author.pk})).content.decode('utf-8')
        self.assertIn('data-swal-confirm="edit"', edit_html)

    def test_admin_system_settings_persists_application_name_and_email(self):
        self.client.force_login(self.admin)
        settings_url = reverse('dashboard:settings')

        resp = self.client.post(
            settings_url,
            {
                'site_title': 'Penerbit Iwira Digital',
                'notification_email': 'penerbitiwira@gmail.com',
            },
        )
        self.assertRedirects(resp, settings_url)

        saved = SystemSettings.get_solo()
        self.assertEqual(saved.site_title, 'Penerbit Iwira Digital')
        self.assertEqual(saved.notification_email, 'penerbitiwira@gmail.com')
        self.assertEqual(SystemSettings.objects.count(), 1)
        self.assertTrue(
            ActivityLog.objects.filter(
                action='UPDATE_SETTINGS',
                target_type='SystemSettings',
                target_label='Penerbit Iwira Digital',
            ).exists()
        )

        get_resp = self.client.get(settings_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'value="Penerbit Iwira Digital"')
        self.assertContains(get_resp, 'value="penerbitiwira@gmail.com"')

    def test_admin_system_settings_rejects_invalid_input(self):
        self.client.force_login(self.admin)
        settings_url = reverse('dashboard:settings')
        SystemSettings.objects.create(
            site_title='Portal Awal',
            notification_email='awal@iwira.test',
        )

        resp = self.client.post(
            settings_url,
            {
                'site_title': '   ',
                'notification_email': 'bukan-email-valid',
            },
        )
        self.assertEqual(resp.status_code, 200)
        saved = SystemSettings.get_solo()
        self.assertEqual(saved.site_title, 'Portal Awal')
        self.assertEqual(saved.notification_email, 'awal@iwira.test')


class ServerSideDataTablesTests(TestCase):
    """Comprehensive tests for server-side DataTables endpoints across all dashboard roles."""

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

        ensure_role_groups()
        self.admin = User.objects.create_superuser(
            email='dt-admin@iwira.test',
            password='Password123!',
            first_name='Admin',
            last_name='DT',
        )
        self.publisher = create_privileged_user(
            self.admin,
            email='dt-pub@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            first_name='Pub',
            last_name='DT',
        )
        self.editor = create_privileged_user(
            self.admin,
            email='dt-ed@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            first_name='Editor',
            last_name='DT',
        )
        self.author1 = User.objects.create_user(
            email='dt-author1@iwira.test',
            password='Password123!',
            first_name='Author',
            last_name='One',
            is_active=True,
            email_verified=True,
        )
        self.author2 = User.objects.create_user(
            email='dt-author2@iwira.test',
            password='Password123!',
            first_name='Author',
            last_name='Two',
            is_active=True,
            email_verified=True,
        )

        from apps.catalog.models import Book, BookAuthor, BookCategory, Publication
        from apps.communication.models import ContactMessage
        from apps.submission.models import ManuscriptSubmission

        self.cat = BookCategory.objects.create(name='Teknologi DT', slug='teknologi-dt', is_active=True)
        for i in range(1, 15):
            b = Book.objects.create(
                title=f'Buku Server {i:02d}',
                slug=f'buku-server-{i:02d}',
                category=self.cat,
                description='Deskripsi buku server-side.',
            )
            BookAuthor.objects.create(book=b, author_name='Author One', role=BookAuthor.ROLE_PRIMARY, display_order=1)
            Publication.objects.create(
                book=b,
                isbn=f'978-602-999-{i:02d}-0',
                pages=100 + i,
                publication_year=2026,
                format='15.5 x 23 cm',
                production_status=Publication.STATUS_PUBLISHED,
            )

        self.sub_owned = ManuscriptSubmission.objects.create(
            author=self.author1,
            assigned_editor=self.editor,
            title='Naskah <script>alert("dt")</script> Assigned',
            category='Teknologi DT',
            service_package='Akademik',
            synopsis='Sinopsis',
            estimated_pages=120,
            status=ManuscriptSubmission.STATUS_ASSIGNED,
        )
        self.sub_other = ManuscriptSubmission.objects.create(
            author=self.author2,
            assigned_editor=None,
            title='Naskah Author Dua Terpisah',
            category='Teknologi DT',
            service_package='Akademik',
            synopsis='Sinopsis',
            estimated_pages=120,
            status=ManuscriptSubmission.STATUS_SUBMITTED,
        )
        ContactMessage.objects.create(
            first_name='Tamu',
            last_name='Publik',
            email='tamu@example.com',
            phone='081234567890',
            subject='Tanya ISBN',
            message='Halo redaksi',
        )

    def test_all_dashboard_pages_wire_datatable_attributes_and_guard_endpoints(self):
        all_dt_urls = [
            reverse('dashboard:dt_users'),
            reverse('dashboard:dt_activity_logs'),
            reverse('dashboard:dt_books'),
            reverse('dashboard:dt_isbn'),
            reverse('dashboard:dt_categories'),
            reverse('dashboard:dt_articles'),
            reverse('dashboard:dt_contact_messages'),
            reverse('dashboard:dt_authors'),
            reverse('dashboard:dt_editors'),
            reverse('dashboard:dt_submissions'),
            reverse('dashboard:dt_editor_submissions'),
            reverse('dashboard:dt_my_submissions'),
        ]
        # Anonymous users get redirected to login
        for url in all_dt_urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse('auth:login'), resp['Location'])

        # Author cannot access Admin, Publisher, or Editor endpoints
        self.client.force_login(self.author1)
        for forbidden in (
            'dashboard:dt_users',
            'dashboard:dt_activity_logs',
            'dashboard:dt_books',
            'dashboard:dt_submissions',
            'dashboard:dt_editors',
            'dashboard:dt_editor_submissions',
        ):
            self.assertEqual(self.client.get(reverse(forbidden)).status_code, 403)

        # Admin can access all DataTables JSON endpoints
        self.client.force_login(self.admin)
        for url in all_dt_urls:
            resp = self.client.get(url, {'draw': 3, 'start': 0, 'length': 5})
            self.assertEqual(resp.status_code, 200, f'Expected 200 for {url}')
            payload = resp.json()
            self.assertEqual(payload['draw'], 3)
            self.assertIn('recordsTotal', payload)
            self.assertIn('recordsFiltered', payload)
            self.assertLessEqual(len(payload['data']), 5)

    def test_server_side_slicing_search_sorting_and_xss_escaping(self):
        self.client.force_login(self.publisher)

        # Verify books HTML itself does not eagerly render all rows synchronously
        books_page = self.client.get(reverse('dashboard:books'))
        self.assertEqual(books_page.status_code, 200)
        self.assertContains(books_page, f'data-datatable-url="{reverse("dashboard:dt_books")}"')
        self.assertNotContains(books_page, 'Buku Server 01')

        # Server-side slicing returns only requested slice of 5 from 14 total
        page1 = self.client.get(
            reverse('dashboard:dt_books'),
            {'draw': 2, 'start': 0, 'length': 5, 'order[0][column]': 0, 'order[0][dir]': 'asc'},
        ).json()
        self.assertEqual(page1['draw'], 2)
        self.assertEqual(page1['recordsTotal'], 14)
        self.assertEqual(page1['recordsFiltered'], 14)
        self.assertEqual(len(page1['data']), 5)
        self.assertIn('Buku Server 01', page1['data'][0][0])

        # Server-side search + descending order
        searched = self.client.get(
            reverse('dashboard:dt_books'),
            {'draw': 4, 'start': 0, 'length': 10, 'search[value]': 'Server 1', 'order[0][column]': 0, 'order[0][dir]': 'desc'},
        ).json()
        self.assertEqual(searched['recordsTotal'], 14)
        self.assertEqual(searched['recordsFiltered'], 5)  # 10..14
        self.assertIn('Buku Server 14', searched['data'][0][0])

        # XSS payload escaped inside rendered DataTables row cell
        sub_json = self.client.get(reverse('dashboard:dt_submissions')).json()
        sub_html = ' '.join(' '.join(r) for r in sub_json['data'])
        self.assertNotIn('<script>alert("dt")</script>', sub_html)
        self.assertIn('&lt;script&gt;alert(&quot;dt&quot;)&lt;/script&gt;', sub_html)

    def test_editor_and_author_datatable_object_isolation(self):
        # Editor only receives assigned submissions
        self.client.force_login(self.editor)
        ed_data = self.client.get(reverse('dashboard:dt_editor_submissions')).json()
        ed_text = ' '.join(' '.join(r) for r in ed_data['data'])
        self.assertEqual(ed_data['recordsTotal'], 1)
        self.assertIn(self.sub_owned.submission_code, ed_text)
        self.assertNotIn(self.sub_other.submission_code, ed_text)

        # Author1 only receives own submissions
        self.client.force_login(self.author1)
        au_data = self.client.get(reverse('dashboard:dt_my_submissions')).json()
        au_text = ' '.join(' '.join(r) for r in au_data['data'])
        self.assertEqual(au_data['recordsTotal'], 1)
        self.assertIn(self.sub_owned.submission_code, au_text)
        self.assertNotIn(self.sub_other.submission_code, au_text)

