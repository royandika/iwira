import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.communication.models import (
    Conversation,
    EmailNotificationLog,
    Message,
    MessageAttachment,
    Notification,
)
from apps.communication.services import send_conversation_message, send_event_email
from apps.communication.validators import (
    MAX_ATTACHMENT_SIZE_BYTES,
    PNG_MAGIC,
    validate_message_attachment,
)
from apps.submission.models import EditorialReview, ManuscriptSubmission
from apps.submission.workflow import (
    assign_editor_to_submission,
    create_author_submission,
    make_final_editorial_decision,
    respond_to_assignment,
    submit_author_revision,
    submit_editor_review,
)

User = get_user_model()


def _pdf_upload(name='note.pdf', content=b'%PDF-1.4\n%ATTACH%\n%%EOF\n'):
    return SimpleUploadedFile(name, content, content_type='application/pdf')


def _png_upload(name='diagram.png'):
    return SimpleUploadedFile(name, PNG_MAGIC + b'\x00\x00\x00\rIHDR', content_type='image/png')


class CommunicationAndNotificationTests(TestCase):
    """Tests covering submission conversations, attachments, privacy, internal notifications, and idempotent emails."""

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

        self.admin = User.objects.create_user(
            email='admin-comm@iwira.test',
            password='Password123!',
            role=User.Role.ADMIN,
            is_active=True,
            is_staff=True,
            is_superuser=True,
            email_verified=True,
            first_name='Admin',
            last_name='Iwira',
        )
        self.publisher = User.objects.create_user(
            email='pub-comm@iwira.test',
            password='Password123!',
            role=User.Role.PUBLISHER,
            is_active=True,
            email_verified=True,
            first_name='Sinta',
            last_name='Publisher',
        )
        self.editor1 = User.objects.create_user(
            email='ed1-comm@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Andi',
            last_name='Editor',
        )
        self.editor2 = User.objects.create_user(
            email='ed2-comm@iwira.test',
            password='Password123!',
            role=User.Role.EDITOR,
            is_active=True,
            email_verified=True,
            first_name='Rina',
            last_name='Editor',
        )
        self.author1 = User.objects.create_user(
            email='au1-comm@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Budi',
            last_name='Author',
        )
        self.author2 = User.objects.create_user(
            email='au2-comm@iwira.test',
            password='Password123!',
            role=User.Role.AUTHOR,
            is_active=True,
            email_verified=True,
            first_name='Citra',
            last_name='Author',
        )

        self.submission = create_author_submission(
            self.author1,
            {
                'title': 'Monograf Kecerdasan Komputasional',
                'subtitle': 'Dasar hingga Implementasi',
                'category': 'Sains & Teknologi',
                'keywords': 'ai, komputasi',
                'service_package': 'Akademik & Buku Ajar',
                'estimated_pages': 190,
                'synopsis': 'Pembahasan terstruktur metode komputasi cerdas.',
            },
            uploaded_file=_pdf_upload('draft_monograf.pdf'),
            author_note='Naskah awal.',
            submit_now=True,
        )

    def test_submission_conversation_with_attachments_and_history(self):
        assign_editor_to_submission(self.submission, self.editor1, self.publisher)
        mail.outbox.clear()

        # 1. Author sends message + PDF attachment to assigned editor on submission detail page
        self.client.force_login(self.author1)
        res_au = self.client.post(
            reverse('dashboard:my_submission_detail', kwargs={'pk': self.submission.pk}),
            {
                'action_type': 'send_message',
                'submission': self.submission.pk,
                'body': 'Halo Pak Andi, saya lampirkan tabel revisi Bab 1.',
                'attachment': _pdf_upload('tabel_bab1.pdf'),
            },
        )
        self.assertEqual(res_au.status_code, 302)  # PRG redirect avoids refresh resend

        # 2. Assigned Editor replies + PNG attachment
        self.client.force_login(self.editor1)
        res_ed = self.client.post(
            reverse('dashboard:editor_submission_detail', kwargs={'pk': self.submission.pk}),
            {
                'action_type': 'send_message',
                'submission': self.submission.pk,
                'body': 'Terima kasih Pak Budi, mohon sesuaikan legenda gambar ini.',
                'attachment': _png_upload('contoh_legenda.png'),
            },
        )
        self.assertEqual(res_ed.status_code, 302)

        # 3. Publisher joins thread from /dashboard/messages/
        self.client.force_login(self.publisher)
        res_pub = self.client.post(
            reverse('dashboard:messages'),
            {
                'action_type': 'conversation_message',
                'submission': self.submission.pk,
                'body': 'Dari Penerbit: standar gambar minimal 300 DPI ya.',
            },
        )
        self.assertEqual(res_pub.status_code, 302)

        conv = Conversation.objects.get(submission=self.submission)
        msgs = list(conv.messages.order_by('created_at', 'id'))
        self.assertEqual(len(msgs), 3)
        self.assertEqual([m.sender for m in msgs], [self.author1, self.editor1, self.publisher])
        self.assertEqual(MessageAttachment.objects.filter(message__conversation=conv).count(), 2)

        # Verify submission-scoped history renders chronologically on /dashboard/messages/
        hist_html = self.client.get(
            f"{reverse('dashboard:messages')}?submission={self.submission.pk}"
        ).content.decode('utf-8')
        self.assertIn('tabel_bab1.pdf', hist_html)
        self.assertIn('contoh_legenda.png', hist_html)
        self.assertIn('standar gambar minimal 300 DPI', hist_html)

        # Attachments are stored strictly in PRIVATE_MEDIA_ROOT and NOT exposed via /media/
        att = msgs[0].attachments.first()
        self.assertTrue((Path(self._tmp_private) / att.file.name).is_file())
        self.assertFalse((Path(self._tmp_public) / att.file.name).exists())
        self.assertEqual(self.client.get(f'/media/{att.file.name}').status_code, 404)

    def test_conversation_attachment_privacy_and_internal_note_isolation(self):
        assign_editor_to_submission(self.submission, self.editor1, self.publisher)
        msg = send_conversation_message(
            self.submission,
            self.author1,
            'Pesan pribadi antara penulis dan editor.',
            attachment_file=_pdf_upload('lampiran_privat.pdf', b'%PDF-1.4\n%PRIVATE-ATT%\n%%EOF\n'),
        )
        att = msg.attachments.first()

        # Submit an editorial review with sensitive internal_note
        submit_editor_review(
            self.submission,
            self.editor1,
            decision=EditorialReview.RECOMMENDATION_MINOR,
            review_note='Silakan perbaiki rujukan Bab 2.',
            internal_note='RAHASIA_REDAKSI_INTERNAL: Cek kelayakan biaya cetak.',
        )

        att_url = reverse('dashboard:download_attachment', kwargs={'attachment_id': att.pk})

        # Anonymous user redirected to login
        self.client.logout()
        self.assertEqual(self.client.get(att_url).status_code, 302)

        # Unrelated author2 cannot view submission, download attachment, or post into conversation
        self.client.force_login(self.author2)
        self.assertEqual(self.client.get(att_url).status_code, 403)
        with self.assertRaises(PermissionDenied):
            send_conversation_message(self.submission, self.author2, 'Menyusup ke percakapan')
        au2_msgs_html = self.client.get(
            f"{reverse('dashboard:messages')}?submission={self.submission.pk}"
        ).content.decode('utf-8')
        self.assertNotIn('Pesan pribadi antara penulis dan editor.', au2_msgs_html)

        # Unassigned editor2 denied from conversation & attachment download
        self.client.force_login(self.editor2)
        self.assertEqual(self.client.get(att_url).status_code, 403)
        with self.assertRaises(PermissionDenied):
            send_conversation_message(self.submission, self.editor2, 'Editor tak berhak')

        # Publisher lacking accounts.manage_publisher_data denied
        self.client.force_login(self.publisher)
        self.publisher.groups.clear()
        self.publisher.user_permissions.clear()
        self.assertEqual(self.client.get(att_url).status_code, 403)

        # Author1, Editor1, and Admin CAN download attachment; Author1 never sees internal_note
        for allowed in (self.author1, self.editor1, self.admin):
            self.client.force_login(allowed)
            resp = self.client.get(att_url)
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b'%PRIVATE-ATT%', b''.join(resp.streaming_content))

        self.client.force_login(self.author1)
        author_detail = self.client.get(
            reverse('dashboard:my_submission_detail', kwargs={'pk': self.submission.pk})
        ).content.decode('utf-8')
        self.assertIn('Pesan pribadi antara penulis dan editor.', author_detail)
        self.assertNotIn('RAHASIA_REDAKSI_INTERNAL', author_detail)

    def test_attachment_validation_rejects_invalid_and_spoofed_files(self):
        with self.assertRaises(ValidationError):
            validate_message_attachment(SimpleUploadedFile('script.exe', b'MZ'))
        with self.assertRaises(ValidationError):
            validate_message_attachment(SimpleUploadedFile('empty.pdf', b''))
        with self.assertRaises(ValidationError):
            validate_message_attachment(SimpleUploadedFile('spoof.png', b'not png'))
        with self.assertRaises(ValidationError):
            validate_message_attachment(SimpleUploadedFile('binary.txt', b'abc\x00def'))
        oversized = SimpleUploadedFile('big.pdf', b'%PDF-1.4\n')
        oversized.size = MAX_ATTACHMENT_SIZE_BYTES + 1
        with self.assertRaises(ValidationError):
            validate_message_attachment(oversized)

        validate_message_attachment(_pdf_upload())
        validate_message_attachment(_png_upload())
        validate_message_attachment(SimpleUploadedFile('catatan.txt', b'Catatan koreksi paragraf 2.'))

    def test_all_required_workflow_notification_events_generated(self):
        # 1. NEW_SUBMISSION already created for publisher in setUp()
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.publisher,
                notification_type=Notification.TYPE_NEW_SUBMISSION,
                related_submission=self.submission,
            ).exists()
        )

        # 2. EDITOR_ASSIGNED
        assign_editor_to_submission(self.submission, self.editor1, self.publisher)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.editor1,
                notification_type=Notification.TYPE_EDITOR_ASSIGNED,
                related_submission=self.submission,
            ).exists()
        )

        # 3. ASSIGNMENT_RESPONSE (decline then reassign & accept)
        respond_to_assignment(self.submission, self.editor1, accept=False, note='Bentrok jadwal.')
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.publisher,
                notification_type=Notification.TYPE_ASSIGNMENT_RESPONSE,
                related_submission=self.submission,
            ).exists()
        )
        assign_editor_to_submission(self.submission, self.editor1, self.publisher)
        respond_to_assignment(self.submission, self.editor1, accept=True, note='Siap menelaah.')
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.author1,
                notification_type=Notification.TYPE_STATUS_CHANGED,
                related_submission=self.submission,
            ).exists()
        )

        # 4 & 5. REVIEW_SUBMITTED + REVISION_REQUIRED
        submit_editor_review(
            self.submission,
            self.editor1,
            decision=EditorialReview.RECOMMENDATION_MINOR,
            review_note='Mohon lengkapi kesimpulan.',
            internal_note='Internal only note.',
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.publisher,
                notification_type=Notification.TYPE_REVIEW_SUBMITTED,
                related_submission=self.submission,
            ).exists()
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.author1,
                notification_type=Notification.TYPE_REVISION_REQUIRED,
                related_submission=self.submission,
            ).exists()
        )

        # 6. RESUBMITTED
        submit_author_revision(self.submission, self.author1, _pdf_upload('v2_revisi.pdf'), 'Kesimpulan lengkap.')
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.editor1,
                notification_type=Notification.TYPE_REVISION_SUBMITTED,
                related_submission=self.submission,
            ).exists()
        )

        # 7. STATUS_CHANGED on Editor ACCEPT -> RECOMMENDED_ACCEPTED
        submit_editor_review(
            self.submission,
            self.editor1,
            decision=EditorialReview.RECOMMENDATION_ACCEPT,
            review_note='Naskah sudah lengkap dan layak direkomendasikan diterima.',
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.author1,
                notification_type=Notification.TYPE_STATUS_CHANGED,
                related_submission=self.submission,
                title__icontains='Recommended Accepted',
            ).exists()
        )

        # 8. NEW_MESSAGE
        send_conversation_message(self.submission, self.author1, 'Terima kasih atas penerimaan naskah!')
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.editor1,
                notification_type=Notification.TYPE_NEW_MESSAGE,
                related_submission=self.submission,
            ).exists()
        )

    def test_unread_and_read_notification_lifecycle_and_ownership(self):
        assign_editor_to_submission(self.submission, self.editor1, self.publisher)
        submit_editor_review(
            self.submission,
            self.editor1,
            decision=EditorialReview.RECOMMENDATION_MINOR,
            review_note='Tambahkan tabel ringkasan.',
        )

        author_notifs = list(Notification.objects.filter(recipient=self.author1).order_by('-created_at', '-id'))
        self.assertGreaterEqual(len(author_notifs), 2)
        self.assertTrue(all(not n.is_read for n in author_notifs))

        # Verify unread filter & header counter
        self.client.force_login(self.author1)
        list_resp = self.client.get(reverse('dashboard:notifications') + '?status=unread')
        self.assertEqual(list_resp.status_code, 200)
        self.assertIn('unread', list_resp.content.decode('utf-8'))

        # Another user cannot open or mark author1's notification read
        first_notif = author_notifs[0]
        self.client.force_login(self.author2)
        self.assertEqual(self.client.get(reverse('dashboard:notification_open', kwargs={'pk': first_notif.pk})).status_code, 403)
        self.assertEqual(self.client.post(reverse('dashboard:notification_mark_read', kwargs={'pk': first_notif.pk})).status_code, 403)

        # Author1 opens notification -> marks read and redirects to submission detail
        self.client.force_login(self.author1)
        open_resp = self.client.get(reverse('dashboard:notification_open', kwargs={'pk': first_notif.pk}))
        self.assertRedirects(open_resp, reverse('dashboard:my_submission_detail', kwargs={'pk': self.submission.pk}))
        first_notif.refresh_from_db()
        self.assertTrue(first_notif.is_read)
        self.assertIsNotNone(first_notif.read_at)

        # Mark all remaining notifications read
        self.client.post(reverse('dashboard:notifications_mark_all_read'))
        self.assertEqual(Notification.objects.filter(recipient=self.author1, is_read=False).count(), 0)

    def test_email_delivery_and_idempotency_prevents_duplicates_on_retry(self):
        # NEW_SUBMISSION triggered email to publisher in setUp()
        pub_emails = [m for m in mail.outbox if self.publisher.email in m.to]
        self.assertGreaterEqual(len(pub_emails), 1)
        self.assertIn(self.submission.submission_code, pub_emails[0].subject)

        mail.outbox.clear()

        # Replaying an already-sent event idempotency_key must NOT send duplicate email
        dup_key = f'sub:{self.submission.id}:submitted:rcpt:{self.publisher.id}'
        self.assertTrue(EmailNotificationLog.objects.filter(idempotency_key=dup_key).exists())
        sent_again = send_event_email(
            recipient=self.publisher,
            subject='Retry Duplicate Email',
            headline='Retry',
            body_text='Should be skipped.',
            notification_type=Notification.TYPE_NEW_SUBMISSION,
            related_submission=self.submission,
            idempotency_key=dup_key,
        )
        self.assertFalse(sent_again)
        self.assertEqual(len(mail.outbox), 0)

        # Fresh event sends exactly 1 email; immediate retry sends 0 more
        fresh_key = f'test:unique:{self.submission.id}:rcpt:{self.author1.id}'
        first_try = send_event_email(
            recipient=self.author1,
            subject='[IWIRA] Notifikasi Uji Coba',
            headline='Uji Coba Pengiriman',
            body_text='Isi email uji coba.',
            notification_type=Notification.TYPE_STATUS_CHANGED,
            related_submission=self.submission,
            idempotency_key=fresh_key,
        )
        retry_try = send_event_email(
            recipient=self.author1,
            subject='[IWIRA] Notifikasi Uji Coba',
            headline='Uji Coba Pengiriman',
            body_text='Isi email uji coba.',
            notification_type=Notification.TYPE_STATUS_CHANGED,
            related_submission=self.submission,
            idempotency_key=fresh_key,
        )
        self.assertTrue(first_try)
        self.assertFalse(retry_try)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.author1.email])
