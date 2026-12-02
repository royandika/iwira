import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.core.utils import build_unique_slug


def _save_with_unique_slug(instance, source_value, queryset, *, fallback='item', max_attempts=5, save_fn=None):
    """Persist model with automatic slug generation and IntegrityError retry on concurrent inserts."""
    auto_generated = not bool(instance.slug)
    if auto_generated:
        instance.slug = build_unique_slug(instance, source_value, queryset, fallback=fallback)
    else:
        normalized = slugify(instance.slug)
        if normalized:
            instance.slug = normalized
        else:
            auto_generated = True
            instance.slug = build_unique_slug(instance, source_value, queryset, fallback=fallback)

    for attempt in range(max_attempts):
        try:
            with transaction.atomic():
                return save_fn()
        except IntegrityError as exc:
            if not auto_generated or 'slug' not in str(exc).lower() or attempt == max_attempts - 1:
                raise
            instance.slug = build_unique_slug(instance, source_value, queryset, fallback=fallback)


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
        _save_with_unique_slug(
            self,
            self.name,
            BookCategory.objects,
            save_fn=lambda: super(BookCategory, self).save(*args, **kwargs),
        )


class Book(models.Model):
    """Master identitas bibliografi buku Penerbit Iwira."""

    title = models.CharField('Judul Buku', max_length=255)
    subtitle = models.CharField('Subjudul', max_length=255, blank=True)
    slug = models.SlugField('Slug', max_length=255, unique=True, blank=True)
    category = models.ForeignKey(
        BookCategory,
        on_delete=models.PROTECT,
        related_name='books',
        verbose_name='Kategori',
    )
    description = models.TextField('Deskripsi / Sinopsis')
    cover = models.ImageField('Gambar Sampul', upload_to='books/covers/%Y/%m/', blank=True, null=True)
    source_submission = models.OneToOneField(
        'submission.ManuscriptSubmission',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_book',
        verbose_name='Submission Sumber',
    )
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Buku'
        verbose_name_plural = 'Buku'

    def __str__(self):
        return self.title

    @property
    def ordered_authors(self):
        cache = getattr(self, '_prefetched_objects_cache', {})
        if 'book_authors' in cache:
            return sorted(cache['book_authors'], key=lambda item: (item.display_order, item.id))
        return self.book_authors.select_related('author').order_by('display_order', 'id')

    @property
    def author_display(self):
        names = [item.display_name for item in self.ordered_authors if item.display_name]
        return ', '.join(names) or '-'

    @property
    def primary_publication(self):
        cache = getattr(self, '_prefetched_objects_cache', {})
        if 'publications' in cache:
            pubs = cache['publications']
            if not pubs:
                return None
            return max(pubs, key=lambda item: (item.created_at, item.id))
        return self.publications.order_by('-created_at', '-id').first()

    def save(self, *args, **kwargs):
        _save_with_unique_slug(
            self,
            self.title,
            Book.objects,
            save_fn=lambda: super(Book, self).save(*args, **kwargs),
        )


