from datetime import timedelta
from io import BytesIO
from pathlib import Path
from textwrap import wrap

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont

from apps.content.models import Article

User = get_user_model()

PALETTES = {
    Article.Category.BERITA: ((15, 23, 42), (30, 64, 175), (249, 115, 22)),
    Article.Category.PENGUMUMAN: ((23, 37, 84), (194, 65, 12), (251, 146, 60)),
    Article.Category.LITERASI: ((6, 78, 59), (15, 118, 110), (245, 158, 11)),
}

DUMMY_ARTICLES = [
    {
        'slug': 'penerbit-iwira-luncurkan-portal-naskah-digital-terintegrasi',
        'title': 'Penerbit Iwira Luncurkan Portal Naskah Digital Terintegrasi untuk Penulis Akademik',
        'category': Article.Category.BERITA,
        'days_ago': 1,
        'excerpt': 'Portal pengajuan naskah terbaru memudahkan penulis mengunggah draf, memantau progres review editor, dan berkomunikasi langsung dengan tim redaksi.',
        'content': (
            'Penerbit Iwira resmi menghadirkan portal manajemen naskah terintegrasi untuk mempercepat seluruh alur penerbitan buku ilmiah, buku ajar, dan karya literasi umum.\n\n'
            'Melalui portal ini, penulis dapat mengirimkan naskah secara daring, mengunggah berkas revisi, serta melihat status kurasi editorial secara transparan dari tahap screening hingga pengajuan ISBN.\n\n'
            'Inisiatif digitalisasi ini menjadi bagian dari komitmen Penerbit Iwira dalam memberikan layanan penerbitan profesional, akuntabel, dan tepat waktu bagi akademisi maupun penulis independen di seluruh Indonesia.'
        ),
    },
    {
        'slug': 'pembukaan-penerimaan-naskah-buku-ajar-dan-monograf-2026',
        'title': 'Pembukaan Penerimaan Naskah Buku Ajar dan Monograf Periode 2026',
        'category': Article.Category.PENGUMUMAN,
        'days_ago': 2,
        'excerpt': 'Redaksi Penerbit Iwira membuka kesempatan pengajuan naskah buku ajar, monograf, dan buku referensi untuk semester berjalan dengan pendampingan editor ahli.',
        'content': (
            'Tim Redaksi Penerbit Iwira mengundang para dosen, peneliti, dan praktisi untuk mengirimkan naskah buku ajar, monograf, maupun buku referensi terbaiknya pada periode penerbitan tahun 2026.\n\n'
            'Naskah yang diterima akan melalui proses penyuntingan bahasa, penyesuaian struktur penulisan ilmiah, desain sampul profesional, tata letak sesuai standar cetak, serta pengurusan ISBN resmi ke Perpustakaan Nasional RI.\n\n'
            'Pengajuan naskah dapat dilakukan langsung melalui menu Submit Manuscript pada dashboard akun penulis masing-masing.'
        ),
    },
    {
        'slug': 'panduan-mengubah-hasil-penelitian-menjadi-buku-referensi',
        'title': 'Panduan Praktis Mengubah Hasil Penelitian Menjadi Buku Referensi yang Menarik',
        'category': Article.Category.LITERASI,
        'days_ago': 3,
        'excerpt': 'Langkah sistematis mengonversi laporan penelitian, tesis, atau disertasi menjadi buku referensi yang enak dibaca dan bernilai sitasi tinggi.',
        'content': (
            'Banyak karya penelitian berkualitas hanya tersimpan di repositori kampus padahal memiliki potensi besar untuk menjangkau pembaca luas dalam format buku referensi.\n\n'
            'Langkah pertama konversi naskah adalah menata ulang bab metodologi dan tinjauan pustaka agar mengalir sebagai narasi tematik yang utuh, bukan sekadar laporan teknis administratif.\n\n'
            'Dengan penambahan studi kasus kontekstual, ilustrasi tabel yang ringkas, serta gaya bahasa komunikatif, buku referensi hasil riset akan jauh lebih bermanfaat bagi mahasiswa dan praktisi.'
        ),
    },
    {
        'slug': 'layanan-konversi-skripsi-disertasi-menjadi-buku-ber-isbn',
        'title': 'Iwira Hadirkan Layanan Konversi Skripsi dan Disertasi Menjadi Buku Referensi Ber-ISBN',
        'category': Article.Category.BERITA,
        'days_ago': 4,
        'excerpt': 'Program pendampingan khusus membantu lulusan sarjana hingga doktoral menyusun ulang karya ilmiahnya menjadi buku terbitan resmi.',
        'content': (
            'Menjawab tingginya kebutuhan publikasi karya ilmiah menjadi buku cetak dan digital, Penerbit Iwira membuka paket pendampingan konversi karya tugas akhir menjadi buku referensi.\n\n'
            'Tim editor substansi dan bahasa kami membantu mengeliminasi format bab tugas akhir yang kaku serta menyusun struktur judul bab yang lebih relevan bagi pasar pembaca umum dan akademik.\n\n'
            'Setiap terbitan dilengkapi ISBN resmi, katalog dalam terbitan (KDT), dan distribusi katalog daring pada website Penerbit Iwira.'
        ),
    },
    {
        'slug': 'pembaruan-prosedur-pengajuan-isbn-dan-kdt-perpusnas-ri',
        'title': 'Pembaruan Prosedur Pengajuan ISBN dan KDT Perpustakaan Nasional RI',
        'category': Article.Category.PENGUMUMAN,
        'days_ago': 5,
        'excerpt': 'Informasi penting mengenai kelengkapan dokumen pernyataan keaslian karya dan berkas final naskah sebelum pendaftaran nomor ISBN.',
        'content': (
            'Sehubungan dengan penyesuaian standar administrasi layanan ISBN nasional, seluruh pengajuan penerbitan buku baru wajib melampirkan berkas final PDF halaman pratinjau beserta surat pernyataan keaslian naskah.\n\n'
            'Tim Penerbit Iwira akan melakukan verifikasi kelengkapan metadata penulis, halaman hak cipta, daftar pustaka, dan kata pengantar sebelum mengirimkan berkas ke sistem Perpustakaan Nasional RI.\n\n'
            'Pastikan data profil penulis pada dashboard sudah terisi lengkap agar proses registrasi ISBN berlangsung tanpa kendala.'
        ),
    },
    {
        'slug': 'memahami-perbedaan-hak-cipta-isbn-dan-legal-deposit',
        'title': 'Memahami Perbedaan Hak Cipta, ISBN, dan Legal Deposit Sebelum Menerbitkan Buku',
        'category': Article.Category.LITERASI,
        'days_ago': 6,
        'excerpt': 'Penjelasan ringkas mengenai fungsi masing-masing aspek legal penerbitan agar penulis memahami perlindungan karya dan standar distribusi buku.',
        'content': (
            'Sebagian penulis pemula kerap menyamakan fungsi ISBN dengan pendaftaran hak cipta. Padahal keduanya memiliki peran hukum dan administratif yang berbeda dalam ekosistem perbukuan.\n\n'
            'ISBN berfungsi sebagai identitas unik katalog perdagangan dan perpustakaan secara internasional, sedangkan hak cipta melindungi orisinalitas ekspresi karya tulis secara hukum.\n\n'
            'Adapun kewajiban serah simpan karya cetak dan karya rekam (legal deposit) ke perpustakaan nasional serta daerah memastikan jejak literasi bangsa terdokumentasi dengan baik.'
        ),
    },
    {
        'slug': 'kemitraan-penerbit-iwira-bersama-perguruan-tinggi',
        'title': 'Kemitraan Penerbit Iwira Bersama Perguruan Tinggi dalam Penguatan Publikasi Riset',
        'category': Article.Category.BERITA,
        'days_ago': 7,
        'excerpt': 'Kolaborasi strategis bersama lembaga penelitian dan fakultas untuk memperluas hilirisasi bahan ajar serta buku prosiding ilmiah.',
        'content': (
            'Penerbit Iwira terus memperluas jejaring kemitraan penerbitan bersama program studi dan pusat riset perguruan tinggi di berbagai daerah.\n\n'
            'Program kerja sama ini mencakup pelatihan penulisan buku ajar terstandar, pendampingan penyuntingan kolektif, serta percepatan penerbitan luaran hibah penelitian dan pengabdian kepada masyarakat.\n\n'
            'Melalui sinergi ini, dosen dan peneliti terbantu memenuhi target luaran buku ilmiah tanpa mengorbankan kualitas penyajian maupun tata artistik buku.'
        ),
    },
    {
        'slug': 'jadwal-layanan-kurasi-dan-tata-letak-naskah-akhir-tahun',
        'title': 'Jadwal Layanan Kurasi, Penyuntingan, dan Tata Letak Naskah Akhir Tahun',
        'category': Article.Category.PENGUMUMAN,
        'days_ago': 8,
        'excerpt': 'Pemberitahuan tenggat waktu pengajuan naskah reguler dan prioritas agar buku dapat terbit serta terkirim sesuai jadwal akademik.',
        'content': (
            'Agar seluruh naskah yang masuk pada kuartal berjalan dapat diselesaikan tepat waktu sebelum penutupan kalender akademik, redaksi menetapkan jadwal kurasi bertahap setiap awal dan pertengahan bulan.\n\n'
            'Naskah yang telah dinyatakan lolos pemeriksaan awal akan langsung dijadwalkan untuk tahap penyuntingan naskah (copyediting), perwajahan isi (layout), dan desain kover.\n\n'
            'Penulis diimbau segera merespons catatan perbaikan dari editor agar antrean produksi tidak tertunda.'
        ),
    },
    {
        'slug': 'strategi-menulis-buku-ajar-berbasis-obe',
        'title': 'Strategi Menulis Buku Ajar Berbasis Outcome-Based Education (OBE)',
        'category': Article.Category.LITERASI,
        'days_ago': 9,
        'excerpt': 'Cara merancang capaian pembelajaran mata kuliah, latihan kasus, dan rubrik evaluasi ke dalam struktur bab buku ajar modern.',
        'content': (
            'Buku ajar berbasis Outcome-Based Education (OBE) menuntut keselarasan yang jelas antara capaian pembelajaran tiap bab, materi inti, aktivitas diskusi, dan instrumen asesmen mahasiswa.\n\n'
            'Pada awal setiap bab, penulis sebaiknya mencantumkan tujuan pembelajaran terukur serta peta konsep ringkas agar mahasiswa dapat memahami arah pembahasan sejak halaman pertama.\n\n'
            'Penambahan soal studi kasus berbasis masalah nyata akan memperkuat keterlibatan pembaca sekaligus meningkatkan kualitas pembelajaran di kelas.'
        ),
    },
    {
        'slug': 'program-akselerasi-penerbitan-karya-dosen-peneliti-muda',
        'title': 'Program Akselerasi Penerbitan Buku Karya Dosen dan Peneliti Muda',
        'category': Article.Category.PENGUMUMAN,
        'days_ago': 10,
        'excerpt': 'Dukungan redaksional khusus bagi penulis buku pertama dari kalangan dosen pemula dan peneliti muda di seluruh rumpun keilmuan.',
        'content': (
            'Penerbit Iwira membuka program akselerasi penerbitan bagi dosen pemula dan peneliti muda yang tengah menyiapkan penerbitan buku perdananya.\n\n'
            'Peserta program memperoleh sesi konsultasi struktur kerangka buku, pemeriksaan kesesuaian sistematika naskah ilmiah, serta prioritas jadwal desain tata letak dan kover buku.\n\n'
            'Daftarkan naskah Anda melalui portal Penerbit Iwira dan pilih kategori naskah sesuai bidang keilmuan Anda.'
        ),
    },
]


