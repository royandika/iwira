from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify

from apps.core.utils import build_unique_slug


class PublisherProfile(models.Model):
    """Profil kelembagaan resmi Penerbit Iwira (PT Iwira Media Solusi)."""

    imprint_name = models.CharField('Nama Imprint', max_length=150, default='Penerbit Iwira')
    legal_name = models.CharField('Nama Badan Hukum', max_length=200, default='PT Iwira Media Solusi')
    tagline = models.CharField(
        'Tagline',
        max_length=255,
        default='Penerbit buku ber-ISBN resmi, dipercaya akademisi dan penulis.',
    )
    philosophy = models.CharField(
        'Filosofi',
        max_length=255,
        default='Menemani Setiap Gagasan, Menerbitkan Setiap Karya',
    )
    description = models.TextField(
        'Deskripsi Singkat',
        default='Penerbit buku ber-ISBN resmi dan mitra penerbitan buku ilmiah, buku ajar, monograf, dan umum oleh PT Iwira Media Solusi.',
    )
    vision = models.TextField(
        'Visi Perusahaan',
        default='Menjadi perusahaan penerbitan terdepan di Indonesia yang andal, inovatif, dan berintegritas tinggi dalam mendiseminasikan ilmu pengetahuan dan karya sastra yang mencerahkan bangsa.',
    )
    missions_text = models.TextField(
        'Daftar Misi (satu poin per baris)',
        blank=True,
        default=(
            'Menyediakan layanan penerbitan buku akademik dan umum yang mudah, transparan, dan berstandar internasional.\n'
            'Mendampingi para dosen dan peneliti dalam menyebarluaskan hasil riset menjadi buku yang bernilai tambah.\n'
            'Memanfaatkan teknologi percetakan mutakhir guna menghasilkan produk buku berkualitas tinggi dengan harga terjangkau.\n'
            'Menjunjung tinggi etika hak kekayaan intelektual (HKI) serta kepuasan penulis dan pembaca.'
        ),
    )
    email = models.EmailField('Email Redaksi', default='iwira@outlook.com')
    phone = models.CharField('Telepon / WhatsApp', max_length=40, blank=True, default='+62 812-0000-0000')
    city = models.CharField('Kota Kantor Redaksi', max_length=150, default='Pontianak, Kalimantan Barat, Indonesia')
    nib_status = models.CharField('Status NIB', max_length=200, default='Terdaftar Resmi di OSS Republik Indonesia')
    perpusnas_status = models.CharField(
        'Keanggotaan Perpusnas',
        max_length=200,
        default='Penerbit Terdaftar di Sistem Perpustakaan Nasional RI (KDT & ISBN)',
    )
    is_active = models.BooleanField('Aktif', default=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'Profil Penerbit'
        verbose_name_plural = 'Profil Penerbit'

    def __str__(self):
        return f'{self.imprint_name} ({self.legal_name})'

    @property
    def mission_list(self):
        return [line.strip() for line in self.missions_text.splitlines() if line.strip()]


class PublishingService(models.Model):
    """Paket dan layanan penerbitan yang dikelola oleh Penerbit."""

    name = models.CharField('Nama Layanan', max_length=180)
    slug = models.SlugField('Slug', max_length=200, unique=True, blank=True)
    badge = models.CharField('Badge / Kategori Sasaran', max_length=80, blank=True, default='Layanan Penerbitan')
    description = models.TextField('Deskripsi Layanan')
    price = models.DecimalField('Harga (Opsional)', max_digits=12, decimal_places=2, null=True, blank=True)
    features_text = models.TextField(
        'Daftar Fitur (opsional, satu fitur per baris)',
        blank=True,
    )
    is_published = models.BooleanField('Status Publikasi', default=True, db_index=True)
    display_order = models.PositiveIntegerField('Urutan Tampilan', default=0, db_index=True)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['display_order', 'id']
        verbose_name = 'Layanan Penerbitan'
        verbose_name_plural = 'Layanan Penerbitan'

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.price is not None and self.price < 0:
            raise ValidationError({'price': 'Harga layanan tidak boleh bernilai negatif.'})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = build_unique_slug(self, self.name, PublishingService.objects)
        else:
            self.slug = slugify(self.slug) or build_unique_slug(self, self.name, PublishingService.objects)
        super().save(*args, **kwargs)

    @property
    def feature_list(self):
        return [line.strip() for line in self.features_text.splitlines() if line.strip()]


class AuthorGuideline(models.Model):
    """Panduan penulis dan ketentuan pengajuan naskah Penerbit Iwira."""

    GROUP_REQUIREMENT = 'requirement'
    GROUP_ANATOMY = 'anatomy'
    GROUP_TEMPLATE = 'template'
    GROUP_EVALUATION = 'evaluation'
    GROUP_FAQ = 'faq'
    GROUP_CHOICES = [
        (GROUP_REQUIREMENT, 'Syarat & Format Naskah'),
        (GROUP_ANATOMY, 'Anatomi Naskah'),
        (GROUP_TEMPLATE, 'Template Naskah'),
        (GROUP_EVALUATION, 'Alur Evaluasi'),
        (GROUP_FAQ, 'Pertanyaan Umum (FAQ)'),
    ]

    title = models.CharField('Judul Panduan', max_length=200)
    slug = models.SlugField('Slug', max_length=220, unique=True, blank=True)
    section_group = models.CharField(
        'Kelompok Bagian',
        max_length=30,
        choices=GROUP_CHOICES,
        default=GROUP_REQUIREMENT,
        db_index=True,
    )
    summary = models.CharField('Ringkasan Singkat', max_length=255, blank=True)
    content = models.TextField('Isi Panduan / Poin Detail (satu poin per baris untuk daftar)')
    is_published = models.BooleanField('Status Publikasi', default=True, db_index=True)
    display_order = models.PositiveIntegerField('Urutan Tampilan', default=0, db_index=True)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['display_order', 'id']
        verbose_name = 'Panduan Penulis'
        verbose_name_plural = 'Panduan Penulis'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = build_unique_slug(self, self.title, AuthorGuideline.objects)
        else:
            self.slug = slugify(self.slug) or build_unique_slug(self, self.title, AuthorGuideline.objects)
        super().save(*args, **kwargs)

    @property
    def point_list(self):
        return [line.strip() for line in self.content.splitlines() if line.strip()]