class BookAuthor(models.Model):
    """Relasi penulis buku (multi-author, urutan tampil, dan peran tanpa duplikasi profil)."""

    ROLE_PRIMARY = 'PRIMARY_AUTHOR'
    ROLE_CO_AUTHOR = 'CO_AUTHOR'
    ROLE_EDITOR = 'EDITOR'
    ROLE_CONTRIBUTOR = 'CONTRIBUTOR'
    ROLE_CHOICES = [
        (ROLE_PRIMARY, 'Penulis Utama'),
        (ROLE_CO_AUTHOR, 'Penulis Pendamping'),
        (ROLE_EDITOR, 'Penyunting / Editor'),
        (ROLE_CONTRIBUTOR, 'Kontributor'),
    ]

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='book_authors',
        verbose_name='Buku',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='book_contributions',
        verbose_name='Akun Penulis (Opsional)',
    )
    author_name = models.CharField(
        'Nama Penulis Tampil',
        max_length=200,
        blank=True,
        help_text='Diisi otomatis dari akun jika ditautkan, atau isi manual untuk penulis non-portal.',
    )
    role = models.CharField(
        'Peran Penulis',
        max_length=30,
        choices=ROLE_CHOICES,
        default=ROLE_PRIMARY,
    )
    display_order = models.PositiveIntegerField('Urutan Penulis', default=1)
    created_at = models.DateTimeField('Ditambahkan Pada', auto_now_add=True)

    class Meta:
        ordering = ['display_order', 'id']
        verbose_name = 'Penulis Buku'
        verbose_name_plural = 'Penulis Buku'

    def __str__(self):
        return f'{self.book.title} — {self.display_name} ({self.get_role_display()})'

    @property
    def display_name(self):
        if self.author_name:
            return self.author_name.strip()
        if self.author_id:
            return self.author.display_name
        return ''

    def clean(self):
        super().clean()
        if not self.author_id and not (self.author_name or '').strip():
            raise ValidationError('Minimal pilih akun penulis atau isi nama penulis buku.')

    def save(self, *args, **kwargs):
        if self.author_id and not (self.author_name or '').strip():
            self.author_name = self.author.display_name
        super().save(*args, **kwargs)


