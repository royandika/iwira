from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import get_valid_filename

from apps.submission.storage import PrivateManuscriptStorage

from .validators import validate_message_attachment

attachment_storage = PrivateManuscriptStorage()


def attachment_upload_path(instance, filename):
    normalized = str(filename or '').replace('\\', '/')
    safe_name = get_valid_filename(Path(normalized).name) or 'attachment'
    submission = instance.message.conversation.submission
    code = get_valid_filename(submission.submission_code or f'sub-{submission.pk}')
    return f'attachments/{code}/conv-{instance.message.conversation_id}/{safe_name}'


class ContactMessage(models.Model):
    """Pesan konsultasi publik yang dikirim melalui formulir kontak website."""

    STATUS_NEW = 'new'
    STATUS_REVIEWED = 'reviewed'
    STATUS_REPLIED = 'replied'
    STATUS_CHOICES = [
        (STATUS_NEW, 'Baru'),
        (STATUS_REVIEWED, 'Ditinjau'),
        (STATUS_REPLIED, 'Dibalas'),
    ]

    first_name = models.CharField('Nama Depan', max_length=100)
    last_name = models.CharField('Nama Belakang / Gelar', max_length=100)
    email = models.EmailField('Email')
    phone = models.CharField('Nomor WhatsApp / Telepon', max_length=30)
    subject = models.CharField('Topik / Referensi Naskah', max_length=150, blank=True, default='')
    message = models.TextField('Pesan / Detail Naskah')
    status = models.CharField(
        'Status',
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_NEW,
    )
    created_at = models.DateTimeField('Dikirim Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Pesan Kontak'
        verbose_name_plural = 'Pesan Kontak'

    def __str__(self):
        return f'{self.first_name} {self.last_name} <{self.email}>'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()


class EditorialMessage(models.Model):
    """Pesan internal langsung antar pengguna di dashboard."""

    submission = models.ForeignKey(
        'submission.ManuscriptSubmission',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages',
        verbose_name='Naskah Terkait',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_editorial_messages',
        verbose_name='Pengirim',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_editorial_messages',
        verbose_name='Penerima',
    )
    subject = models.CharField('Subjek Pesan', max_length=200)
    body = models.TextField('Isi Pesan')
    is_read = models.BooleanField('Sudah Dibaca', default=False)
    created_at = models.DateTimeField('Dikirim Pada', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Pesan Redaksi'
        verbose_name_plural = 'Pesan Redaksi'

    def __str__(self):
        return f'{self.subject} ({self.sender.email} -> {self.recipient.email})'


class Conversation(models.Model):
    """Utas percakapan terikat submission antara Author, Editor ditugaskan, dan Publisher."""

    submission = models.ForeignKey(
        'submission.ManuscriptSubmission',
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='Submission',
    )
    subject = models.CharField('Topik Percakapan', max_length=255, blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_conversations',
        verbose_name='Dibuat Oleh',
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='conversations',
        blank=True,
        verbose_name='Peserta',
    )
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-id']
        verbose_name = 'Percakapan Naskah'
        verbose_name_plural = 'Percakapan Naskah'

    def __str__(self):
        return f'{self.submission.submission_code} — {self.subject or self.submission.title}'


class Message(models.Model):
    """Pesan di dalam Conversation antara Author, Editor, dan Publisher."""

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Percakapan',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversation_messages',
        verbose_name='Pengirim',
    )
    body = models.TextField('Isi Pesan')
    created_at = models.DateTimeField('Dikirim Pada', auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        verbose_name = 'Pesan Percakapan'
        verbose_name_plural = 'Pesan Percakapan'

    def __str__(self):
        return f'{self.conversation.submission.submission_code} | {self.sender.email}'


class MessageAttachment(models.Model):
    """Lampiran berkas pada pesan percakapan yang disimpan di private media."""

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='Pesan',
    )
    file = models.FileField(
        'Berkas Lampiran',
        storage=attachment_storage,
        upload_to=attachment_upload_path,
        validators=[validate_message_attachment],
    )
    original_filename = models.CharField('Nama Berkas Asli', max_length=255, blank=True)
    file_size = models.PositiveIntegerField('Ukuran Berkas (bytes)', default=0)
    uploaded_at = models.DateTimeField('Diunggah Pada', auto_now_add=True)

    class Meta:
        ordering = ['uploaded_at', 'id']
        verbose_name = 'Lampiran Pesan'
        verbose_name_plural = 'Lampiran Pesan'

    def __str__(self):
        return self.original_filename or Path(self.file.name).name


class Notification(models.Model):
    """Notifikasi internal terstruktur bagi Author, Editor, Publisher, dan Admin."""

    TYPE_NEW_SUBMISSION = 'NEW_SUBMISSION'
    TYPE_EDITOR_ASSIGNED = 'EDITOR_ASSIGNED'
    TYPE_ASSIGNMENT_RESPONSE = 'ASSIGNMENT_RESPONSE'
    TYPE_REVIEW_SUBMITTED = 'REVIEW_SUBMITTED'
    TYPE_REVISION_REQUIRED = 'REVISION_REQUIRED'
    TYPE_REVISION_SUBMITTED = 'REVISION_SUBMITTED'
    TYPE_STATUS_CHANGED = 'STATUS_CHANGED'
    TYPE_NEW_MESSAGE = 'NEW_MESSAGE'

    TYPE_CHOICES = [
        (TYPE_NEW_SUBMISSION, 'Submission Baru'),
        (TYPE_EDITOR_ASSIGNED, 'Penugasan Editor'),
        (TYPE_ASSIGNMENT_RESPONSE, 'Respon Penugasan Editor'),
        (TYPE_REVIEW_SUBMITTED, 'Review Dikirim'),
        (TYPE_REVISION_REQUIRED, 'Permintaan Revisi'),
        (TYPE_REVISION_SUBMITTED, 'Revisi Dikirim'),
        (TYPE_STATUS_CHANGED, 'Perubahan Status Submission'),
        (TYPE_NEW_MESSAGE, 'Pesan Baru Diterima'),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='Penerima',
    )
    title = models.CharField('Judul Notifikasi', max_length=200)
    message = models.TextField('Isi Notifikasi')
    notification_type = models.CharField(
        'Jenis Notifikasi',
        max_length=50,
        choices=TYPE_CHOICES,
        db_index=True,
    )
    related_submission = models.ForeignKey(
        'submission.ManuscriptSubmission',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
        verbose_name='Submission Terkait',
    )
    is_read = models.BooleanField('Sudah Dibaca', default=False, db_index=True)
    read_at = models.DateTimeField('Dibaca Pada', null=True, blank=True)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'Notifikasi'
        verbose_name_plural = 'Notifikasi'

    def __str__(self):
        return f'[{self.notification_type}] {self.recipient.email} - {self.title}'

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class EmailNotificationLog(models.Model):
    """Pencatat idempoten untuk mencegah pengiriman email berulang akibat refresh atau retry."""

    idempotency_key = models.CharField('Kunci Idempotensi', max_length=190, unique=True)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='email_notification_logs',
        verbose_name='Penerima',
    )
    notification_type = models.CharField('Jenis Notifikasi', max_length=50)
    related_submission = models.ForeignKey(
        'submission.ManuscriptSubmission',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='email_logs',
        verbose_name='Submission Terkait',
    )
    subject = models.CharField('Subjek Email', max_length=255)
    sent_at = models.DateTimeField('Dikirim Pada', auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']
        verbose_name = 'Log Email Notifikasi'
        verbose_name_plural = 'Log Email Notifikasi'

    def __str__(self):
        return f'{self.idempotency_key} -> {self.recipient.email}'
