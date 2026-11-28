from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from apps.core.utils import build_unique_slug


class AnnouncementQuerySet(models.QuerySet):
    """QuerySet helper untuk memfilter pengumuman yang aktif dan sudah memasuki jadwal tayang."""

    def published(self):
        now = timezone.now()
        return self.filter(is_published=True).filter(
            Q(scheduled_for__isnull=True) | Q(scheduled_for__lte=now)
        )


class Announcement(models.Model):
    """Pengumuman resmi redaksi dan artikel ruang literasi Penerbit Iwira."""

    title = models.CharField('Judul Pengumuman', max_length=255)
    slug = models.SlugField('Slug', max_length=255, unique=True, blank=True)
    category = models.CharField('Kategori', max_length=80, default='Pengumuman Redaksi')
    excerpt = models.TextField('Ringkasan Singkat', blank=True)
    content = models.TextField('Isi Lengkap')
    cover_image = models.ImageField('Gambar Sampul', upload_to='announcements/%Y/%m/', blank=True, null=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='announcements',
        verbose_name='Penulis Akun',
    )
    author_name = models.CharField('Nama Penulis Tampil', max_length=120, blank=True, default='Tim Redaksi Iwira')
    is_published = models.BooleanField('Dipublikasikan', default=False, db_index=True)
    scheduled_for = models.DateTimeField(
        'Jadwal Publikasi (Opsional)',
        null=True,
        blank=True,
        db_index=True,
        help_text='Kosongkan untuk langsung tayang saat dipublikasikan, atau atur tanggal/waktu mendatang.',
    )
    published_at = models.DateTimeField('Tanggal Tayang', null=True, blank=True)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    objects = AnnouncementQuerySet.as_manager()

    class Meta:
        ordering = ['-published_at', '-created_at']
        verbose_name = 'Pengumuman'
        verbose_name_plural = 'Pengumuman'

    def __str__(self):
        return self.title

    @property
    def is_live(self):
        if not self.is_published:
            return False
        if self.scheduled_for and self.scheduled_for > timezone.now():
            return False
        return True

    @property
    def is_scheduled_future(self):
        return bool(self.is_published and self.scheduled_for and self.scheduled_for > timezone.now())

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = build_unique_slug(self, self.title, Announcement.objects, fallback='pengumuman')
        else:
            self.slug = slugify(self.slug) or build_unique_slug(self, self.title, Announcement.objects, fallback='pengumuman')
        if self.is_published and not self.published_at:
            self.published_at = self.scheduled_for or timezone.now()
        super().save(*args, **kwargs)
