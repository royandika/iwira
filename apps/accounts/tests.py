import re
import tempfile
import time
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail, signing
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.accounts.emails import EMAIL_VERIFICATION_SALT, generate_email_verification_token
from apps.accounts.models import UserProfile
from apps.accounts.permissions import ensure_role_groups
from apps.accounts.services import (
    assign_user_role,
    create_privileged_user,
    set_email_verified,
)

User = get_user_model()


class CustomUserAndPermissionTests(TestCase):
    def setUp(self):
        ensure_role_groups()
        self.admin = User.objects.create_superuser(
            email='admin@iwira.test',
            password='StrongAdminPassword123!',
            first_name='Super',
            last_name='Admin',
        )
        self.author = User.objects.create_user(
            email='author@iwira.test',
            password='AuthorPassword123!',
            first_name='Budi',
            last_name='Penulis',
            phone='081234567890',
            is_active=True,
            email_verified=True,
        )

    def test_user_creation_and_profile_autocreated(self):
        unverified_author = User.objects.create_user(
            email='baru@iwira.test',
            password='AuthorPassword123!',
            first_name='Baru',
            last_name='Penulis',
        )
        self.assertEqual(unverified_author.role, User.Role.AUTHOR)
        self.assertFalse(unverified_author.email_verified)
        self.assertFalse(unverified_author.is_staff)
        self.assertFalse(unverified_author.is_superuser)
        self.assertTrue(UserProfile.objects.filter(user=unverified_author).exists())

        self.assertEqual(self.admin.role, User.Role.ADMIN)
        self.assertTrue(self.admin.email_verified)
        self.assertTrue(self.admin.is_staff)
        self.assertTrue(self.admin.is_superuser)

    def test_password_is_hashed_not_plaintext(self):
        raw_pw = 'AuthorPassword123!'
        self.author.refresh_from_db()
        self.assertNotEqual(self.author.password, raw_pw)
        self.assertTrue(self.author.password.startswith('pbkdf2_'))
        self.assertTrue(self.author.check_password(raw_pw))

    def test_role_assignment_and_group_permissions(self):
        publisher = create_privileged_user(
            self.admin,
            email='penerbit@iwira.test',
            password='PublisherPassword123!',
            role=User.Role.PUBLISHER,
            first_name='Tim',
            last_name='Penerbit',
        )
        self.assertEqual(publisher.role, User.Role.PUBLISHER)
        self.assertTrue(publisher.groups.filter(name=User.Role.PUBLISHER).exists())
        self.assertTrue(publisher.has_perm('accounts.manage_publisher_data'))
        self.assertTrue(publisher.has_perm('accounts.assign_editors'))
        self.assertFalse(publisher.has_perm('accounts.manage_users'))

        editor = User.objects.create_user(
            email='editor@iwira.test',
            password='EditorPassword123!',
            first_name='Andi',
            last_name='Editor',
        )
        assign_user_role(self.admin, editor, User.Role.EDITOR)
        editor = User.objects.get(pk=editor.pk)
        self.assertEqual(editor.role, User.Role.EDITOR)
        self.assertTrue(editor.groups.filter(name=User.Role.EDITOR).exists())
        self.assertTrue(editor.has_perm('accounts.review_submissions'))
        self.assertFalse(editor.has_perm('accounts.assign_editors'))

        for role_value, _ in User.Role.choices:
            self.assertTrue(Group.objects.filter(name=role_value).exists())

    def test_dashboard_permission_enforcement(self):
        publisher = create_privileged_user(
            self.admin,
            email='pub2@iwira.test',
            password='PublisherPassword123!',
            role=User.Role.PUBLISHER,
        )

        self.client.force_login(self.author)
        self.assertEqual(self.client.get(reverse('dashboard:users')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:books')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:settings')).status_code, 403)

        self.client.force_login(publisher)
        self.assertEqual(self.client.get(reverse('dashboard:books')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:users')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:settings')).status_code, 403)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('dashboard:users')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:books')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:settings')).status_code, 200)

    def test_regular_user_cannot_change_own_role_or_verification(self):
        self.client.force_login(self.author)
        resp = self.client.post(
            reverse('dashboard:profile'),
            {
                'first_name': 'Budi Updated',
                'last_name': 'Penulis',
                'email': 'hijack@iwira.test',
                'phone': '0899999999',
                'front_title': '',
                'back_title': '',
                'last_education': UserProfile.EducationLevel.S1,
                'affiliation': 'Universitas Iwira',
                'expertise': 'Informatika',
                'orcid_id': '',
                'homepage_url': '',
                'bio': 'Bio baru',
                'address': 'Pontianak',
                'role': User.Role.ADMIN,
                'email_verified': True,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        self.assertRedirects(resp, reverse('dashboard:profile'), fetch_redirect_response=False)
        self.author.refresh_from_db()
        self.assertEqual(self.author.first_name, 'Budi Updated')
        self.assertNotEqual(self.author.email, 'hijack@iwira.test')
        self.assertEqual(self.author.role, User.Role.AUTHOR)
        self.assertTrue(self.author.email_verified)
        self.assertFalse(self.author.is_staff)
        self.assertFalse(self.author.is_superuser)

        with self.assertRaises(PermissionDenied):
            assign_user_role(self.author, self.author, User.Role.ADMIN)

        with self.assertRaises(PermissionDenied):
            set_email_verified(self.author, self.author, False)

        with self.assertRaises(PermissionDenied):
            create_privileged_user(
                self.author,
                email='rogue@iwira.test',
                password='Password123!',
                role=User.Role.PUBLISHER,
            )


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        ensure_role_groups()
        self.admin = User.objects.create_superuser(
            email='admin-auth@iwira.test',
            password='StrongAdminPassword123!',
            first_name='Admin',
            last_name='Iwira',
        )
        self.publisher = create_privileged_user(
            self.admin,
            email='publisher-auth@iwira.test',
            password='PublisherPassword123!',
            role=User.Role.PUBLISHER,
            first_name='Penerbit',
            last_name='Iwira',
        )
        self.editor = create_privileged_user(
            self.admin,
            email='editor-auth@iwira.test',
            password='EditorPassword123!',
            role=User.Role.EDITOR,
            first_name='Editor',
            last_name='Iwira',
        )
        self.author = User.objects.create_user(
            email='author-auth@iwira.test',
            password='AuthorPassword123!',
            first_name='Author',
            last_name='Iwira',
            phone='08123456789',
            is_active=True,
            email_verified=True,
        )

    def _register_author(self, email='penulis.baru@iwira.test'):
        return self.client.post(
            reverse('auth:register'),
            {
                'first_name': 'Siti',
                'last_name': 'Aminah',
                'email': email,
                'phone': '081111111111',
                'password1': 'SafePassword987!',
                'password2': 'SafePassword987!',
                'agree_terms': True,
                'role': User.Role.ADMIN,
                'email_verified': True,
                'is_active': True,
            },
        )

    def test_author_signup_requires_terms_and_creates_inactive_unverified_user(self):
        bad_resp = self.client.post(
            reverse('auth:register'),
            {
                'first_name': 'Siti',
                'last_name': 'Aminah',
                'email': 'noterms@iwira.test',
                'phone': '081111111111',
                'password1': 'SafePassword987!',
                'password2': 'SafePassword987!',
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertFalse(User.objects.filter(email='noterms@iwira.test').exists())

        resp = self._register_author()
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Verifikasi Email Anda')
        user = User.objects.get(email='penulis.baru@iwira.test')
        self.assertEqual(user.role, User.Role.AUTHOR)
        self.assertFalse(user.is_active)
        self.assertFalse(user.email_verified)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertNotIn('_auth_user_id', self.client.session)

        # Verify email was sent with both text and HTML alternatives
        self.assertEqual(len(mail.outbox), 1)
        email_msg = mail.outbox[0]
        self.assertEqual(email_msg.to, ['penulis.baru@iwira.test'])
        self.assertTrue(len(email_msg.alternatives) == 1)
        self.assertEqual(email_msg.alternatives[0][1], 'text/html')
        self.assertIn('/auth/verify-email/', email_msg.body)

    def test_unverified_or_inactive_user_cannot_login(self):
        self._register_author('belumverif@iwira.test')
        resp = self.client.post(
            reverse('auth:login'),
            {'username': 'belumverif@iwira.test', 'password': 'SafePassword987!'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Email Anda belum diverifikasi')
        self.assertNotIn('_auth_user_id', self.client.session)

        # Active flag True but email_verified=False must also be rejected
        unverified_active = User.objects.create_user(
            email='activeunverified@iwira.test',
            password='SafePassword987!',
            first_name='Test',
            last_name='User',
            is_active=True,
            email_verified=False,
        )
        resp2 = self.client.post(
            reverse('auth:login'),
            {'username': unverified_active.email, 'password': 'SafePassword987!'},
        )
        self.assertEqual(resp2.status_code, 200)
        self.assertContains(resp2, 'Email Anda belum diverifikasi')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_email_verification_activates_user_and_allows_login(self):
        self._register_author('verif.ok@iwira.test')
        body = mail.outbox[0].body
        match = re.search(r'/auth/verify-email/([^/\s]+)/', body)
        self.assertIsNotNone(match)
        token = match.group(1)

        verify_resp = self.client.get(reverse('auth:verify_email', kwargs={'token': token}))
        self.assertEqual(verify_resp.status_code, 200)
        self.assertContains(verify_resp, 'Email Berhasil Diverifikasi')

        user = User.objects.get(email='verif.ok@iwira.test')
        self.assertTrue(user.is_active)
        self.assertTrue(user.email_verified)

        login_resp = self.client.post(
            reverse('auth:login'),
            {'username': 'verif.ok@iwira.test', 'password': 'SafePassword987!'},
        )
        self.assertRedirects(login_resp, reverse('dashboard:author_home'), fetch_redirect_response=False)

    def test_expired_verification_token_rejected(self):
        user = User.objects.create_user(
            email='expired@iwira.test',
            password='SafePassword987!',
            first_name='Exp',
            last_name='User',
            is_active=False,
            email_verified=False,
        )
        token = generate_email_verification_token(user)
        time.sleep(1.1)
        with override_settings(EMAIL_VERIFICATION_MAX_AGE=0):
            resp = self.client.get(reverse('auth:verify_email', kwargs={'token': token}))
        self.assertEqual(resp.status_code, 400)
        self.assertContains(resp, 'Tautan Verifikasi Kedaluwarsa', status_code=400)
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertFalse(user.email_verified)

    def test_invalid_verification_token_rejected(self):
        resp = self.client.get(reverse('auth:verify_email', kwargs={'token': 'invalid-tampered-token'}))
        self.assertEqual(resp.status_code, 400)
        self.assertContains(resp, 'Tautan Verifikasi Tidak Valid', status_code=400)

        tampered = signing.dumps({'uid': self.author.pk, 'email': 'wrong@iwira.test'}, salt=EMAIL_VERIFICATION_SALT)
        resp2 = self.client.get(reverse('auth:verify_email', kwargs={'token': tampered}))
        self.assertEqual(resp2.status_code, 400)

    def test_role_based_login_redirect_and_logout(self):
        cases = [
            (self.admin.email, 'StrongAdminPassword123!', reverse('dashboard:admin_home')),
            (self.publisher.email, 'PublisherPassword123!', reverse('dashboard:publisher_home')),
            (self.editor.email, 'EditorPassword123!', reverse('dashboard:editor_home')),
            (self.author.email, 'AuthorPassword123!', reverse('dashboard:author_home')),
        ]
        for email, password, expected_url in cases:
            self.client.logout()
            resp = self.client.post(
                reverse('auth:login'),
                {'username': email, 'password': password},
            )
            self.assertRedirects(resp, expected_url, fetch_redirect_response=False)
            dash_resp = self.client.get(expected_url)
            self.assertEqual(dash_resp.status_code, 200)

        # Logout clears session, redirects to login page, and displays SweetAlert2 logout notice
        out_resp = self.client.post(reverse('auth:logout'))
        self.assertRedirects(out_resp, reverse('auth:login'), fetch_redirect_response=False)
        self.assertNotIn('_auth_user_id', self.client.session)
        login_after_logout = self.client.get(reverse('auth:login'))
        self.assertEqual(login_after_logout.status_code, 200)
        login_html = login_after_logout.content.decode('utf-8')
        self.assertIn('data-swal-flash="true"', login_html)
        self.assertIn('Anda telah logout!', login_html)
        self.assertIn('sweetalert2.all.min.js', login_html)

    def test_role_dashboard_isolation(self):
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(reverse('dashboard:author_home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('dashboard:editor_home')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:publisher_home')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:admin_home')).status_code, 403)

    def test_forgot_and_reset_password_flow(self):
        mail.outbox.clear()
        reset_resp = self.client.post(
            reverse('auth:password_reset'),
            {'email': self.author.email},
        )
        self.assertRedirects(reset_resp, reverse('auth:password_reset_done'), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)

        body = mail.outbox[0].body
        match = re.search(r'(/auth/reset/[^/\s]+/[^/\s]+/)', body)
        self.assertIsNotNone(match)
        confirm_url = match.group(1)

        # GET confirm URL redirects to set-password session url
        get_confirm = self.client.get(confirm_url, follow=True)
        self.assertEqual(get_confirm.status_code, 200)

        post_confirm = self.client.post(
            get_confirm.request['PATH_INFO'],
            {
                'new_password1': 'BrandNewPass2026!',
                'new_password2': 'BrandNewPass2026!',
            },
        )
        self.assertRedirects(post_confirm, reverse('auth:password_reset_complete'), fetch_redirect_response=False)

        # Login with new password succeeds
        login_resp = self.client.post(
            reverse('auth:login'),
            {'username': self.author.email, 'password': 'BrandNewPass2026!'},
        )
        self.assertRedirects(login_resp, reverse('dashboard:author_home'), fetch_redirect_response=False)

    def test_change_password_flow(self):
        self.client.force_login(self.author)
        resp = self.client.post(
            reverse('auth:password_change'),
            {
                'old_password': 'AuthorPassword123!',
                'new_password1': 'ChangedPass2026!',
                'new_password2': 'ChangedPass2026!',
            },
        )
        self.assertRedirects(resp, reverse('auth:password_change_done'), fetch_redirect_response=False)
        self.author.refresh_from_db()
        self.assertTrue(self.author.check_password('ChangedPass2026!'))

    def test_django_admin_user_add_and_change_no_integrity_error(self):
        """Adding and editing a User via /admin/accounts/user/ must not raise IntegrityError on UserProfile."""
        self.client.force_login(self.admin)
        add_url = reverse('admin:accounts_user_add')
        add_get = self.client.get(add_url)
        self.assertEqual(add_get.status_code, 200)

        add_post = self.client.post(
            add_url,
            {
                'email': 'admin-added@iwira.test',
                'first_name': 'Admin',
                'last_name': 'Added',
                'role': User.Role.EDITOR,
                'password1': 'StrongAdminPass2026!',
                'password2': 'StrongAdminPass2026!',
            },
            follow=True,
        )
        self.assertEqual(add_post.status_code, 200)
        created = User.objects.get(email='admin-added@iwira.test')
        self.assertTrue(UserProfile.objects.filter(user=created).exists())

        change_url = reverse('admin:accounts_user_change', args=[created.pk])
        change_post = self.client.post(
            change_url,
            {
                'email': 'admin-added@iwira.test',
                'first_name': 'Admin',
                'last_name': 'Updated',
                'username': '',
                'phone': '08123456789',
                'role': User.Role.PUBLISHER,
                'is_active': 'on',
                'date_joined_0': created.date_joined.strftime('%Y-%m-%d'),
                'date_joined_1': created.date_joined.strftime('%H:%M:%S'),
                'profile-TOTAL_FORMS': '1',
                'profile-INITIAL_FORMS': '1',
                'profile-MIN_NUM_FORMS': '0',
                'profile-MAX_NUM_FORMS': '1',
                'profile-0-id': str(created.profile.pk),
                'profile-0-user': str(created.pk),
                'profile-0-affiliation': 'Penerbit Iwira',
                'profile-0-expertise': 'Penerbitan Buku',
                'profile-0-bio': '',
                'profile-0-orcid_id': '',
                'profile-0-address': '',
            },
            follow=True,
        )
        self.assertEqual(change_post.status_code, 200)
        created.refresh_from_db()
        self.assertEqual(created.last_name, 'Updated')
        self.assertEqual(created.profile.affiliation, 'Penerbit Iwira')


class AvatarDefaultAndUploadTests(TestCase):
    """Ensure every account without a custom photo renders the general default avatar."""

    def setUp(self):
        self._tmp_dir = tempfile.TemporaryDirectory()
        self._override = override_settings(MEDIA_ROOT=Path(self._tmp_dir.name))
        self._override.enable()
        self.addCleanup(self._override.disable)
        self.addCleanup(self._tmp_dir.cleanup)

        ensure_role_groups()
        self.author = User.objects.create_user(
            email='avatar-author@iwira.test',
            password='Password123!',
            first_name='Sari',
            last_name='Author',
            is_active=True,
            email_verified=True,
        )
        self.editor = User.objects.create_user(
            email='avatar-editor@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            first_name='Dian',
            last_name='Editor',
            is_active=True,
            email_verified=True,
        )

    @staticmethod
    def _dummy_png(name='custom_avatar.png'):
        buf = BytesIO()
        Image.new('RGB', (16, 16), color=(37, 99, 235)).save(buf, format='PNG')
        return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')

    def test_default_avatar_shown_in_header_and_profile_when_unset(self):
        expected_suffix = '/static/dashboard/images/user/default-avatar.svg'
        self.assertTrue(self.author.avatar_url.endswith(expected_suffix))
        self.assertTrue(self.editor.avatar_url.endswith(expected_suffix))

        for user in (self.author, self.editor):
            self.client.force_login(user)
            resp = self.client.get(reverse('dashboard:profile'))
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode('utf-8')
            self.assertEqual(html.count(expected_suffix), 2)
            self.assertNotIn('owner.png', html)

    def test_uploading_and_clearing_custom_avatar_switches_avatar_url(self):
        self.client.force_login(self.author)
        base_payload = {
            'first_name': 'Sari',
            'last_name': 'Author',
            'phone': '081234567890',
            'front_title': '',
            'back_title': '',
            'last_education': UserProfile.EducationLevel.S1,
            'affiliation': '',
            'expertise': 'Sastra Indonesia',
            'orcid_id': '',
            'homepage_url': '',
            'bio': '',
            'address': 'Jl. Pendidikan No. 1, Pontianak',
        }
        upload_resp = self.client.post(
            reverse('dashboard:profile'),
            {
                **base_payload,
                'avatar': self._dummy_png(),
            },
            follow=True,
        )
        self.assertEqual(upload_resp.status_code, 200)
        self.author.refresh_from_db()
        self.assertTrue(bool(self.author.avatar))
        self.assertIn('/avatars/', self.author.avatar_url)
        html = upload_resp.content.decode('utf-8')
        self.assertIn(self.author.avatar_url, html)
        self.assertNotIn('default-avatar.svg', html)

        clear_resp = self.client.post(
            reverse('dashboard:profile'),
            {
                **base_payload,
                'avatar-clear': 'on',
            },
            follow=True,
        )
        self.assertEqual(clear_resp.status_code, 200)
        self.author.refresh_from_db()
        self.assertFalse(bool(self.author.avatar))
        self.assertTrue(self.author.avatar_url.endswith('default-avatar.svg'))


class AuthorProfileCompletenessTests(TestCase):
    """Verify full Author profile schema, education choices, default affiliation, and dashboard UI."""

    def setUp(self):
        ensure_role_groups()
        self.publisher = create_privileged_user(
            User.objects.create_superuser('admin-prof@iwira.test', 'StrongAdmin123!', first_name='Adm', last_name='Min'),
            email='pub-prof@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            first_name='Tim',
            last_name='Penerbit',
        )
        self.author = User.objects.create_user(
            email='author-prof@iwira.test',
            password='Password123!',
            first_name='Rina',
            last_name='',
            phone='',
            is_active=True,
            email_verified=True,
        )

    def test_education_choices_and_default_affiliation_mandiri(self):
        expected_labels = [
            'Tidak Sekolah', 'SD', 'SMP', 'SMA', 'D1', 'D3', 'D4', 'S1', 'S2', 'S3'
        ]
        self.assertEqual([lbl for _, lbl in UserProfile.EducationLevel.choices], expected_labels)
        profile = self.author.profile
        self.assertEqual(profile.affiliation, 'mandiri')
        self.assertFalse(profile.is_complete)

    def test_author_profile_requires_mandatory_fields_and_defaults_empty_affiliation(self):
        self.client.force_login(self.author)

        # Missing required fields (last_education, expertise, phone, address) should fail validation
        bad_resp = self.client.post(
            reverse('dashboard:profile'),
            {
                'first_name': 'Rina',
                'last_name': '',
                'front_title': '',
                'back_title': '',
                'last_education': '',
                'affiliation': '',
                'expertise': '',
                'orcid_id': '',
                'phone': '',
                'homepage_url': '',
                'address': '',
                'bio': '',
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertTrue(bad_resp.context['user_form'].errors)
        self.assertTrue(bad_resp.context['profile_form'].errors)
        self.assertFalse(self.author.profile.is_complete)

        # Valid complete submission with optional fields omitted and empty affiliation -> 'mandiri'
        ok_resp = self.client.post(
            reverse('dashboard:profile'),
            {
                'first_name': 'Rina',
                'last_name': '',
                'front_title': 'Dr.',
                'back_title': 'M.Pd.',
                'last_education': UserProfile.EducationLevel.S3,
                'affiliation': '',
                'expertise': 'Kurikulum & Literasi',
                'orcid_id': '0000-0001-2345-6789',
                'phone': '081298765432',
                'homepage_url': 'https://rina.example.id',
                'address': 'Jl. Ahmad Yani No. 10, Pontianak',
                'bio': '',
            },
            follow=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.author.refresh_from_db()
        profile = self.author.profile
        profile.refresh_from_db()
        self.assertEqual(profile.affiliation, 'mandiri')
        self.assertEqual(profile.last_education, UserProfile.EducationLevel.S3)
        self.assertEqual(profile.front_title, 'Dr.')
        self.assertEqual(profile.back_title, 'M.Pd.')
        self.assertEqual(profile.homepage_url, 'https://rina.example.id')
        self.assertEqual(self.author.display_name_with_titles, 'Dr. Rina, M.Pd.')
        self.assertTrue(profile.is_complete)

        # Author home reflects complete profile badge & dt_authors shows live author data
        home_html = self.client.get(reverse('dashboard:author_home')).content.decode('utf-8')
        self.assertIn('Profile Complete', home_html)
        self.assertNotIn('Data Profil Author Belum Lengkap', home_html)

        self.client.force_login(self.publisher)
        dt_payload = self.client.get(reverse('dashboard:dt_authors'), {'draw': 1, 'start': 0, 'length': 10}).json()
        self.assertEqual(dt_payload['recordsTotal'], 1)
        row_joined = ' '.join(dt_payload['data'][0])
        self.assertIn('Dr. Rina, M.Pd.', row_joined)
        self.assertIn('mandiri', row_joined)
        self.assertIn('S3', row_joined)
        self.assertIn('Kurikulum &amp; Literasi', row_joined)
