from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, models, transaction
from django.utils import timezone
from django.utils.text import get_valid_filename

from .storage import PrivateManuscriptStorage
from .validators import validate_manuscript_file

manuscript_storage = PrivateManuscriptStorage()


def manuscript_upload_path(instance, filename):
    normalized = str(filename or '').replace('\\', '/')
    safe_name = get_valid_filename(Path(normalized).name) or 'manuscript'
    code = get_valid_filename(instance.submission.submission_code or f'sub-{instance.submission_id}')
    return f'manuscripts/{code}/v{instance.version_number}_{safe_name}'


class ManuscriptSubmission(models.Model):
    """Entitas utama pengajuan naskah buku ber-ISBN dengan alur editorial ala OJS sederhana."""

    STATUS_DRAFT = 'DRAFT'
    STATUS_SUBMITTED = 'SUBMITTED'
    STATUS_ASSIGNED = 'ASSIGNED'
    STATUS_IN_REVIEW = 'IN_REVIEW'
    STATUS_REVISION_REQUIRED = 'REVISION_REQUIRED'
    STATUS_RESUBMITTED = 'RESUBMITTED'
    STATUS_RECOMMENDED_ACCEPTED = 'RECOMMENDED_ACCEPTED'
    STATUS_REJECTED = 'REJECTED'
    STATUS_WITHDRAWN = 'WITHDRAWN'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_SUBMITTED, 'Submitted'),
        (STATUS_ASSIGNED, 'Assigned'),
        (STATUS_IN_REVIEW, 'In Review'),
        (STATUS_REVISION_REQUIRED, 'Revision Required'),
        (STATUS_RESUBMITTED, 'Resubmitted'),
        (STATUS_RECOMMENDED_ACCEPTED, 'Recommended Accepted'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_WITHDRAWN, 'Withdrawn'),
    ]

    CATEGORY_CHOICES = [
        ('Sains & Teknologi', 'Sains & Teknologi'),
        ('Sosial & Humaniora', 'Sosial & Humaniora'),
        ('Ekonomi & Bisnis', 'Ekonomi & Bisnis'),
        ('Fiksi & Sastra', 'Fiksi & Sastra'),
    ]

    PACKAGE_CHOICES = [
        ('Akademik & Buku Ajar', 'Akademik & Buku Ajar'),
        ('Konversi Tesis / Disertasi', 'Konversi Tesis / Disertasi'),
        ('Self-Publishing / Populer', 'Self-Publishing / Populer'),
        ('Redaksional & Pra-Cetak', 'Redaksional & Pra-Cetak'),
    ]

    submission_code = models.CharField('Kode Submission', max_length=32, unique=True, blank=True, db_index=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='authored_submissions',
        verbose_name='Penulis',
    )
    assigned_editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_submissions',
        verbose_name='Editor Aktif',
    )
    title = models.CharField('Judul Naskah', max_length=255)
    subtitle = models.CharField('Subjudul', max_length=255, blank=True)
    synopsis = models.TextField('Abstrak / Sinopsis Naskah')
    category = models.CharField(
        'Kategori',
        max_length=80,
        choices=CATEGORY_CHOICES,
        default='Sains & Teknologi',
    )
    keywords = models.CharField('Kata Kunci', max_length=255, blank=True, default='')
    service_package = models.CharField(
        'Paket Layanan',
        max_length=100,
        choices=PACKAGE_CHOICES,
        default='Akademik & Buku Ajar',
    )
    estimated_pages = models.PositiveIntegerField('Perkiraan Halaman', default=120)
    current_status = models.CharField(
        'Status Saat Ini',
        max_length=30,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        db_index=True,
    )
    rejection_reason = models.TextField('Alasan Penolakan', blank=True, default='')
    editorial_decision_note = models.TextField('Catatan Keputusan Editorial', blank=True, default='')
    submitted_at = models.DateTimeField('Dikirim Pada', null=True, blank=True)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Pengajuan Naskah'
        verbose_name_plural = 'Pengajuan Naskah'

    def __str__(self):
        code = self.submission_code or f'#{self.pk}'
        return f'[{code}] {self.title}'

    @property
    def abstract(self):
        return self.synopsis

    @property
    def status(self):
        return self.current_status

    @status.setter
    def status(self, value):
        self.current_status = value

    def get_status_display(self):
        return self.get_current_status_display()

    @property
    def latest_version(self):
        return self.versions.order_by('-version_number').first()

    @property
    def active_assignment(self):
        return (
            self.assignments.filter(
                status__in=[EditorAssignment.STATUS_PENDING, EditorAssignment.STATUS_ACCEPTED]
            )
            .select_related('editor')
            .order_by('-assigned_at')
            .first()
        )

    @classmethod
    def generate_submission_code(cls):
        year = timezone.now().year
        prefix = f'IWR-{year}-'
        last_code = (
            cls.objects.filter(submission_code__startswith=prefix)
            .order_by('-submission_code')
            .values_list('submission_code', flat=True)
            .first()
        )
        seq = 1
        if last_code:
            try:
                seq = int(last_code.rsplit('-', 1)[1]) + 1
            except (IndexError, ValueError):
                seq = cls.objects.count() + 1
        candidate = f'{prefix}{seq:04d}'
        while cls.objects.filter(submission_code=candidate).exists():
            seq += 1
            candidate = f'{prefix}{seq:04d}'
        return candidate

    def save(self, *args, **kwargs):
        auto_code = not bool(self.submission_code)
        if auto_code:
            self.submission_code = self.generate_submission_code()
        if self.current_status == self.STATUS_SUBMITTED and not self.submitted_at:
            self.submitted_at = timezone.now()
        for attempt in range(5):
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError as exc:
                if not auto_code or 'submission_code' not in str(exc).lower() or attempt == 4:
                    raise
                self.submission_code = self.generate_submission_code()