class Publication(models.Model):
    """Entitas produksi, legalitas ISBN, spesifikasi fisik, dan status terbit sebuah Book."""

    STATUS_NOT_STARTED = 'NOT_STARTED'
    STATUS_IN_PRODUCTION = 'IN_PRODUCTION'
    STATUS_READY_TO_PUBLISH = 'READY_TO_PUBLISH'
    STATUS_PUBLISHED = 'PUBLISHED'
    STATUS_ARCHIVED = 'ARCHIVED'

    STATUS_CHOICES = [
        (STATUS_NOT_STARTED, 'Not Started'),
        (STATUS_IN_PRODUCTION, 'In Production'),
        (STATUS_READY_TO_PUBLISH, 'Ready to Publish'),
        (STATUS_PUBLISHED, 'Published'),
        (STATUS_ARCHIVED, 'Archived'),
    ]

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='publications',
        verbose_name='Buku (Identitas Bibliografi)',
    )
    isbn = models.CharField(
        'Nomor ISBN',
        max_length=32,
        unique=True,
        null=True,
        blank=True,
        help_text='Opsional saat NOT_STARTED/IN_PRODUCTION. Wajib valid ISBN-10/ISBN-13 saat READY_TO_PUBLISH/PUBLISHED.',
    )
    isbn_normalized = models.CharField(
        'ISBN Ter-normalisasi',
        max_length=32,
        unique=True,
        null=True,
        blank=True,
        editable=False,
    )
    e_isbn = models.CharField('Nomor E-ISBN', max_length=32, blank=True)
    e_isbn_normalized = models.CharField(
        'E-ISBN Ter-normalisasi',
        max_length=32,
        unique=True,
        null=True,
        blank=True,
        editable=False,
    )
    edition = models.CharField('Edisi / Cetakan', max_length=80, blank=True, default='Cetakan Pertama')
    publication_year = models.PositiveIntegerField('Tahun Terbit', null=True, blank=True)
    publication_date = models.DateField('Tanggal Terbit Resmi', null=True, blank=True)
    pages = models.PositiveIntegerField('Jumlah Halaman', null=True, blank=True, default=100)
    width = models.DecimalField('Lebar Buku (cm)', max_digits=5, decimal_places=2, null=True, blank=True)
    height = models.DecimalField('Tinggi Buku (cm)', max_digits=5, decimal_places=2, null=True, blank=True)
    format = models.CharField('Format Ukuran Buku', max_length=150, blank=True, default='15.5 x 23 cm (UNESCO)')
    paper = models.CharField(
        'Bahan Isi & Sampul',
        max_length=200,
        blank=True,
        default='Bookpaper 72 GSM / Art Carton 260 GSM',
    )
    cover = models.ImageField(
        'Sampul Final Publikasi (Opsional)',
        upload_to='publications/covers/%Y/%m/',
        blank=True,
        null=True,
        help_text='Kosongkan untuk memakai gambar sampul utama dari Book.cover.',
    )
    production_status = models.CharField(
        'Status Produksi & Publikasi',
        max_length=30,
        choices=STATUS_CHOICES,
        default=STATUS_NOT_STARTED,
        db_index=True,
    )
    production_notes = models.TextField('Catatan Produksi & Pracetak', blank=True, default='')
    published_at = models.DateTimeField('Waktu Resmi Terbit', null=True, blank=True)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['-published_at', '-created_at']
        verbose_name = 'Publikasi & Produksi Buku'
        verbose_name_plural = 'Publikasi & Produksi Buku'

    def __str__(self):
        return f'{self.book.title} ({self.get_production_status_display()})'

    @property
    def effective_cover(self):
        return self.cover or self.book.cover

    def validate_completeness_for_release(self):
        """Pastikan seluruh data mandatory terisi sebelum READY_TO_PUBLISH atau PUBLISHED."""
        errors = {}
        if not self.book_id:
            errors['book'] = 'Identitas buku wajib ditautkan.'
        else:
            if not (self.book.title or '').strip():
                errors['book'] = 'Judul buku wajib diisi.'
            if not (self.book.description or '').strip():
                errors['book'] = 'Deskripsi / sinopsis buku wajib diisi sebelum terbit.'
            if not self.book.category_id:
                errors['book'] = 'Kategori buku wajib dipilih.'
            if not self.book.book_authors.exists():
                errors['book'] = 'Minimal satu penulis (BookAuthor) wajib ditautkan pada buku.'
            if not self.effective_cover:
                errors['cover'] = 'Gambar sampul (Book.cover atau Publication.cover) wajib diunggah sebelum siap terbit / terbit.'

        if not (self.isbn or '').strip() and not (self.e_isbn or '').strip():
            errors['isbn'] = 'Nomor ISBN atau E-ISBN wajib diisi sebelum status READY_TO_PUBLISH / PUBLISHED.'
        if not self.publication_year:
            errors['publication_year'] = 'Tahun terbit wajib diisi.'
        if not self.pages or self.pages <= 0:
            errors['pages'] = 'Jumlah halaman wajib lebih dari 0.'
        if not (self.format or '').strip() and not (self.width and self.height):
            errors['format'] = 'Format atau dimensi ukuran buku (width/height) wajib diisi.'
        if not (self.paper or '').strip():
            errors['paper'] = 'Spesifikasi bahan kertas & sampul wajib diisi.'

        if errors:
            raise ValidationError(errors)

    def clean(self):
        super().clean()
        if self.isbn:
            try:
                self.isbn = validate_isbn_value(self.isbn)
            except ValidationError as exc:
                raise ValidationError({'isbn': exc.messages})
            compact = normalize_isbn(self.isbn)
            if Publication.objects.exclude(pk=self.pk).filter(isbn_normalized=compact).exists():
                raise ValidationError({'isbn': f'Nomor ISBN "{self.isbn}" sudah terdaftar pada publikasi lain.'})
            self.isbn_normalized = compact
        else:
            self.isbn = None
            self.isbn_normalized = None

        if self.e_isbn:
            try:
                self.e_isbn = validate_isbn_value(self.e_isbn)
            except ValidationError as exc:
                raise ValidationError({'e_isbn': exc.messages})
            compact_e = normalize_isbn(self.e_isbn)
            if Publication.objects.exclude(pk=self.pk).filter(e_isbn_normalized=compact_e).exists():
                raise ValidationError({'e_isbn': f'Nomor E-ISBN "{self.e_isbn}" sudah terdaftar pada publikasi lain.'})
            self.e_isbn_normalized = compact_e
        else:
            self.e_isbn_normalized = None

        if (
            self.production_status in (self.STATUS_READY_TO_PUBLISH, self.STATUS_PUBLISHED)
            and not getattr(self, '_defer_release_completeness_check', False)
        ):
            self.validate_completeness_for_release()

    def save(self, *args, **kwargs):
        if self.isbn == '':
            self.isbn = None
        self.isbn_normalized = normalize_isbn(self.isbn) or None
        self.e_isbn_normalized = normalize_isbn(self.e_isbn) or None
        if not self.format and self.width and self.height:
            self.format = f'{self.width} x {self.height} cm'
        if self.production_status == self.STATUS_PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)


