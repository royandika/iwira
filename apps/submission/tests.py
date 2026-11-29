import tempfile
import zipfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.submission.models import (
    EditorAssignment,
    EditorialReview,
    ManuscriptSubmission,
    ManuscriptVersion,
    SubmissionHistory,
)
from apps.submission.validators import DOC_OLE_MAGIC, MAX_MANUSCRIPT_SIZE_BYTES, validate_manuscript_file
from apps.submission.workflow import (
    InvalidStatusTransition,
    assign_editor_to_submission,
    transition_status,
)

User = get_user_model()


def make_pdf_file(name='manuscript.pdf', content=b'%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF\n'):
    return SimpleUploadedFile(name, content, content_type='application/pdf')


def make_doc_file(name='manuscript.doc', payload=b'IWIRA DOC PAYLOAD'):
    return SimpleUploadedFile(name, DOC_OLE_MAGIC + payload, content_type='application/msword')


def make_docx_file(name='manuscript.docx', doc_text='Isi naskah IWIRA'):
    buf = BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"></Types>')
        zf.writestr('word/document.xml', f'<w:document>{doc_text}</w:document>')
    return SimpleUploadedFile(
        name,
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    )


class BookSubmissionWorkflowTests(TestCase):
    """Comprehensive tests for OJS-inspired manuscript submission, versioning, RBAC, and private storage."""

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
            email='pub-sub@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            is_active=True,
            email_verified=True,
            first_name='Sinta',
            last_name='Penerbit',
        )
        self.editor1 = User.objects.create_user(
            email='editor1-sub@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Andi',
            last_name='Editor',
        )
        self.editor2 = User.objects.create_user(
            email='editor2-sub@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Rina',
            last_name='Editor',
        )
        self.author1 = User.objects.create_user(
            email='author1-sub@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Budi',
            last_name='Penulis',
        )
        self.author2 = User.objects.create_user(
            email='author2-sub@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Citra',
            last_name='Penulis',
        )

    def _base_payload(self, title='Buku Metodologi Riset'):
        return {
            'title': title,
            'subtitle': 'Edisi Pertama',
            'category': 'Sains & Teknologi',
            'keywords': 'metodologi, riset, buku ajar',
            'service_package': 'Akademik & Buku Ajar',
            'estimated_pages': 200,
            'synopsis': 'Ringkasan lengkap isi buku metodologi penelitian kuantitatif dan kualitatif.',
        }

    def test_author_draft_create_edit_and_submit_flow(self):
        self.client.force_login(self.author1)

        # Save draft without manuscript file first
        res_draft = self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Draft Awal'), 'action': 'save_draft'},
            follow=True,
        )
        self.assertEqual(res_draft.status_code, 200)
        sub = ManuscriptSubmission.objects.get(title='Naskah Draft Awal')
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_DRAFT)
        self.assertTrue(sub.submission_code.startswith('IWR-'))
        self.assertIsNone(sub.submitted_at)
        self.assertEqual(sub.versions.count(), 0)

        # Cannot submit without file
        res_no_file = self.client.post(
            reverse('dashboard:my_submission_edit', kwargs={'pk': sub.pk}),
            {**self._base_payload('Naskah Draft Awal'), 'action': 'submit'},
        )
        self.assertEqual(res_no_file.status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_DRAFT)

        # Edit draft + upload PDF + submit
        res_submit = self.client.post(
            reverse('dashboard:my_submission_edit', kwargs={'pk': sub.pk}),
            {
                **self._base_payload('Naskah Final Siap Telaah'),
                'manuscript_file': make_pdf_file('draft_final.pdf'),
                'author_note': 'Naskah lengkap Bab 1-8.',
                'action': 'submit',
            },
            follow=True,
        )
        self.assertEqual(res_submit.status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.title, 'Naskah Final Siap Telaah')
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_SUBMITTED)
        self.assertIsNotNone(sub.submitted_at)
        self.assertEqual(sub.versions.count(), 1)
        self.assertEqual(
            list(sub.history.order_by('created_at', 'id').values_list('new_status', flat=True)),
            [ManuscriptSubmission.STATUS_DRAFT, ManuscriptSubmission.STATUS_SUBMITTED],
        )

        # After SUBMITTED, author cannot re-open draft edit route
        res_edit_after = self.client.get(reverse('dashboard:my_submission_edit', kwargs={'pk': sub.pk}))
        self.assertEqual(res_edit_after.status_code, 403)

    def test_file_validation_rules(self):
        # Unsupported extension
        with self.assertRaises(ValidationError):
            validate_manuscript_file(SimpleUploadedFile('malware.exe', b'MZ\x90\x00'))

        # Empty file
        with self.assertRaises(ValidationError):
            validate_manuscript_file(SimpleUploadedFile('empty.pdf', b''))

        # Spoofed PDF content
        with self.assertRaises(ValidationError):
            validate_manuscript_file(SimpleUploadedFile('fake.pdf', b'plain text masquerading as pdf'))

        # Spoofed DOCX content
        with self.assertRaises(ValidationError):
            validate_manuscript_file(SimpleUploadedFile('fake.docx', b'not a zip archive'))

        # ZIP without [Content_Types].xml
        bad_zip = BytesIO()
        with zipfile.ZipFile(bad_zip, 'w') as zf:
            zf.writestr('readme.txt', 'hello')
        with self.assertRaises(ValidationError):
            validate_manuscript_file(SimpleUploadedFile('bad.docx', bad_zip.getvalue()))

        # Oversized file (>15MB)
        oversized = SimpleUploadedFile('huge.pdf', b'%PDF-1.4\n')
        oversized.size = MAX_MANUSCRIPT_SIZE_BYTES + 1
        with self.assertRaises(ValidationError):
            validate_manuscript_file(oversized)

        # Valid formats accepted
        validate_manuscript_file(make_pdf_file())
        validate_manuscript_file(make_doc_file())
        validate_manuscript_file(make_docx_file())

    def test_private_storage_and_protected_download_permissions(self):
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {
                **self._base_payload('Naskah Rahasia Penulis'),
                'manuscript_file': make_pdf_file('secret_book.pdf', b'%PDF-1.4\n%SECRET-CONTENT%\n%%EOF\n'),
                'action': 'submit',
            },
            follow=True,
        )
        sub = ManuscriptSubmission.objects.get(title='Naskah Rahasia Penulis')
        version = sub.versions.first()

        # Stored inside PRIVATE_MEDIA_ROOT, NOT MEDIA_ROOT, and .url blocked
        stored_path = Path(self._tmp_private) / version.file.name
        self.assertTrue(stored_path.is_file())
        self.assertFalse((Path(self._tmp_public) / version.file.name).exists())
        with self.assertRaises(ValueError):
            _ = version.file.url

        # Public /media/... path cannot serve the private manuscript
        self.client.logout()
        self.assertEqual(self.client.get(f'/media/{version.file.name}').status_code, 404)

        download_url = reverse('dashboard:download_manuscript', kwargs={'version_id': version.pk})

        # Anonymous redirected to login
        self.assertEqual(self.client.get(download_url).status_code, 302)

        # Other author denied (403)
        self.client.force_login(self.author2)
        self.assertEqual(self.client.get(download_url).status_code, 403)

        # Unassigned editor denied (403)
        self.client.force_login(self.editor2)
        self.assertEqual(self.client.get(download_url).status_code, 403)

        # Assign editor1 -> editor1, author1, and publisher all allowed (200)
        assign_editor_to_submission(sub, self.editor1, self.publisher)
        for allowed_user in (self.author1, self.editor1, self.publisher):
            self.client.force_login(allowed_user)
            resp = self.client.get(download_url)
            self.assertEqual(resp.status_code, 200)
            body = b''.join(resp.streaming_content)
            self.assertIn(b'%SECRET-CONTENT%', body)
            self.assertIn('attachment;', resp['Content-Disposition'])

    def test_multi_version_revisions_preserve_all_prior_files(self):
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {
                **self._base_payload('Naskah Multi Revisi'),
                'manuscript_file': make_pdf_file('v1_initial.pdf', b'%PDF-1.4\nV1-BODY\n%%EOF\n'),
                'author_note': 'Versi pertama PDF.',
                'action': 'submit',
            },
        )
        sub = ManuscriptSubmission.objects.get(title='Naskah Multi Revisi')
        assign_editor_to_submission(sub, self.editor1, self.publisher)

        # Editor asks for revision round 1
        self.client.force_login(self.editor1)
        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_MINOR,
                'review_note': 'Lengkapi daftar pustaka.',
                'internal_note': '',
            },
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_REVISION_REQUIRED)

        # Author uploads v2 (.docx) -> RESUBMITTED
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:my_submission_revision', kwargs={'pk': sub.pk}),
            {'manuscript_file': make_docx_file('v2_revised.docx', 'V2-DOCX-BODY'), 'author_note': 'Daftar pustaka diperbarui.'},
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_RESUBMITTED)

        # Editor asks for revision round 2 (RESUBMITTED -> IN_REVIEW -> REVISION_REQUIRED)
        self.client.force_login(self.editor1)
        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_MAJOR,
                'review_note': 'Rapikan Bab 4.',
                'internal_note': '',
            },
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_REVISION_REQUIRED)

        # Author uploads v3 (.doc) -> RESUBMITTED
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:my_submission_revision', kwargs={'pk': sub.pk}),
            {'manuscript_file': make_doc_file('v3_final.doc', b'V3-DOC-BODY'), 'author_note': 'Bab 4 sudah dirapikan.'},
        )

        versions = list(sub.versions.order_by('version_number'))
        self.assertEqual([v.version_number for v in versions], [1, 2, 3])
        for v in versions:
            self.assertTrue((Path(self._tmp_private) / v.file.name).is_file())
        self.assertIn(b'V1-BODY', (Path(self._tmp_private) / versions[0].file.name).read_bytes())

    def test_publisher_screening_approval_and_rejection_with_reason(self):
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Uji Screening'), 'manuscript_file': make_pdf_file(), 'action': 'submit'},
        )
        sub = ManuscriptSubmission.objects.get(title='Naskah Uji Screening')

        self.client.force_login(self.publisher)
        detail_url = reverse('dashboard:submission_detail', kwargs={'pk': sub.pk})

        # Approve screening completeness keeps SUBMITTED & logs history note
        self.client.post(detail_url, {'action_type': 'screening', 'action': 'approve_screening', 'note': 'Dokumen lengkap.'})
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_SUBMITTED)
        self.assertTrue(SubmissionHistory.objects.filter(submission=sub, notes='Dokumen lengkap.').exists())

        # Reject without reason must be blocked
        self.client.post(detail_url, {'action_type': 'screening', 'action': 'reject', 'note': ''})
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_SUBMITTED)

        # Reject with explicit reason succeeds (SUBMITTED -> REJECTED)
        self.client.post(detail_url, {
            'action_type': 'screening',
            'action': 'reject',
            'note': 'Ruang lingkup topik belum sesuai dengan lini terbit IWIRA.',
        })
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_REJECTED)
        self.assertIn('Ruang lingkup topik', sub.rejection_reason)

    def test_editor_assignment_accept_decline_and_reassignment_history(self):
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Uji Assignment'), 'manuscript_file': make_pdf_file(), 'action': 'submit'},
        )
        sub = ManuscriptSubmission.objects.get(title='Naskah Uji Assignment')
        pub_detail = reverse('dashboard:submission_detail', kwargs={'pk': sub.pk})
        ed_detail = reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk})

        # Publisher assigns editor1 -> editor1 declines with reason (returns to SUBMITTED unassigned)
        self.client.force_login(self.publisher)
        self.client.post(pub_detail, {'action_type': 'assign_editor', 'assigned_editor': self.editor1.pk, 'assignment_note': 'Mohon tinjau.'})
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_ASSIGNED)

        self.client.force_login(self.editor1)
        self.client.post(ed_detail, {
            'action_type': 'assignment_response',
            'decision': 'decline',
            'response_note': 'Bentrok jadwal penelitian.',
        })
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_SUBMITTED)
        self.assertIsNone(sub.assigned_editor)

        # Publisher assigns editor2 -> then reassigns to editor1 (editor2 becomes REPLACED)
        self.client.force_login(self.publisher)
        self.client.post(pub_detail, {'action_type': 'assign_editor', 'assigned_editor': self.editor2.pk, 'assignment_note': 'Coba editor 2.'})
        self.client.post(pub_detail, {'action_type': 'assign_editor', 'assigned_editor': self.editor1.pk, 'assignment_note': 'Alihkan kembali ke editor 1.'})

        # Editor1 accepts assignment -> IN_REVIEW
        self.client.force_login(self.editor1)
        self.client.post(ed_detail, {'action_type': 'assignment_response', 'decision': 'accept', 'response_note': 'Siap menelaah.'})
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_IN_REVIEW)

        statuses = list(sub.assignments.order_by('assigned_at', 'id').values_list('status', flat=True))
        self.assertEqual(
            statuses,
            [EditorAssignment.STATUS_DECLINED, EditorAssignment.STATUS_REPLACED, EditorAssignment.STATUS_ACCEPTED],
        )

    def test_internal_review_notes_hidden_from_author_but_visible_to_editorial_team(self):
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Catatan Terpisah'), 'manuscript_file': make_pdf_file(), 'action': 'submit'},
        )
        sub = ManuscriptSubmission.objects.get(title='Naskah Catatan Terpisah')
        assign_editor_to_submission(sub, self.editor1, self.publisher)

        self.client.force_login(self.editor1)
        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_ACCEPT,
                'review_note': 'PUBLIC_NOTE_UNTUK_PENULIS: Naskah layak lanjut.',
                'internal_note': 'SECRET_INTERNAL_NOTE_REDAKSI: Periksa indeks biaya cetak.',
            },
        )

        # Author MUST see review_note and MUST NOT see internal_note
        self.client.force_login(self.author1)
        author_html = self.client.get(reverse('dashboard:my_submission_detail', kwargs={'pk': sub.pk})).content.decode('utf-8')
        self.assertIn('PUBLIC_NOTE_UNTUK_PENULIS', author_html)
        self.assertNotIn('SECRET_INTERNAL_NOTE_REDAKSI', author_html)

        # Publisher & assigned Editor MUST see both
        for role_user, url_name in (
            (self.publisher, 'dashboard:submission_detail'),
            (self.editor1, 'dashboard:editor_submission_detail'),
        ):
            self.client.force_login(role_user)
            html = self.client.get(reverse(url_name, kwargs={'pk': sub.pk})).content.decode('utf-8')
            self.assertIn('PUBLIC_NOTE_UNTUK_PENULIS', html)
            self.assertIn('SECRET_INTERNAL_NOTE_REDAKSI', html)

    def test_status_transition_tampering_and_editorial_lifecycle(self):
        from django.core.exceptions import PermissionDenied
        from apps.submission.workflow import submit_editor_review

        # Ensure non-editorial statuses do not exist on ManuscriptSubmission
        choice_codes = {code for code, _ in ManuscriptSubmission.STATUS_CHOICES}
        self.assertTrue({'IN_PRODUCTION', 'PUBLISHED', 'CATALOG'}.isdisjoint(choice_codes))
        self.assertEqual(
            choice_codes,
            {
                ManuscriptSubmission.STATUS_DRAFT,
                ManuscriptSubmission.STATUS_SUBMITTED,
                ManuscriptSubmission.STATUS_ASSIGNED,
                ManuscriptSubmission.STATUS_IN_REVIEW,
                ManuscriptSubmission.STATUS_REVISION_REQUIRED,
                ManuscriptSubmission.STATUS_RESUBMITTED,
                ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
                ManuscriptSubmission.STATUS_REJECTED,
                ManuscriptSubmission.STATUS_WITHDRAWN,
            },
        )

        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Final Lifecycle'), 'manuscript_file': make_pdf_file(), 'action': 'save_draft'},
        )
        sub = ManuscriptSubmission.objects.get(title='Naskah Final Lifecycle')

        # Server-side guard forbids skipping DRAFT -> RECOMMENDED_ACCEPTED or non-editorial statuses
        with self.assertRaises(InvalidStatusTransition):
            transition_status(sub, ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED, self.editor1, 'Invalid skip')
        with self.assertRaises(InvalidStatusTransition):
            transition_status(sub, 'PUBLISHED', self.publisher, 'Non-editorial status forbidden')

        # Form POST status tampering on author draft edit cannot force RECOMMENDED_ACCEPTED
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:my_submission_edit', kwargs={'pk': sub.pk}),
            {
                **self._base_payload('Naskah Final Lifecycle'),
                'current_status': ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
                'manuscript_file': make_pdf_file(),
                'action': 'submit',
            },
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_SUBMITTED)

        # Role enforcement: Author & unassigned Editor cannot assign editor or submit review
        with self.assertRaises(PermissionDenied):
            assign_editor_to_submission(sub, self.editor1, self.author1)
        with self.assertRaises(PermissionDenied):
            submit_editor_review(sub, self.author1, EditorialReview.RECOMMENDATION_ACCEPT, 'Self accept')
        self.assertEqual(
            self.client.post(
                reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
                {'action_type': 'submit_review', 'decision': EditorialReview.RECOMMENDATION_ACCEPT, 'review_note': 'Hack'},
            ).status_code,
            403,
        )

        # Assign editor -> editor1 accepts (IN_REVIEW) -> asks revision (REVISION_REQUIRED)
        assign_editor_to_submission(sub, self.editor1, self.publisher)
        with self.assertRaises(PermissionDenied):
            submit_editor_review(sub, self.editor2, EditorialReview.RECOMMENDATION_ACCEPT, 'Wrong editor')

        # Editor cannot modify books/production/catalog routes
        self.client.force_login(self.editor1)
        self.assertEqual(self.client.get(reverse('dashboard:books')).status_code, 403)
        self.assertEqual(self.client.get(reverse('dashboard:book_create')).status_code, 403)

        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            {'action_type': 'assignment_response', 'decision': 'accept', 'response_note': 'Mulai telaah.'},
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_IN_REVIEW)

        # Publisher cannot impersonate Editor's RECOMMENDED_ACCEPTED recommendation
        with self.assertRaises(PermissionDenied):
            transition_status(sub, ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED, self.publisher, 'Bypass editor')

        # Editor requests revision -> Author resubmits -> Editor reviews & recommends ACCEPT -> RECOMMENDED_ACCEPTED
        self.client.force_login(self.editor1)
        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_MINOR,
                'review_note': 'Perbaiki abstrak.',
                'internal_note': '',
            },
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_REVISION_REQUIRED)

        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:my_submission_revision', kwargs={'pk': sub.pk}),
            {'manuscript_file': make_pdf_file('v2_clean.pdf'), 'author_note': 'Abstrak diperbaiki.'},
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_RESUBMITTED)

        self.client.force_login(self.editor1)
        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_ACCEPT,
                'review_note': 'Sangat layak direkomendasikan.',
                'internal_note': 'Siap diserahkan ke tahap Buku/Produksi pada fase berikutnya.',
            },
        )
        sub.refresh_from_db()
        self.assertEqual(sub.current_status, ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED)
        self.assertTrue(
            SubmissionHistory.objects.filter(
                submission=sub,
                old_status=ManuscriptSubmission.STATUS_IN_REVIEW,
                new_status=ManuscriptSubmission.STATUS_RECOMMENDED_ACCEPTED,
            ).exists()
        )

        # Cannot transition out of terminal RECOMMENDED_ACCEPTED state
        with self.assertRaises(InvalidStatusTransition):
            transition_status(sub, ManuscriptSubmission.STATUS_REJECTED, self.publisher, 'Invalid rollback')

    def test_author_withdraw_branch_and_editor_rejection_branch(self):
        # 1. Author withdraw from DRAFT and from SUBMITTED
        self.client.force_login(self.author1)
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Tarik Draft'), 'action': 'save_draft'},
        )
        draft_sub = ManuscriptSubmission.objects.get(title='Naskah Tarik Draft')
        res_wd = self.client.post(reverse('dashboard:my_submission_withdraw', kwargs={'pk': draft_sub.pk}), follow=True)
        self.assertEqual(res_wd.status_code, 200)
        draft_sub.refresh_from_db()
        self.assertEqual(draft_sub.current_status, ManuscriptSubmission.STATUS_WITHDRAWN)
        with self.assertRaises(InvalidStatusTransition):
            transition_status(draft_sub, ManuscriptSubmission.STATUS_SUBMITTED, self.author1, 'Cannot reopen withdrawn')

        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Tarik Submitted'), 'manuscript_file': make_pdf_file(), 'action': 'submit'},
        )
        sub_submitted = ManuscriptSubmission.objects.get(title='Naskah Tarik Submitted')
        # Another author cannot withdraw author1's submission
        self.client.force_login(self.author2)
        self.assertEqual(
            self.client.post(reverse('dashboard:my_submission_withdraw', kwargs={'pk': sub_submitted.pk})).status_code,
            403,
        )
        self.client.force_login(self.author1)
        self.client.post(reverse('dashboard:my_submission_withdraw', kwargs={'pk': sub_submitted.pk}))
        sub_submitted.refresh_from_db()
        self.assertEqual(sub_submitted.current_status, ManuscriptSubmission.STATUS_WITHDRAWN)

        # 2. Editor rejection from IN_REVIEW -> REJECTED
        self.client.post(
            reverse('dashboard:submit_manuscript'),
            {**self._base_payload('Naskah Ditolak Editor'), 'manuscript_file': make_pdf_file(), 'action': 'submit'},
        )
        sub_reject = ManuscriptSubmission.objects.get(title='Naskah Ditolak Editor')
        assign_editor_to_submission(sub_reject, self.editor1, self.publisher)
        self.client.force_login(self.editor1)
        self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': sub_reject.pk}),
            {
                'action_type': 'submit_review',
                'decision': EditorialReview.RECOMMENDATION_REJECT,
                'review_note': 'Substansi belum memenuhi standar ilmiah penerbit.',
                'internal_note': '',
            },
        )
        sub_reject.refresh_from_db()
        self.assertEqual(sub_reject.current_status, ManuscriptSubmission.STATUS_REJECTED)
        self.assertIn('standar ilmiah', sub_reject.rejection_reason)
        with self.assertRaises(InvalidStatusTransition):
            transition_status(sub_reject, ManuscriptSubmission.STATUS_IN_REVIEW, self.editor1, 'Cannot reopen rejected')