class ManuscriptVersion(models.Model):
    """Versi unggahan berkas naskah yang tidak pernah menimpa berkas sebelumnya."""

    submission = models.ForeignKey(
        ManuscriptSubmission,
        on_delete=models.CASCADE,
        related_name='versions',
        verbose_name='Submission',
    )
    version_number = models.PositiveIntegerField('Nomor Versi')
    file = models.FileField(
        'Berkas Naskah',
        storage=manuscript_storage,
        upload_to=manuscript_upload_path,
        validators=[validate_manuscript_file],
    )
    original_filename = models.CharField('Nama Berkas Asli', max_length=255, blank=True)
    file_size = models.PositiveIntegerField('Ukuran Berkas (bytes)', default=0)
    author_note = models.TextField('Catatan Penulis', blank=True, default='')
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_manuscript_versions',
        verbose_name='Diunggah Oleh',
    )
    uploaded_at = models.DateTimeField('Diunggah Pada', auto_now_add=True)

    class Meta:
        ordering = ['-version_number']
        unique_together = ('submission', 'version_number')
        verbose_name = 'Versi Naskah'
        verbose_name_plural = 'Versi Naskah'

    def __str__(self):
        return f'{self.submission.submission_code} v{self.version_number}'


class EditorAssignment(models.Model):
    """Histori penugasan editor untuk setiap pengajuan naskah."""

    STATUS_PENDING = 'PENDING'
    STATUS_ACCEPTED = 'ACCEPTED'
    STATUS_DECLINED = 'DECLINED'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_REPLACED = 'REPLACED'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Menunggu Konfirmasi Editor'),
        (STATUS_ACCEPTED, 'Diterima Editor'),
        (STATUS_DECLINED, 'Ditolak Editor'),
        (STATUS_COMPLETED, 'Selesai'),
        (STATUS_REPLACED, 'Diganti'),
    ]

    submission = models.ForeignKey(
        ManuscriptSubmission,
        on_delete=models.CASCADE,
        related_name='assignments',
        verbose_name='Submission',
    )
    editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='editor_assignments',
        verbose_name='Editor',
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_editor_tasks',
        verbose_name='Ditugaskan Oleh',
    )
    assigned_at = models.DateTimeField('Ditugaskan Pada', auto_now_add=True)
    accepted_at = models.DateTimeField('Diterima Pada', null=True, blank=True)
    completed_at = models.DateTimeField('Selesai Pada', null=True, blank=True)
    status = models.CharField('Status Penugasan', max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    response_note = models.TextField('Catatan Penugasan / Penolakan', blank=True, default='')

    class Meta:
        ordering = ['-assigned_at']
        verbose_name = 'Penugasan Editor'
        verbose_name_plural = 'Penugasan Editor'

    def __str__(self):
        return f'{self.submission.submission_code} -> {self.editor.email} ({self.status})'


class EditorialReview(models.Model):
    """Review editor memisahkan catatan untuk penulis dari catatan internal redaksi."""

    RECOMMENDATION_ACCEPT = 'ACCEPT'
    RECOMMENDATION_MINOR = 'MINOR_REVISION'
    RECOMMENDATION_MAJOR = 'MAJOR_REVISION'
    RECOMMENDATION_REJECT = 'REJECT'
    RECOMMENDATION_CHOICES = [
        (RECOMMENDATION_ACCEPT, 'Rekomendasi Diterima'),
        (RECOMMENDATION_MINOR, 'Minta Revisi Ringan'),
        (RECOMMENDATION_MAJOR, 'Minta Revisi Mayor'),
        (RECOMMENDATION_REJECT, 'Rekomendasi Ditolak'),
    ]

    submission = models.ForeignKey(
        ManuscriptSubmission,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Naskah',
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='editorial_reviews',
        verbose_name='Editor Penelaah',
    )
    manuscript_version = models.ForeignKey(
        ManuscriptVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviews',
        verbose_name='Versi Naskah Ditelaah',
    )
    decision = models.CharField(
        'Rekomendasi / Keputusan',
        max_length=30,
        choices=RECOMMENDATION_CHOICES,
        default=RECOMMENDATION_MINOR,
    )
    review_note = models.TextField('Catatan Review untuk Penulis')
    internal_note = models.TextField(
        'Catatan Internal Redaksi (Tidak Terlihat oleh Author)',
        blank=True,
        default='',
    )
    created_at = models.DateTimeField('Tanggal Telaah', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Review Editor'
        verbose_name_plural = 'Review Editor'

    def __str__(self):
        return f'{self.submission.submission_code} - {self.get_decision_display()}'

    @property
    def notes(self):
        return self.review_note

    @property
    def recommendation(self):
        return self.decision


class SubmissionHistory(models.Model):
    """Audit trail setiap perpindahan status pengajuan naskah."""

    submission = models.ForeignKey(
        ManuscriptSubmission,
        on_delete=models.CASCADE,
        related_name='history',
        verbose_name='Submission',
    )
    old_status = models.CharField('Status Lama', max_length=30, blank=True)
    new_status = models.CharField('Status Baru', max_length=30)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submission_status_changes',
        verbose_name='Diubah Oleh',
    )
    notes = models.TextField('Catatan Perubahan', blank=True, default='')
    created_at = models.DateTimeField('Waktu Perubahan', auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'Riwayat Status Submission'
        verbose_name_plural = 'Riwayat Status Submission'

    def __str__(self):
        return f'{self.submission.submission_code}: {self.old_status or "-"} -> {self.new_status}'
