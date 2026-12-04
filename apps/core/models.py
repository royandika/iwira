from django.conf import settings
from django.db import models


class ActivityLog(models.Model):
    """Audit trail aktivitas penting di portal dashboard Penerbit Iwira."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activity_logs',
        verbose_name='Pengguna',
    )
    action = models.CharField('Aksi', max_length=100)
    target_type = models.CharField('Tipe Objek', max_length=50, blank=True)
    target_label = models.CharField('Target', max_length=200, blank=True)
    description = models.TextField('Deskripsi', blank=True)
    created_at = models.DateTimeField('Waktu', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Log Aktivitas'
        verbose_name_plural = 'Log Aktivitas'

    def __str__(self):
        actor_name = self.actor.email if self.actor else 'System'
        return f'{actor_name} - {self.action}'


class SystemSettings(models.Model):
    """Konfigurasi global portal dashboard (singleton)."""

    site_title = models.CharField(
        'Application Name',
        max_length=200,
        default='Penerbit Iwira — PT Iwira Media Solusi',
    )
    notification_email = models.EmailField(
        'Manuscript Submission Email',
        default='iwira@outlook.com',
    )
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        verbose_name = 'Pengaturan Sistem'
        verbose_name_plural = 'Pengaturan Sistem'

    def __str__(self):
        return self.site_title

    @classmethod
    def get_solo(cls):
        """Ambil baris konfigurasi tunggal atau buat nilai default bila belum ada."""
        obj = cls.objects.order_by('id').first()
        if obj is None:
            obj = cls.objects.create()
        return obj