DEFAULT_SALES_CHANNELS = (
    ('shopee', 'Shopee', 1),
    ('tokopedia', 'Tokopedia', 2),
    ('website', 'Website', 3),
    ('google_play_books', 'Google Play Books', 4),
)


class SalesChannel(models.Model):
    """Saluran distribusi / marketplace penjualan yang extensible tanpa mengubah skema database."""

    code = models.SlugField('Kode Channel', max_length=60, unique=True)
    name = models.CharField('Nama Channel', max_length=120)
    icon = models.CharField('Ikon / Badge (Opsional)', max_length=60, blank=True, default='')
    is_active = models.BooleanField('Aktif', default=True, db_index=True)
    display_order = models.PositiveIntegerField('Urutan Tampilan', default=0)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name = 'Saluran Penjualan'
        verbose_name_plural = 'Saluran Penjualan'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = slugify(self.name).replace('-', '_') or 'channel'
        super().save(*args, **kwargs)


def ensure_default_sales_channels():
    """Pastikan saluran penjualan bawaan tersedia untuk pemilihan link pada CatalogListing."""
    channels = []
    for code, name, order in DEFAULT_SALES_CHANNELS:
        channel, _ = SalesChannel.objects.get_or_create(
            code=code,
            defaults={'name': name, 'display_order': order, 'is_active': True},
        )
        channels.append(channel)
    return channels