def _load_font(size, bold=False):
    candidates = (
        [
            'C:/Windows/Fonts/segoeuib.ttf',
            'C:/Windows/Fonts/arialbd.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        ]
        if bold
        else [
            'C:/Windows/Fonts/segoeui.ttf',
            'C:/Windows/Fonts/arial.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _generate_cover_bytes(title, category, index):
    """Generate a 1200x675 editorial cover image with category badge and wrapped title."""
    width, height = 1200, 675
    c_start, c_end, accent = PALETTES.get(category, ((15, 23, 42), (30, 64, 175), (249, 115, 22)))

    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)

    for x in range(width):
        ratio = x / max(width - 1, 1)
        r = int(c_start[0] * (1 - ratio) + c_end[0] * ratio)
        g = int(c_start[1] * (1 - ratio) + c_end[1] * ratio)
        b = int(c_start[2] * (1 - ratio) + c_end[2] * ratio)
        draw.line([(x, 0), (x, height)], fill=(r, g, b))

    # Decorative editorial shapes
    draw.ellipse((830, -120, 1310, 360), outline=(255, 255, 255), width=3)
    draw.ellipse((900, 340, 1280, 720), fill=accent)
    draw.rectangle((72, 76, 124, 84), fill=accent)

    badge_font = _load_font(26, bold=True)
    title_font = _load_font(46, bold=True)
    meta_font = _load_font(24, bold=False)

    # Category pill
    badge_text = f' {category.upper()}  •  #{index:02d} '
    draw.rounded_rectangle((72, 110, 380, 162), radius=10, fill=accent)
    draw.text((92, 122), badge_text, font=badge_font, fill=(255, 255, 255))

    # Title lines
    wrapped = wrap(title, width=32)[:4]
    y_cursor = 205
    for line in wrapped:
        draw.text((72, y_cursor), line, font=title_font, fill=(248, 250, 252))
        y_cursor += 64

    # Footer caption
    draw.line([(72, 565), (760, 565)], fill=(203, 213, 225), width=2)
    draw.text((72, 585), 'Penerbit Iwira  |  Editorial & Literacy Articles', font=meta_font, fill=(226, 232, 240))

    buffer = BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()


class Command(BaseCommand):
    help = 'Membuat 10 dummy data artikel pada seluruh kategori (Berita, Pengumuman, Literasi) dengan penulis Penerbit Iwira.'

    def handle(self, *args, **options):
        author = (
            User.objects.filter(
                Q(first_name__iexact='Penerbit', last_name__iexact='Iwira')
                | Q(email__iexact='penerbit@iwira.web.id')
            ).first()
            or User.objects.filter(role=User.Role.PUBLISHER).first()
        )
        if not author:
            raise CommandError('Akun user "Penerbit Iwira" tidak ditemukan di database.')

        now = timezone.now()
        created_count = 0
        updated_count = 0

        for idx, item in enumerate(DUMMY_ARTICLES, start=1):
            pub_dt = now - timedelta(days=item['days_ago'])
            article, created = Article.objects.get_or_create(
                slug=item['slug'],
                defaults={
                    'title': item['title'],
                    'category': item['category'],
                    'excerpt': item['excerpt'],
                    'content': item['content'],
                    'author': author,
                    'author_name': author.display_name,
                    'is_published': True,
                    'published_at': pub_dt,
                },
            )
            if not created:
                article.title = item['title']
                article.category = item['category']
                article.excerpt = item['excerpt']
                article.content = item['content']
                article.author = author
                article.author_name = author.display_name
                article.is_published = True
                if not article.published_at:
                    article.published_at = pub_dt

            image_bytes = _generate_cover_bytes(item['title'], item['category'], idx)
            filename = f'dummy-article-{idx:02d}-{item["category"].lower()}.png'
            if article.cover_image:
                article.cover_image.delete(save=False)
            article.cover_image.save(filename, ContentFile(image_bytes), save=False)
            article.save()

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Berhasil memproses {len(DUMMY_ARTICLES)} dummy artikel '
                f'(created={created_count}, updated={updated_count}) dengan penulis "{author.display_name}" (id={author.pk}).'
            )
        )
