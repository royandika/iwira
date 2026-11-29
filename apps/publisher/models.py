from django.db import models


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