class CatalogListing(models.Model):
    """Entitas komersial & kurasi etalase katalog publik yang terpisah dari status Publication."""

    publication = models.OneToOneField(
        Publication,
        on_delete=models.CASCADE,
        related_name='catalog_listing',
        verbose_name='Publikasi (catalog_publication)',
    )
    is_visible = models.BooleanField(
        'Tampilkan di Katalog Publik',
        default=False,
        db_index=True,
        help_text='Buku berstatus PUBLISHED tetap tersembunyi sampai opsi ini diaktifkan eksplisit.',
    )
    featured = models.BooleanField(
        'Buku Unggulan (Featured)',
        default=False,
        db_index=True,
    )
    display_order = models.PositiveIntegerField('Urutan Tampil', default=0, db_index=True)
    price = models.DecimalField('Harga Cetak (Opsional)', max_digits=12, decimal_places=2, null=True, blank=True)
    ebook_price = models.DecimalField('Harga E-Book (Opsional)', max_digits=12, decimal_places=2, null=True, blank=True)
    catalog_description = models.TextField(
        'Deskripsi Katalog (Opsional)',
        blank=True,
        default='',
        help_text='Kosongkan untuk menggunakan sinopsis utama dari Book.description.',
    )
    pages_full = models.CharField(
        'Keterangan Halaman Lengkap',
        max_length=120,
        blank=True,
        help_text='Contoh: xii + 214 Halaman. Kosongkan untuk format otomatis dari jumlah halaman.',
    )
    paper = models.CharField(
        'Bahan Isi & Sampul (Tampilan)',
        max_length=200,
        blank=True,
        default='',
    )
    format_note = models.CharField(
        'Catatan Format Tampilan',
        max_length=255,
        blank=True,
        help_text='Ditampilkan di bawah gambar sampul pada halaman detail.',
    )
    meta_description = models.CharField(
        'Meta Description (SEO)',
        max_length=255,
        blank=True,
    )
    author_role = models.CharField(
        'Peran / Jabatan Penulis',
        max_length=160,
        blank=True,
        default='Penulis Mitra Penerbit Iwira',
    )
    author_bio = models.TextField(
        'Biografi Singkat Penulis',
        blank=True,
    )
    author_slug = models.SlugField(
        'Slug Profil Penulis (Opsional)',
        max_length=140,
        blank=True,
    )
    highlights = models.JSONField(
        'Nilai Tambah & Keunggulan',
        default=list,
        blank=True,
    )
    chapters = models.JSONField(
        'Daftar Isi & Bab',
        default=list,
        blank=True,
    )
    created_at = models.DateTimeField('Ditambahkan ke Katalog Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['display_order', '-featured', '-created_at']
        verbose_name = 'Listing Katalog Publik'
        verbose_name_plural = 'Listing Katalog Publik'

    def __str__(self):
        vis = 'Displayed' if self.is_visible else 'Hidden'
        return f'{self.publication.book.title} ({self.publication.get_production_status_display()} / {vis})'

    @property
    def effective_description(self):
        return (self.catalog_description or '').strip() or self.publication.book.description

    @property
    def active_channels(self):
        cache = getattr(self, '_prefetched_objects_cache', {})
        if 'channel_links' in cache:
            active = [
                link for link in cache['channel_links']
                if link.is_active and link.channel.is_active
            ]
            return sorted(
                active,
                key=lambda link: (link.display_order, link.channel.display_order, link.id),
            )
        return (
            self.channel_links.select_related('channel')
            .filter(is_active=True, channel__is_active=True)
            .order_by('display_order', 'channel__display_order', 'id')
        )

    def get_channel_url(self, channel_code):
        if not self.pk:
            return ''
        link = next(
            (item for item in self.active_channels if item.channel.code == channel_code),
            None,
        )
        return link.url if link else ''

    @property
    def shopee_url(self):
        return self.get_channel_url('shopee')

    @property
    def tokopedia_url(self):
        return self.get_channel_url('tokopedia')

    def clean(self):
        super().clean()
        if self.price is not None and self.price < 0:
            raise ValidationError({'price': 'Harga buku tidak boleh bernilai negatif.'})
        if self.ebook_price is not None and self.ebook_price < 0:
            raise ValidationError({'ebook_price': 'Harga e-book tidak boleh bernilai negatif.'})
        if self.publication_id:
            status = self.publication.production_status
            if not self.pk and status != Publication.STATUS_PUBLISHED:
                raise ValidationError({
                    'publication': 'CatalogListing hanya boleh dibuat untuk Publication dengan status PUBLISHED.',
                })
            if self.is_visible and status != Publication.STATUS_PUBLISHED:
                raise ValidationError({
                    'is_visible': 'Hanya Publication dengan status PUBLISHED yang dapat ditampilkan di katalog publik.',
                })
            if self.pk and status not in (Publication.STATUS_PUBLISHED, Publication.STATUS_ARCHIVED):
                raise ValidationError({
                    'publication': 'CatalogListing tidak valid untuk Publication yang belum berstatus PUBLISHED.',
                })


class CatalogListingChannel(models.Model):
    """Tautan saluran pembelian spesifik per CatalogListing menuju SalesChannel."""

    catalog_listing = models.ForeignKey(
        CatalogListing,
        on_delete=models.CASCADE,
        related_name='channel_links',
        verbose_name='Listing Katalog',
    )
    channel = models.ForeignKey(
        SalesChannel,
        on_delete=models.PROTECT,
        related_name='listing_links',
        verbose_name='Saluran Penjualan',
    )
    url = models.URLField('URL Pembelian / Marketplace', max_length=500)
    label = models.CharField('Label Tombol (Opsional)', max_length=120, blank=True, default='')
    is_active = models.BooleanField('Aktif', default=True, db_index=True)
    display_order = models.PositiveIntegerField('Urutan Tampil', default=0)
    created_at = models.DateTimeField('Dibuat Pada', auto_now_add=True)
    updated_at = models.DateTimeField('Diperbarui Pada', auto_now=True)

    class Meta:
        ordering = ['display_order', 'channel__display_order', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['catalog_listing', 'channel'],
                name='unique_catalog_listing_channel',
            ),
        ]
        verbose_name = 'Link Channel Katalog'
        verbose_name_plural = 'Link Channel Katalog'

    def __str__(self):
        return f'{self.catalog_listing.publication.book.title} — {self.display_label}'

    @property
    def display_label(self):
        return (self.label or '').strip() or self.channel.name
