import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.text import slugify

from apps.core.utils import build_unique_slug


def normalize_isbn(raw_isbn):
    """Strip hyphens and spaces and uppercase trailing X."""
    return re.sub(r'[\s-]+', '', (raw_isbn or '').strip()).upper()


def is_valid_isbn10(code):
    if not re.fullmatch(r'\d{9}[\dX]', code):
        return False
    total = sum((10 - i) * (10 if ch == 'X' else int(ch)) for i, ch in enumerate(code))
    return total % 11 == 0


def is_valid_isbn13(code):
    if not re.fullmatch(r'(978|979)\d{10}', code):
        return False
    total = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(code[:12]))
    check = (10 - (total % 10)) % 10
    return check == int(code[12])


def validate_isbn_value(raw_isbn):
    """Validasi format dan check-digit ISBN-10 / ISBN-13."""
    compact = normalize_isbn(raw_isbn)
    if not compact:
        return None
    if len(compact) == 10:
        if not is_valid_isbn10(compact):
            raise ValidationError('Format atau digit pemeriksa ISBN-10 tidak valid.')
        return (raw_isbn or '').strip().upper()
    if len(compact) == 13:
        if not is_valid_isbn13(compact):
            raise ValidationError('Format atau digit pemeriksa ISBN-13 tidak valid (harus diawali 978/979 dan lolos checksum).')
        return (raw_isbn or '').strip()
    raise ValidationError('Nomor ISBN harus terdiri dari 10 atau 13 digit (tanda hubung diperbolehkan).')


class BookCategory(models.Model):
    """Kategori keilmuan dan genre katalog buku."""

    name = models.CharField('Nama Kategori', max_length=120, unique=True)
    slug = models.SlugField('Slug', max_length=140, unique=True, blank=True)
    description = models.TextField('Deskripsi', blank=True)
    is_active = models.BooleanField('Aktif', default=True, db_index=True)
    display_order = models.PositiveIntegerField('Urutan Tampilan', default=0)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name = 'Kategori Buku'
        verbose_name_plural = 'Kategori Buku'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = build_unique_slug(self, self.name, BookCategory.objects)
        else:
            self.slug = slugify(self.slug) or build_unique_slug(self, self.name, BookCategory.objects)
        super().save(*args, **kwargs)


class Book(models.Model):
    """Entitas buku terbitan Penerbit Iwira beserta metadata ISBN dan status publikasi."""

    STATUS_DRAFT = 'DRAFT'
    STATUS_PUBLISHED = 'PUBLISHED'
    STATUS_ARCHIVED = 'ARCHIVED'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PUBLISHED, 'Published'),
        (STATUS_ARCHIVED, 'Archived'),
    ]

    title = models.CharField('Judul Buku', max_length=255)
    subtitle = models.CharField('Subjudul', max_length=255, blank=True)
    slug = models.SlugField('Slug', max_length=255, unique=True, blank=True)
    isbn = models.CharField(
        'Nomor ISBN',
        max_length=32,
        unique=True,
        null=True,
        blank=True,
        help_text='Opsional saat masih DRAFT. Harus valid ISBN-10/ISBN-13 dan unik jika diisi.',
    )
    e_isbn = models.CharField('Nomor E-ISBN', max_length=32, blank=True)
    author = models.CharField('Nama Penulis', max_length=200)
    author_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='catalog_books',
        verbose_name='Akun Penulis (Opsional)',
    )
    category = models.ForeignKey(
        BookCategory,
        on_delete=models.PROTECT,
        related_name='books',
        verbose_name='Kategori',
    )
    description = models.TextField('Deskripsi / Sinopsis')
    cover = models.ImageField('Gambar Sampul', upload_to='books/covers/%Y/%m/', blank=True, null=True)
    publication_year = models.PositiveIntegerField('Tahun Terbit', null=True, blank=True)
    pages = models.PositiveIntegerField('Jumlah Halaman', default=100)
    format = models.CharField('Format Ukuran & Kertas', max_length=150, default='15.5 x 23 cm (UNESCO)')
    price = models.DecimalField('Harga Cetak (Opsional)', max_digits=12, decimal_places=2, null=True, blank=True)
    ebook_price = models.DecimalField('Harga E-Book (Opsional)', max_digits=12, decimal_places=2, null=True, blank=True)
    publication_status = models.CharField(
        'Status Publikasi',
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        db_index=True,
    )
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Buku'
        verbose_name_plural = 'Buku'

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        if self.isbn:
            try:
                self.isbn = validate_isbn_value(self.isbn)
            except ValidationError as exc:
                raise ValidationError({'isbn': exc.messages})
            compact = normalize_isbn(self.isbn)
            for other in Book.objects.exclude(pk=self.pk).exclude(isbn__isnull=True).exclude(isbn=''):
                if normalize_isbn(other.isbn) == compact:
                    raise ValidationError({'isbn': f'Nomor ISBN "{self.isbn}" sudah terdaftar pada buku lain.'})
        else:
            self.isbn = None

        if self.price is not None and self.price < 0:
            raise ValidationError({'price': 'Harga buku tidak boleh bernilai negatif.'})
        if self.ebook_price is not None and self.ebook_price < 0:
            raise ValidationError({'ebook_price': 'Harga e-book tidak boleh bernilai negatif.'})

    def save(self, *args, **kwargs):
        if self.isbn == '':
            self.isbn = None
        if not self.slug:
            self.slug = build_unique_slug(self, self.title, Book.objects)
        else:
            self.slug = slugify(self.slug) or build_unique_slug(self, self.title, Book.objects)
        super().save(*args, **kwargs)
