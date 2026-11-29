"""Structured public website content and fallback catalog data.

Used cleanly when domain models in apps.catalog, apps.content, and apps.publisher
have not yet been defined in the modeling phase.
"""

BOOKS = [
    {
        'slug': 'metodologi-riset-terapan-ai',
        'title': 'Metodologi Riset Terapan di Era AI',
        'subtitle': 'Panduan Komprehensif Pemanfaatan Kecerdasan Buatan untuk Riset Akademik',
        'category': 'Sains & Teknologi',
        'isbn': '978-623-8891-01-2',
        'e_isbn': '978-623-8891-01-9',
        'author': 'Dr. Hendra Gunawan, M.Kom.',
        'author_slug': 'hendra-gunawan',
        'author_role': 'Dosen & Peneliti Sistem Cerdas',
        'author_bio': 'Akademisi dan peneliti bidang ilmu komputer yang aktif membimbing riset terapan berbasis kecerdasan buatan serta penulisan publikasi bereputasi.',
        'summary': 'Panduan komprehensif bagi dosen, peneliti, dan mahasiswa dalam memanfaatkan AI secara etis dan produktif.',
        'meta_description': 'Buku Metodologi Riset Terapan di Era AI karya Dr. Hendra Gunawan, M.Kom. Terbitan resmi ber-ISBN Penerbit Iwira untuk dosen dan peneliti.',
        'pages': '214',
        'pages_full': 'xii + 214 Halaman',
        'size': '15.5 cm',
        'size_full': '15.5 x 23 cm (Format UNESCO Standar Dikti)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
        'year': '2026',
        'price_print': 'Rp 85.000',
        'price_ebook': 'Rp 55.000',
        'cover': 'public/images/product-image-1.Dqz5fi0L_KRkj7.avif',
        'cover_main': 'public/images/product-image-main-1.DocbQbk7_Zg1lkn.avif',
        'format_note': 'Format Standar: 15.5 x 23 cm (UNESCO) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Pendekatan Praktis Berbasis Riset', 'Memadukan kerangka metodologi ilmiah konvensional dengan alat bantu analisis modern.'),
            ('Etika & Integritas Akademik', 'Membahas batasan penggunaan AI agar tetap patuh pada standar sitasi dan bebas plagiarisme.'),
            ('Memenuhi Standar BKD & KUM Dosen', 'Disusun sesuai panduan penulisan buku referensi dan ajar Kemendikbudristek.'),
        ],
        'chapters': [
            ('Bab 1', 'Paradigma Riset di Era Kecerdasan Buatan', 'Pergeseran metode eksplorasi literatur dan perumusan masalah penelitian.'),
            ('Bab 2', 'Pemetaan Literatur & Manajemen Sitasi Digital', 'Teknik menyusun state of the art yang akurat dan terverifikasi.'),
            ('Bab 3', 'Pengolahan Data Kuantitatif & Kualitatif', 'Validasi instrumen, pembersihan data, dan analisis statistik berbantuan AI.'),
            ('Bab 4', 'Etika Penulisan & Uji Kemiripan Naskah', 'Menjaga orisinalitas karya ilmiah untuk publikasi buku dan jurnal.'),
        ],
    },
    {
        'slug': 'transformasi-kebijakan-publik',
        'title': 'Transformasi Kebijakan Publik Indonesia',
        'subtitle': 'Inovasi Tata Kelola Pemerintahan Daerah Menuju Layanan Publik Adaptif',
        'category': 'Sosial & Humaniora',
        'isbn': '978-623-8891-02-9',
        'e_isbn': '978-623-8891-02-6',
        'author': 'Prof. Ratna Sari Dewi, M.Si.',
        'author_slug': 'ratna-sari-dewi',
        'author_role': 'Guru Besar Administrasi & Kebijakan Publik',
        'author_bio': 'Peneliti senior kebijakan publik dan tata kelola pemerintahan daerah dengan puluhan publikasi nasional dan buku referensi.',
        'summary': 'Analisis mendalam mengenai reformasi birokrasi, digitalisasi layanan publik, dan tata kelola pemerintahan modern.',
        'meta_description': 'Buku Transformasi Kebijakan Publik Indonesia oleh Prof. Ratna Sari Dewi, M.Si. Buku referensi ber-ISBN terbitan Penerbit Iwira.',
        'pages': '248',
        'pages_full': 'x + 248 Halaman',
        'size': '15.5 cm',
        'size_full': '15.5 x 23 cm (Format UNESCO Standar Dikti)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
        'year': '2026',
        'price_print': 'Rp 92.000',
        'price_ebook': 'Rp 60.000',
        'cover': 'public/images/product-image-2.BcjkuUps_EJdLB.avif',
        'cover_main': 'public/images/product-image-main-2.CcfjfBQ9_ZCouPA.avif',
        'format_note': 'Format Standar: 15.5 x 23 cm (UNESCO) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Berbasis Studi Empiris Daerah', 'Menghadirkan studi kasus implementasi SPBE dan pelayanan terpadu satu pintu.'),
            ('Referensi Wajib Mahasiswa & Birokrat', 'Relevan untuk mata kuliah Kebijakan Publik, Ilmu Pemerintahan, dan Administrasi Negara.'),
            ('Legalitas ISBN & KDT Resmi', 'Terdaftar resmi di Perpustakaan Nasional RI untuk pengakuan akademik.'),
        ],
        'chapters': [
            ('Bab 1', 'Dinamika Reformasi Birokrasi Nasional', 'Akar tantangan tata kelola pemerintahan dan kebutuhan inovasi kebijakan.'),
            ('Bab 2', 'Digitalisasi Layanan Publik Terpadu', 'Strategi integrasi data lintas instansi daerah.'),
            ('Bab 3', 'Evaluasi Dampak Kebijakan Berbasis Bukti', 'Indikator keberhasilan dan partisipasi masyarakat sipil.'),
            ('Bab 4', 'Peta Jalan Kebijakan Adaptif', 'Rekomendasi implementatif untuk pemerintah daerah.'),
        ],
    },
    {
        'slug': 'strategi-manajemen-bisnis-umkm',
        'title': 'Strategi Manajemen Bisnis UMKM Berkelanjutan',
        'subtitle': 'Pendekatan Praktis Pengelolaan Keuangan, Pemasaran Digital, dan Ekspansi Usaha',
        'category': 'Ekonomi & Bisnis',
        'isbn': '978-623-8891-03-6',
        'e_isbn': '978-623-8891-03-3',
        'author': 'Budi Santoso, S.E., M.M.',
        'author_slug': 'budi-santoso',
        'author_role': 'Praktisi Bisnis & Dosen Manajemen',
        'author_bio': 'Konsultan pengembangan UMKM dan dosen manajemen strategis yang mendampingi ratusan pelaku usaha lokal naik kelas.',
        'summary': 'Peta jalan praktis bagi pelaku UMKM dalam menata arus kas, branding digital, dan kemitraan rantai pasok.',
        'meta_description': 'Buku Strategi Manajemen Bisnis UMKM Berkelanjutan karya Budi Santoso, S.E., M.M. Panduan praktis usaha terbitan Penerbit Iwira.',
        'pages': '186',
        'pages_full': 'viii + 186 Halaman',
        'size': '14.8 cm',
        'size_full': '14.8 x 21 cm (Format A5 Praktis)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
        'year': '2026',
        'price_print': 'Rp 78.000',
        'price_ebook': 'Rp 49.000',
        'cover': 'public/images/product-image-3.BNT8XmJo_Z2lv2MG.avif',
        'cover_main': 'public/images/product-image-main-3.CZjWzLDc_1vPkhV.avif',
        'format_note': 'Format Standar: 14.8 x 21 cm (A5) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Bahasa Aplikatif & Siap Praktik', 'Dilengkapi template pencatatan arus kas dan perhitungan harga pokok penjualan.'),
            ('Strategi Pemasaran Omnichannel', 'Mengoptimalkan katalog digital, media sosial, dan marketplace lokal.'),
            ('Cocok untuk Pelatihan & Kewirausahaan', 'Ideal sebagai buku ajar kewirausahaan dan pegangan komunitas UMKM.'),
        ],
        'chapters': [
            ('Bab 1', 'Fondasi Bisnis & Validasi Pasar UMKM', 'Menemukan proposisi nilai yang kuat di tengah kompetisi.'),
            ('Bab 2', 'Tata Kelola Keuangan Usaha Sederhana', 'Memisahkan kas pribadi dan kas usaha secara disiplin.'),
            ('Bab 3', 'Branding & Pemasaran Digital Hemat Biaya', 'Membangun kepercayaan pelanggan melalui konten autentik.'),
            ('Bab 4', 'Skalabilitas & Kemitraan Berkelanjutan', 'Langkah memperluas kapasitas produksi dan distribusi.'),
        ],
    },
    {
        'slug': 'menemukan-titik-terang',
        'title': 'Menemukan Titik Terang',
        'subtitle': 'Kumpulan Cerita Pendek Reflektif tentang Perjalanan, Harapan, dan Kemanusiaan',
        'category': 'Fiksi & Sastra',
        'isbn': '978-623-8891-04-3',
        'e_isbn': '978-623-8891-04-0',
        'author': 'Iwira Creative Circle',
        'author_slug': 'iwira-creative-circle',
        'author_role': 'Komunitas Penulis Kreatif Nusantara',
        'author_bio': 'Wadah kolaborasi penulis, penyair, dan pegiat literasi binaan Penerbit Iwira yang berkomitmen menghidupkan karya sastra berkualitas.',
        'summary': 'Merangkum 15 kisah inspiratif tentang perjuangan menemukan secercah harapan di tengah badai kehidupan.',
        'meta_description': 'Buku Menemukan Titik Terang karya Iwira Creative Circle. Antologi cerpen inspiratif ber-ISBN resmi terbitan Penerbit Iwira.',
        'pages': '168',
        'pages_full': 'vi + 168 Halaman',
        'size': '13 cm',
        'size_full': '13 x 19 cm (Format Novel Klasik Nyaman Digenggam)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff Lembut',
        'year': '2026',
        'price_print': 'Rp 68.000',
        'price_ebook': 'Rp 45.000',
        'cover': 'public/images/product-image-4.D9xSELbd_Z1vhsv8.avif',
        'cover_main': 'public/images/product-image-main-4.Bkgr1GB5_JJQIe.avif',
        'format_note': 'Format Standar: 13 x 19 cm (Novel Standar) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Karya Kolaboratif Komunitas Penulis', 'Menghadirkan keberagaman gaya penulisan dan keunikan latar budaya Nusantara.'),
            ('Desain Cover Artistik & Elegan', 'Dilengkapi ilustrasi eksklusif yang memikat dan laminasi sentuhan lembut (soft-touch).'),
            ('Cocok untuk Bacaan Santai & Hadiah', 'Ukuran kompak yang pas dibawa bepergian dan menjadi kado bermakna bagi sahabat.'),
        ],
        'chapters': [
            ('Kisah 1', 'Hujan di Ujung Lorong Kota', 'Tentang pertemuan tak sengaja dua jiwa yang memendam rindu pada tanah kelahiran.'),
            ('Kisah 2', 'Surat yang Terlambat Tiba', 'Refleksi mendalam tentang kata maaf dan penyesalan yang tersimpan di balik laci usang.'),
            ('Kisah 3', 'Lentera di Pesisir Senja', 'Kisah seorang anak nelayan yang bertekad menuntut ilmu melintasi batas samudra.'),
            ('Kisah 4', 'Secangkir Kopi Pukul Empat', 'Dialog hangat seorang kakek dan cucunya tentang rahasia kebahagiaan sederhana.'),
            ('Kisah 5', 'Kembali Menemukan Diri', 'Perjalanan melepaskan ekspektasi semu demi merengkuh kedamaian batin.'),
        ],
    },
    {
        'slug': 'arsitektur-sistem-informasi-kampus',
        'title': 'Arsitektur Sistem Informasi Perguruan Tinggi',
        'subtitle': 'Integrasi Data Akademik, Pembelajaran Daring, dan Tata Kelola TI Berkelanjutan',
        'category': 'Sains & Teknologi',
        'isbn': '978-623-8891-05-0',
        'e_isbn': '978-623-8891-05-7',
        'author': 'Dr. Hendra Gunawan, M.Kom.',
        'author_slug': 'hendra-gunawan',
        'author_role': 'Dosen & Peneliti Sistem Cerdas',
        'author_bio': 'Akademisi dan peneliti bidang ilmu komputer yang aktif membimbing riset terapan berbasis kecerdasan buatan serta penulisan publikasi bereputasi.',
        'summary': 'Rancangan strategis integrasi portal akademik, repositori riset, dan keamanan siber di lingkungan kampus.',
        'meta_description': 'Buku Arsitektur Sistem Informasi Perguruan Tinggi karya Dr. Hendra Gunawan, M.Kom. Buku ajar ber-ISBN terbitan Penerbit Iwira.',
        'pages': '198',
        'pages_full': 'x + 198 Halaman',
        'size': '15.5 cm',
        'size_full': '15.5 x 23 cm (Format UNESCO Standar Dikti)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
        'year': '2026',
        'price_print': 'Rp 89.000',
        'price_ebook': 'Rp 58.000',
        'cover': 'public/images/product-image-main-1.DocbQbk7_Zg1lkn.avif',
        'cover_main': 'public/images/product-image-1.Dqz5fi0L_KRkj7.avif',
        'format_note': 'Format Standar: 15.5 x 23 cm (UNESCO) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Cetak Biru Sistem Akademik Modern', 'Membahas standar interoperabilitas API dan integrasi pelaporan PDDIKTI.'),
            ('Studi Kasus Implementasi Kampus', 'Disertai diagram arsitektur dan daftar periksa audit tata kelola TI.'),
            ('Memenuhi Standar Buku Ajar', 'Dilengkapi capaian pembelajaran dan latihan studi kasus per bab.'),
        ],
        'chapters': [
            ('Bab 1', 'Fondasi Enterprise Architecture Kampus', 'Pemetaan proses bisnis akademik, riset, dan pengabdian masyarakat.'),
            ('Bab 2', 'Integrasi Data & Interoperabilitas', 'Merancang pertukaran data aman antar unit layanan kampus.'),
            ('Bab 3', 'Keamanan Informasi & Privasi Data', 'Penerapan kontrol akses dan proteksi dokumen akademik digital.'),
        ],
    },
    {
        'slug': 'literasi-kewargaan-era-digital',
        'title': 'Literasi Kewargaan & Ruang Publik Digital',
        'subtitle': 'Etika Berjejaring, Ketahanan Informasi, dan Partisipasi Sipil di Indonesia',
        'category': 'Sosial & Humaniora',
        'isbn': '978-623-8891-06-7',
        'e_isbn': '978-623-8891-06-4',
        'author': 'Prof. Ratna Sari Dewi, M.Si.',
        'author_slug': 'ratna-sari-dewi',
        'author_role': 'Guru Besar Administrasi & Kebijakan Publik',
        'author_bio': 'Peneliti senior kebijakan publik dan tata kelola pemerintahan daerah dengan puluhan publikasi nasional dan buku referensi.',
        'summary': 'Kajian sosial-komunikasi tentang membangun ekosistem diskusi publik yang sehat, kritis, dan inklusif.',
        'meta_description': 'Buku Literasi Kewargaan & Ruang Publik Digital karya Prof. Ratna Sari Dewi, M.Si. Terbitan resmi ber-ISBN Penerbit Iwira.',
        'pages': '176',
        'pages_full': 'viii + 176 Halaman',
        'size': '15.5 cm',
        'size_full': '15.5 x 23 cm (Format UNESCO Standar Dikti)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
        'year': '2026',
        'price_print': 'Rp 82.000',
        'price_ebook': 'Rp 52.000',
        'cover': 'public/images/product-image-main-2.CcfjfBQ9_ZCouPA.avif',
        'cover_main': 'public/images/product-image-2.BcjkuUps_EJdLB.avif',
        'format_note': 'Format Standar: 15.5 x 23 cm (UNESCO) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Kajian Interdisipliner Terkini', 'Mengulas ruang publik digital dalam perspektif sosiologi dan kebijakan komunikasi.'),
            ('Disertai Instrumen Literasi Informasi', 'Cocok untuk mata kuliah Komunikasi Publik dan Pemberdayaan Masyarakat.'),
        ],
        'chapters': [
            ('Bab 1', 'Transformasi Ruang Publik Konvensional ke Digital', 'Dinamika partisipasi warga di platform daring.'),
            ('Bab 2', 'Verifikasi Informasi & Ketahanan Literasi', 'Kerangka praktis menangkal misinformasi di komunitas.'),
            ('Bab 3', 'Kolaborasi Kampus dan Komunitas Literasi', 'Model edukasi kewargaan berkelanjutan.'),
        ],
    },
    {
        'slug': 'akuntansi-biaya-usaha-kreatif',
        'title': 'Akuntansi Biaya & Nilai Tambah Industri Kreatif',
        'subtitle': 'Panduan Menghitung HPP, Royalti, dan Break-Even Point untuk Kreator & Penerbit',
        'category': 'Ekonomi & Bisnis',
        'isbn': '978-623-8891-07-4',
        'e_isbn': '978-623-8891-07-1',
        'author': 'Budi Santoso, S.E., M.M.',
        'author_slug': 'budi-santoso',
        'author_role': 'Praktisi Bisnis & Dosen Manajemen',
        'author_bio': 'Konsultan pengembangan UMKM dan dosen manajemen strategis yang mendampingi ratusan pelaku usaha lokal naik kelas.',
        'summary': 'Panduan praktis perencanaan biaya produksi, penentuan harga jual, dan manajemen margin untuk pelaku ekonomi kreatif.',
        'meta_description': 'Buku Akuntansi Biaya & Nilai Tambah Industri Kreatif oleh Budi Santoso, S.E., M.M. Terbitan resmi ber-ISBN Penerbit Iwira.',
        'pages': '164',
        'pages_full': 'viii + 164 Halaman',
        'size': '14.8 cm',
        'size_full': '14.8 x 21 cm (Format A5 Praktis)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff',
        'year': '2026',
        'price_print': 'Rp 74.000',
        'price_ebook': 'Rp 46.000',
        'cover': 'public/images/product-image-main-3.CZjWzLDc_1vPkhV.avif',
        'cover_main': 'public/images/product-image-3.BNT8XmJo_Z2lv2MG.avif',
        'format_note': 'Format Standar: 14.8 x 21 cm (A5) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Simulasi Angka Nyata Industri Penerbitan & Kreatif', 'Menjelaskan struktur biaya POD vs offset secara lugas.'),
            ('Mudah Diikuti Non-Akuntan', 'Menghindari jargon rumit dengan contoh lembar kerja terstruktur.'),
        ],
        'chapters': [
            ('Bab 1', 'Komponen Biaya Tetap dan Variabel', 'Identifikasi biaya pracetak, cetak, dan distribusi.'),
            ('Bab 2', 'Penentuan Harga Jual dan Skema Royalti', 'Menyeimbangkan daya beli pembaca dan keberlanjutan karya.'),
        ],
    },
    {
        'slug': 'jejak-aksara-dari-tepian-kapuas',
        'title': 'Jejak Aksara dari Tepian Kapuas',
        'subtitle': 'Antologi Esai Sastra dan Catatan Perjalanan Penulis Nusantara',
        'category': 'Fiksi & Sastra',
        'isbn': '978-623-8891-08-1',
        'e_isbn': '978-623-8891-08-8',
        'author': 'Iwira Creative Circle',
        'author_slug': 'iwira-creative-circle',
        'author_role': 'Komunitas Penulis Kreatif Nusantara',
        'author_bio': 'Wadah kolaborasi penulis, penyair, dan pegiat literasi binaan Penerbit Iwira yang berkomitmen menghidupkan karya sastra berkualitas.',
        'summary': 'Kumpulan esai liris tentang ingatan kolektif, sungai, kota-kota pesisir, dan perjumpaan budaya di Kalimantan serta Nusantara.',
        'meta_description': 'Buku Jejak Aksara dari Tepian Kapuas oleh Iwira Creative Circle. Antologi esai sastra ber-ISBN terbitan Penerbit Iwira.',
        'pages': '152',
        'pages_full': 'vi + 152 Halaman',
        'size': '13 cm',
        'size_full': '13 x 19 cm (Format Novel Klasik Nyaman Digenggam)',
        'paper': 'Bookpaper 72 GSM / Art Carton 260 GSM Doff Lembut',
        'year': '2026',
        'price_print': 'Rp 65.000',
        'price_ebook': 'Rp 42.000',
        'cover': 'public/images/product-image-main-4.Bkgr1GB5_JJQIe.avif',
        'cover_main': 'public/images/product-image-4.D9xSELbd_Z1vhsv8.avif',
        'format_note': 'Format Standar: 13 x 19 cm (Novel Standar) | Bookpaper 72 GSM Premium',
        'highlights': [
            ('Kekayaan Perspektif Lokal Nusantara', 'Mengangkat narasi tepian sungai dan tradisi literasi daerah.'),
            ('Tata Letak Elegan dan Nyaman Dibaca', 'Menggunakan tipografi klasik berstandar grafika Penerbit Iwira.'),
        ],
        'chapters': [
            ('Bagian 1', 'Senja di Dermaga Kayu', 'Catatan awal perjumpaan suara dan cerita rakyat pesisir.'),
            ('Bagian 2', 'Merawat Ingatan Lewat Buku', 'Mengapa kisah daerah layak dibukukan dengan legalitas resmi.'),
        ],
    },
]

AUTHORS = [
    {
        'slug': 'hendra-gunawan',
        'name': 'Dr. Hendra Gunawan, M.Kom.',
        'specialty': 'Sains & Teknologi',
        'affiliation': 'Dosen & Peneliti Sistem Cerdas',
        'bio': 'Akademisi dan peneliti bidang ilmu komputer yang berfokus pada metodologi riset terapan dan pemanfaatan AI secara etis di perguruan tinggi.',
        'avatar': 'public/images/photo-1507003211169-0a1dd7228f2d_Z1opg3V.webp',
        'books_count': 2,
    },
    {
        'slug': 'ratna-sari-dewi',
        'name': 'Prof. Ratna Sari Dewi, M.Si.',
        'specialty': 'Sosial & Humaniora',
        'affiliation': 'Guru Besar Kebijakan Publik',
        'bio': 'Peneliti senior administrasi negara dan reformasi birokrasi daerah yang telah melahirkan berbagai buku referensi kebijakan publik.',
        'avatar': 'public/images/photo-1573496359142-b8d87734a5a2_1ettlE.webp',
        'books_count': 2,
    },
    {
        'slug': 'budi-santoso',
        'name': 'Budi Santoso, S.E., M.M.',
        'specialty': 'Ekonomi & Bisnis',
        'affiliation': 'Praktisi & Konsultan UMKM',
        'bio': 'Pengajar manajemen strategis dan pendamping UMKM yang aktif menulis panduan praktis pengelolaan usaha dan pemasaran digital.',
        'avatar': 'public/images/photo-1500648767791-00dcc994a43e_Z1GnFOU.webp',
        'books_count': 2,
    },
    {
        'slug': 'iwira-creative-circle',
        'name': 'Iwira Creative Circle',
        'specialty': 'Fiksi & Sastra',
        'affiliation': 'Komunitas Penulis Penerbit Iwira',
        'bio': 'Kolektif penulis, cerpenis, dan pegiat literasi binaan Penerbit Iwira yang memproduksi karya antologi dan sastra populer Nusantara.',
        'avatar': 'public/images/photo-1534528741775-53994a69daeb_Z2upsQP.webp',
        'books_count': 2,
    },
]

ANNOUNCEMENTS = [
    {
        'slug': 'penerimaan-naskah-buku-ajar-monograf-2026',
        'legacy_slugs': ['post-3'],
        'title': 'Penerimaan Naskah Buku Ajar, Monograf & Konversi Karya Ilmiah Periode 2026',
        'excerpt': 'Redaksi Penerbit Iwira membuka pengajuan naskah reguler dan jalur cepat bagi dosen serta peneliti dengan fasilitas pengurusan ISBN dan KDT resmi.',
        'meta_description': 'Pengumuman penerimaan naskah buku ajar, monograf, dan konversi disertasi di Penerbit Iwira tahun 2026 lengkap dengan ISBN resmi Perpusnas RI.',
        'date': '20 November 2026',
        'category': 'Pengumuman Redaksi',
        'read_time': '4 menit baca',
        'image': 'public/images/post-3.DBR9zkA__VmNYH.avif',
        'author_name': 'Tim Redaksi Iwira',
        'author_role': 'Dewan Redaksi PT Iwira Media Solusi',
        'author_avatar': 'public/images/anna.DKqT6LjU_1lW4T5.avif',
        'is_featured': True,
        'paragraphs': [
            'Penerbit Iwira (PT Iwira Media Solusi) resmi membuka panggilan pengajuan naskah buku ajar, buku referensi, monograf, serta layanan konversi tesis dan disertasi untuk periode terbit tahun 2026.',
            'Seluruh naskah yang masuk akan menjalani telaah kelayakan awal secara gratis maksimal 3 hari kerja, mencakup pengecekan anatomi buku sesuai standar Dikti dan verifikasi orisinalitas naskah.',
            'Penulis yang lolos evaluasi akan menerima Letter of Acceptance (LoA) resmi serta pendampingan menyeluruh mulai dari penyuntingan EYD/PUEBI, tata letak standar UNESCO, desain sampul, hingga registrasi ISBN dan KDT ke Perpustakaan Nasional RI.',
        ],
    },
    {
        'slug': 'panduan-mengubah-tesis-disertasi-jadi-buku-referensi',
        'legacy_slugs': ['post-1'],
        'title': 'Panduan Praktis Mengubah Tesis & Disertasi Menjadi Buku Referensi Ber-ISBN',
        'excerpt': 'Langkah sistematis merestrukturisasi bab karya ilmiah agar layak terbit sebagai buku referensi berstandar Dikti.',
        'meta_description': 'Panduan lengkap konversi tesis dan disertasi menjadi buku referensi ber-ISBN resmi sesuai standar BKD dan KUM Dikti di Penerbit Iwira.',
        'date': '15 November 2026',
        'category': 'Panduan Akademik',
        'read_time': '5 menit baca',
        'image': 'public/images/post-1.BI8NM3Uo_19CKy4.avif',
        'author_name': 'Jacob',
        'author_role': 'Editor Senior Penerbit Iwira',
        'author_avatar': 'public/images/jacob.BfQgWSmi_Z2br05N.avif',
        'is_featured': False,
        'paragraphs': [
            'Banyak hasil penelitian dosen dan mahasiswa pascasarjana hanya tersimpan di repositori kampus. Padahal, dengan konversi yang tepat, tesis maupun disertasi dapat diterbitkan menjadi buku referensi atau monograf ber-ISBN yang bernilai KUM tinggi.',
            'Langkah pertama adalah mengubah gaya bahasa laporan penelitian yang kaku menjadi alur paparan konseptual yang mengalir. Bab metode penelitian dan tinjauan pustaka dapat diringkas atau diintegrasikan menjadi latar teori yang lebih komunikatif.',
            'Tim editorial Penerbit Iwira mendampingi penulis mulai dari penyuntingan substansi, uji kemiripan naskah, tata letak standar UNESCO (15,5 x 23 cm), hingga pengurusan ISBN dan KDT resmi ke Perpustakaan Nasional RI.',
        ],
    },
    {
        'slug': 'syarat-isbn-dan-kdt-resmi-perpusnas-2026',
        'legacy_slugs': ['post-2'],
        'title': 'Memahami Syarat ISBN & KDT Resmi Perpustakaan Nasional RI Tahun 2026',
        'excerpt': 'Dokumen apa saja yang wajib disiapkan penulis sebelum mengajukan permohonan ISBN dan Katalog Dalam Terbitan.',
        'meta_description': 'Informasi syarat pengajuan ISBN dan Katalog Dalam Terbitan (KDT) Perpustakaan Nasional RI terbaru tahun 2026 bersama Penerbit Iwira.',
        'date': '10 November 2026',
        'category': 'Legalitas & ISBN',
        'read_time': '4 menit baca',
        'image': 'public/images/post-2.D_u0v5R3_ZtqMX.avif',
        'author_name': 'Brad',
        'author_role': 'Koordinator Layanan ISBN',
        'author_avatar': 'public/images/brad.DxbZHamT_Z21vKRR.avif',
        'is_featured': False,
        'paragraphs': [
            'ISBN (International Standard Book Number) adalah identitas unik sebuah buku yang diterbitkan oleh penerbit resmi terdaftar di Perpustakaan Nasional RI. Keberadaan ISBN memastikan buku diakui secara legal baik di perpustakaan maupun pemenuhan BKD dosen.',
            'Sebelum pengajuan, naskah wajib memiliki halaman preliminer lengkap: halaman judul, halaman hak cipta (copyright), kata pengantar, daftar isi, dan sinopsis belakang cover, serta surat pernyataan keaslian karya.',
            'Di PT Iwira Media Solusi, seluruh proses administrasi pengajuan ISBN dan pembuatan Katalog Dalam Terbitan (KDT) ditangani satu pintu sehingga penulis dapat fokus pada kualitas isi karya.',
        ],
    },
    {
        'slug': 'print-on-demand-vs-cetak-offset-hemat-biaya',
        'legacy_slugs': [],
        'title': 'Print on Demand (POD) vs Cetak Offset: Memilih Skema Cetak yang Hemat Biaya',
        'excerpt': 'Mengenal kelebihan teknologi cetak sesuai permintaan untuk penulis pemula dan dosen pengampu mata kuliah.',
        'meta_description': 'Perbandingan cetak Print on Demand (POD) dan cetak offset di Penerbit Iwira agar pengadaan buku ajar dan karya mandiri lebih efisien.',
        'date': '02 November 2026',
        'category': 'Produksi & Cetak',
        'read_time': '6 menit baca',
        'image': 'public/images/hero-book-mockup.DJSnIKY5_Z8h3ks.webp',
        'author_name': 'Anna',
        'author_role': 'Manajer Produksi Grafika',
        'author_avatar': 'public/images/anna.DKqT6LjU_1lW4T5.avif',
        'is_featured': False,
        'paragraphs': [
            'Dulu, menerbitkan buku menuntut modal cetak awal yang besar karena mesin offset baru ekonomis pada oplah ratusan hingga ribuan eksemplar. Kini, teknologi Print on Demand (POD) memungkinkan penulis mencetak mulai dari 10-25 eksemplar dengan kualitas ketajaman setara offset.',
            'Skema POD sangat ideal untuk buku ajar kelas terbatas, monograf penelitian, maupun antologi komunitas yang tidak ingin menanggung risiko stok menumpuk di gudang.',
            'Ketika permintaan meningkat—misalnya untuk distribusi toko buku atau pengadaan kampus skala besar—cetakan dapat langsung ditingkatkan ke skema offset agar biaya per eksemplar semakin efisien.',
        ],
    },
    {
        'slug': 'kemitraan-penerbitan-perguruan-tinggi-dan-lp2m',
        'legacy_slugs': [],
        'title': 'Program Kemitraan Penerbitan Buku Ajar bagi Program Studi & LP2M Perguruan Tinggi',
        'excerpt': 'Skema kerja sama kelembagaan untuk mempercepat publikasi buku ajar dosen, prosiding, dan seri monograf riset kampus.',
        'meta_description': 'Pengumuman program kemitraan resmi penerbitan buku ajar dan monograf bersama perguruan tinggi dan LP2M oleh PT Iwira Media Solusi.',
        'date': '25 Oktober 2026',
        'category': 'Pengumuman Program',
        'read_time': '5 menit baca',
        'image': 'public/images/hero-book-mockup.DJSnIKY5_Z1OWXO4.avif',
        'author_name': 'Tim Redaksi Iwira',
        'author_role': 'Divisi Kemitraan Akademik',
        'author_avatar': 'public/images/brad.DxbZHamT_Z21vKRR.avif',
        'is_featured': False,
        'paragraphs': [
            'PT Iwira Media Solusi membuka kerja sama kelembagaan (MoU) dengan fakultas, program studi, serta Lembaga Penelitian dan Pengabdian kepada Masyarakat (LP2M) di seluruh Indonesia.',
            'Melalui skema kemitraan ini, perguruan tinggi memperoleh alur penelaahan prioritas, penyeragaman template buku ajar berbasis RPS, pendampingan HKI hak cipta Kemenkumham RI, serta pelaporan serah simpan karya cetak ke Perpustakaan Nasional dan Daerah.',
            'Institusi yang ingin menjadwalkan presentasi program penerbitan dapat menghubungi redaksi melalui halaman Kontak & Konsultasi.',
        ],
    },
]

# Backward-compatible alias for any callers importing ARTICLES
ARTICLES = ANNOUNCEMENTS

HOME_PAGE_DATA = {
    'page_slug': 'beranda',
    'meta_title': 'Penerbit Iwira | Penerbit Buku Resmi Ber-ISBN & Solusi Penerbitan PT Iwira Media Solusi',
    'meta_description': (
        'Penerbit Iwira (PT Iwira Media Solusi) adalah mitra penerbitan buku ber-ISBN resmi '
        'untuk dosen, akademisi, dan penulis umum. Layanan editing, layout UNESCO, HKI, POD, dan distribusi.'
    ),
    'promo_banner': {
        'enabled': False,
        'text': 'Panggilan Penulis & Dosen! Dapatkan diskon 15% untuk paket penerbitan buku ajar & monograf ber-ISBN periode ini.',
        'cta_label': 'Konsultasi Naskah Gratis',
        'cta_url_name': 'public:contact',
    },
    'hero': {
        'title_prefix': 'PT ',
        'title_highlight': 'Iwira',
        'title_suffix': ' Media Solusi',
        'subtitle': 'Penerbit buku ber-ISBN resmi, dipercaya akademisi dan penulis.',
        'primary_cta_label': 'Katalog Buku',
        'primary_cta_url_name': 'public:books',
        'secondary_cta_label': 'Panduan Penulis',
        'secondary_cta_url_name': 'public:author_guide',
        'badge_count': '7k+',
        'rating_score': '4.9',
        'rating_max': '5.0',
        'trust_prefix': 'Penerbit ',
        'trust_highlight': 'Terpercaya',
        'trust_suffix': ' Dosen & Penulis',
        'avatars': [
            'public/images/photo-1534528741775-53994a69daeb_Z2upsQP.webp',
            'public/images/photo-1507003211169-0a1dd7228f2d_Z1opg3V.webp',
            'public/images/photo-1573496359142-b8d87734a5a2_1ettlE.webp',
            'public/images/photo-1500648767791-00dcc994a43e_Z1GnFOU.webp',
        ],
        'image': 'public/images/hero-book-mockup.DJSnIKY5_Z1OWXO4.avif',
        'image_alt': 'Koleksi buku terbitan ber-ISBN dari Penerbit Iwira - PT Iwira Media Solusi',
    },
    'features': {
        'heading': 'Mengapa Memilih Penerbit Iwira?',
        'subheading': (
            'PT Iwira Media Solusi menghadirkan solusi penerbitan satu pintu (one-stop publishing) '
            'yang mengutamakan legalitas, estetika artistik, ketepatan waktu, dan integritas akademik.'
        ),
        'items': [
            {
                'icon': 'verified',
                'title': 'Legalitas ISBN & KDT Resmi Perpusnas',
                'description': (
                    'Setiap karya didaftarkan secara resmi ke Perpustakaan Nasional RI, lengkap dengan '
                    'Katalog Dalam Terbitan (KDT) dan barcode terverifikasi untuk syarat portofolio BKD/KUM dosen.'
                ),
            },
            {
                'icon': 'editorial',
                'title': 'Tim Redaksi & Artistik Berpengalaman',
                'description': (
                    'Naskah Anda ditangani oleh editor bersertifikat, penata letak (layouter) standar UNESCO, '
                    'dan desainer cover profesional yang menjaga mutu substansi karya Anda.'
                ),
            },
            {
                'icon': 'print',
                'title': 'Fleksibilitas Skema Cetak (POD & Offset)',
                'description': (
                    'Cetak sesuai kebutuhan mulai dari oplah terbatas Print-on-Demand (POD) hingga cetak '
                    'massal ribuan eksemplar dengan mutu cetak prima dan harga kompetitif.'
                ),
            },
            {
                'icon': 'copyright',
                'title': 'Proteksi Hak Cipta & Pendaftaran HKI',
                'description': (
                    'Hak cipta karya 100% tetap milik penulis. Kami juga memfasilitasi pendaftaran hak cipta '
                    'resmi ke Kemenkumham RI demi perlindungan aset intelektual Anda.'
                ),
            },
        ],
    },
    'publishing_paths': {
        'heading_prefix': 'Pilih Jalur Penerbitan yang ',
        'heading_highlight': 'Tepat untuk Karya Anda',
        'tabs': [
            {
                'num': 1,
                'icon': 'print',
                'title': 'Buku Akademik, Ajar & Monograf',
                'description': (
                    'Standar penyusunan sesuai panduan Dikti, lengkap dengan glosarium, evaluasi, indeks, '
                    'dan konversi dari laporan penelitian/tesis/disertasi untuk syarat BKD & kenaikan jabatan fungsional (KUM).'
                ),
                'image': 'public/images/author-1.DqZIaHwR_PFU5V.avif',
                'image_alt': 'Buku ajar dan monograf akademik berstandar Dikti',
                'image_classes': 'shadow-xl aspect-video object-cover lg:aspect-square shadow-neutral-200 rounded-xl dark:shadow-neutral-900/[.2]',
            },
            {
                'num': 2,
                'icon': 'verified',
                'title': 'Konversi Disertasi & Tesis',
                'description': (
                    'Mengubah karya ilmiah yang kaku menjadi buku bacaan ilmiah bernilai akademis tinggi '
                    'dan mudah dipahami publik dengan sentuhan parafrase, restrukturisasi bab, dan uji bebas plagiarisme.'
                ),
                'image': 'public/images/author-2.Ck0Kgrdh_1XvFh.avif',
                'image_alt': 'Layanan konversi hasil riset menjadi buku referensi',
                'image_classes': 'shadow-xl aspect-video object-contain bg-neutral-300 dark:bg-neutral-600 p-3 lg:object-cover lg:aspect-square shadow-neutral-200 rounded-xl dark:shadow-neutral-900/[.2]',
            },
            {
                'num': 3,
                'icon': 'editorial',
                'title': 'Buku Populer, Bisnis & Fiksi',
                'description': (
                    'Sentuhan bahasa komunikatif, layout yang ramah mata, dan desain cover memikat untuk novel, '
                    'kumpulan cerpen, puisi, memoar, maupun buku pengembangan diri dengan kebebasan hak cipta penuh.'
                ),
                'image': 'public/images/author-3.CyNK7vkE_ggMYy.avif',
                'image_alt': 'Penerbitan buku fiksi, puisi, dan pengembangan diri',
                'image_classes': 'shadow-xl aspect-video object-cover lg:aspect-square shadow-neutral-200 rounded-xl dark:shadow-neutral-900/[.2]',
            },
        ],
    },
    'faq_section': {
        'title_line1': 'Pertanyaan Umum',
        'title_line2': 'Seputar Penerbitan',
        'subtitle': 'Temukan jawaban cepat seputar legalitas ISBN, waktu penerbitan, hak cipta, dan proses cetak di Penerbit Iwira.',
        'items': [
            {
                'num': 1,
                'question': 'Berapa lama estimasi waktu penerbitan buku dari naskah masuk hingga terbit fisik?',
                'answer': (
                    'Rata-rata proses penerbitan reguler memerlukan waktu 14 hingga 25 hari kerja, '
                    'tergantung kelengkapan naskah dan antrean validasi ISBN di Perpustakaan Nasional RI. '
                    'Kami juga menyediakan jalur express bagi kebutuhan mendesak pelaporan BKD/KUM.'
                ),
            },
            {
                'num': 2,
                'question': 'Apakah hak cipta naskah tetap milik penulis?',
                'answer': (
                    'Ya, 100% hak cipta atas karya tulis sepenuhnya berada di tangan penulis. '
                    'Penerbit Iwira hanya bertindak sebagai mitra fasilitator penerbitan, tata letak, '
                    'pengurusan legalitas, dan pencetakan.'
                ),
            },
            {
                'num': 3,
                'question': 'Apakah naskah yang belum rapi bisa dibantu diedit dan dilayout?',
                'answer': (
                    'Tentu saja. Seluruh paket penerbitan kami sudah mencakup layanan copy editing, '
                    'perapian tata bahasa EYD/PUEBI, serta tata letak (layout) interior profesional berstandar UNESCO.'
                ),
            },
            {
                'num': 4,
                'question': 'Bisakah menerbitkan buku dalam jumlah sedikit (misalnya 10-25 eksemplar)?',
                'answer': (
                    'Sangat bisa! Berkat teknologi Print on Demand (POD) modern beresolusi tinggi, '
                    'Anda tidak diwajibkan mencetak ratusan eksemplar di awal sehingga biaya penerbitan jauh lebih hemat dan terjangkau.'
                ),
            },
            {
                'num': 5,
                'question': 'Apakah Penerbit Iwira berbadan hukum resmi dan terdaftar di Perpusnas?',
                'answer': (
                    'Betul. Penerbit Iwira bernaung resmi di bawah badan hukum PT Iwira Media Solusi '
                    'dengan NIB terdaftar dan tercatat sebagai penerbit resmi di Perpustakaan Nasional Republik Indonesia.'
                ),
            },
            {
                'num': 6,
                'question': 'Bagaimana alur pengiriman naskah ke redaksi?',
                'answer': (
                    'Anda cukup mengunggah draf naskah dalam format Microsoft Word (.doc/.docx) melalui '
                    'formulir di halaman Kontak atau kirimkan via WhatsApp/email redaksi untuk penelaahan awal tanpa dipungut biaya.'
                ),
            },
        ],
    },
    'cta_section': {
        'heading': 'Siap Mengabadikan Gagasan Anda Menjadi Buku yang Berdaya Ubah?',
        'subheading': (
            'Jangan biarkan naskah berharga Anda tersimpan di laci komputer. '
            'Konsultasikan rencana penerbitan Anda bersama tim profesional PT Iwira Media Solusi sekarang juga.'
        ),
        'button_label': 'Kontak Kami',
        'button_url_name': 'public:contact',
    },
}

ABOUT_PAGE_DATA = {
    'page_slug': 'tentang-kami',
    'meta_title': 'Tentang Penerbit Iwira | PT Iwira Media Solusi - Integritas Penerbitan Nasional',
    'meta_description': (
        'Profil PT Iwira Media Solusi (Penerbit Iwira): visi misi, legalitas badan usaha dan keanggotaan '
        'Perpustakaan Nasional RI, serta nilai inti layanan penerbitan buku ber-ISBN.'
    ),
    'title': 'Profil Penerbit PT Iwira Media Solusi',
    'lead': 'Menjembatani ilmu pengetahuan dari ruang akademis dan kreativitas penulis agar berdaya guna bagi peradaban masyarakat Indonesia.',
    'intro_paragraphs': [
        (
            'Didirikan dengan semangat memajukan iklim literasi dan publikasi ilmiah di tanah air, '
            'PT Iwira Media Solusi bertransformasi menjadi perusahaan media, penerbitan, dan penyedia solusi '
            'percetakan terpadu. Melalui lini brand Penerbit Iwira, kami mendedikasikan diri untuk memberikan kemudahan bagi '
            'akademisi, peneliti, guru, sastrawan, dan institusi untuk menerbitkan buku dengan standar kualitas percetakan tinggi dan '
            'kepatuhan hukum yang solid.'
        ),
        (
            'Kami mengusung filosofi "Menemani Setiap Gagasan, Menerbitkan Setiap Karya". '
            'Kami memahami bahwa setiap manuskrip adalah buah pemikiran berharga yang memerlukan penanganan profesional, '
            'mulai dari proses penyuntingan teks, penataan tata letak standar internasional (UNESCO), perancangan sampul artistik, '
            'hingga legalitas resmi pendaftaran ISBN di Perpustakaan Nasional RI dan perlindungan Hak Kekayaan Intelektual (HKI).'
        ),
    ],
    'vision': (
        '"Menjadi perusahaan penerbitan terdepan di Indonesia yang andal, inovatif, dan berintegritas tinggi '
        'dalam mendiseminasikan ilmu pengetahuan dan karya sastra yang mencerahkan bangsa."'
    ),
    'missions': [
        'Menyediakan layanan penerbitan buku akademik dan umum yang mudah, transparan, dan berstandar internasional.',
        'Mendampingi para dosen dan peneliti dalam menyebarluaskan hasil riset menjadi buku yang bernilai tambah bagi pembelajaran dan jenjang karier.',
        'Memanfaatkan teknologi percetakan mutakhir guna menghasilkan produk buku berkualitas tinggi dengan harga yang terjangkau.',
        'Menjunjung tinggi etika hak kekayaan intelektual (HKI) serta kepuasan para penulis dan pembaca.',
    ],
    'legal_intro': (
        'Sebagai bukti kesungguhan dan profesionalitas kami dalam melayani dunia pendidikan dan kepenulisan nasional, '
        'seluruh kegiatan usaha beroperasi di bawah payung hukum yang sah dan terverifikasi secara resmi:'
    ),
    'legal_items': [
        ('Nama Badan Usaha', 'PT Iwira Media Solusi'),
        ('Brand Penerbit', 'Penerbit Iwira'),
        ('Nomor Induk Berusaha (NIB)', 'Terdaftar Resmi di OSS Republik Indonesia'),
        ('Status Keanggotaan', 'Penerbit Terdaftar di Sistem Perpustakaan Nasional RI (KDT & ISBN)'),
        ('Klasifikasi Usaha (KBLI)', 'Aktivitas Penerbitan Buku, Percetakan Umum, Desain Komunikasi Visual, & Portal Informasi'),
    ],
    'core_values_intro': (
        'Empat pilar utama yang menjadi pedoman tim redaksi, editor, dan manajemen kami dalam setiap kerja sama penerbitan:'
    ),
    'core_values': [
        ('Integritas', 'Kejujuran penuh dalam proses royalti, transparansi biaya cetak, serta kepatuhan mutlak terhadap undang-undang hak cipta dan kekayaan intelektual.'),
        ('Akurasi & Kualitas', 'Ketelitian proses redaksional, standardisasi tata letak UNESCO, dan estetika visual prima pada setiap eksemplar buku yang diterbitkan.'),
        ('Kolaboratif', 'Memposisikan setiap akademisi dan penulis sebagai mitra sejajar yang didampingi intensif dari draf mentah hingga buku fisik beredar luas.'),
        ('Aksesibilitas', 'Menghadirkan kemudahan jalur distribusi multi-kanal melalui toko online, jaringan toko buku rekanan, hingga katalog edisi digital (e-book).'),
    ],
    'partnership_title': 'Kemitraan Jangka Panjang:',
    'partnership_text': (
        'Kami membuka ruang seluas-luasnya untuk berkolaborasi dengan institusi perguruan tinggi, lembaga penelitian, '
        'kementerian, asosiasi profesi, serta komunitas literasi independen dalam mewujudkan karya buku berkualitas tinggi bagi generasi bangsa.'
    ),
    'related_heading': 'Eksplorasi Solusi Penerbitan Iwira',
    'related_subheading': 'Pelajari lebih lanjut paket penerbitan, jelajahi katalog pustaka, atau konsultasikan draf naskah Anda.',
    'related_links': [
        {
            'badge': 'Layanan',
            'title': 'Layanan & Paket Penerbitan',
            'description': 'Pilihan paket terbit buku ajar, monograf, self-publishing, jasa layout, dan pengurusan ISBN resmi.',
            'url_name': 'public:services',
        },
        {
            'badge': 'Katalog',
            'title': 'Katalog Buku Terbitan',
            'description': 'Eksplorasi koleksi buku bidang sains, teknologi, humaniora, hingga karya sastra pilihan.',
            'url_name': 'public:books',
        },
        {
            'badge': 'Kontak',
            'title': 'Konsultasi Redaksi & Kontak',
            'description': 'Konsultasikan naskah Anda langsung bersama tim redaksi PT Iwira Media Solusi via WhatsApp atau formulir.',
            'url_name': 'public:contact',
        },
    ],
}

SERVICES_PAGE_DATA = {
    'page_slug': 'layanan',
    'meta_title': 'Layanan Penerbitan Buku & Jasa Cetak Ber-ISBN | Penerbit Iwira',
    'meta_description': (
        'Layanan penerbitan buku akademik, buku ajar, monograf, konversi tesis/disertasi, self-publishing, '
        'editing, layout UNESCO, desain sampul, HKI, dan ISBN resmi Perpusnas RI.'
    ),
    'title': 'PT Iwira Media Solusi - Solusi Penerbitan Menyeluruh untuk Naskah Anda',
    'lead': (
        'Jangan biarkan ide dan konsep Anda hanya menjadi tumpukan draf di laptop, ubah menjadi buku ber-ISBN yang siap edar. '
        'Pilih paket layanan yang paling sesuai dengan kebutuhan akademis atau kepenulisan Anda.'
    ),
    'intro': (
        'Penerbit Iwira menyediakan ekosistem terpadu untuk mendampingi setiap tahapan penerbitan buku Anda. '
        'Mulai dari penyesuaian gaya selingkung, tata letak standar UNESCO, pengurusan ISBN resmi di Perpustakaan Nasional RI, '
        'proteksi HKI Kemenkumham, hingga pencetakan berpresisi tinggi.'
    ),
    'pillars_heading': 'Empat Pilar Layanan Utama',
    'pillars_subheading': (
        'Setiap naskah memiliki karakteristik dan target pembaca yang unik. '
        'Kami menyesuaikan perlakuan redaksional sesuai tujuan penerbitan Anda.'
    ),
    'pillars': [
        {
            'badge': 'Akademisi & Peneliti',
            'title': '1. Penerbitan Buku Akademik (Ajar, Monograf, & Referensi)',
            'subtitle': 'Khusus dosen, pengajar, peneliti, dan mahasiswa pascasarjana.',
            'features': [
                'Penyesuaian struktur buku berbasis RPS (Rencana Pembelajaran Semester) dan panduan Dikti.',
                'Dilengkapi ISBN resmi, E-ISBN, KDT, Barcode, dan Surat Bukti Terbit Resmi dari penerbit untuk klaim BKD/KUM.',
                'Opsi penulisan kata pengantar dari pimpinan fakultas atau promotor riset.',
                'Pengiriman eksemplar wajib serah simpan ke Perpustakaan Nasional dan Perpustakaan Daerah (Sesuai UU No. 13 Tahun 2018).',
            ],
        },
        {
            'badge': 'Konversi Karya Ilmiah',
            'title': '2. Jasa Konversi Tesis & Disertasi Menjadi Buku',
            'subtitle': 'Mengubah laporan penelitian dan karya ilmiah kaku menjadi buku referensi/monograf bernilai akademis tinggi dan mudah dipahami publik.',
            'features': [
                'Penyesuaian bahasa akademis teknis menjadi bahasa buku teks yang renyah (paraphrasing & restrukturisasi bab).',
                'Penghapusan bab-bab administratif laporan penelitian yang tidak relevan untuk buku edar komersial.',
                'Pengecekan similarity index (Turnitin) untuk menjamin keaslian naskah bebas dari indikasi plagiarisme.',
            ],
        },
        {
            'badge': 'Penulis Populer & Komunitas',
            'title': '3. Paket Self-Publishing Komunitas & Penulis Umum',
            'subtitle': 'Penulis fiksi (novel, antologi cerpen, kumpulan puisi) serta penulis non-fiksi populer (pengembangan diri, memoar, sejarah lokal).',
            'features': [
                'Kebebasan menentukan desain cover, ilustrasi, dan format ukuran buku sesuai visi penulis.',
                'Hak cipta 100% mutlak milik penulis tanpa ikatan kontrak eksklusif yang membatasi.',
                'Hak penjualan dan distribusi sepenuhnya di tangan penulis dengan margin royalti maksimal.',
                'Fasilitas promosi dan display di etalase media sosial serta katalog online resmi Penerbit Iwira.',
            ],
        },
        {
            'badge': 'Layanan Ala Carte',
            'title': '4. Layanan Redaksional & Pra-Cetak Mandiri',
            'subtitle': 'Solusi fleksibel bagi Anda yang hanya membutuhkan bantuan teknis redaksional tertentu.',
            'features': [
                'Jasa Proofreading & Copyediting: Koreksi ejaan, tanda baca, efektivitas kalimat sesuai kaidah EYD/PUEBI.',
                'Jasa Tata Letak Interior (Layout): Penataan tipografi indah dengan standar industri grafika UNESCO (Adobe InDesign).',
                'Jasa Desain Sampul (Cover Art): Desain sampul profesional yang menjual dengan 2-3 alternatif konsep visual siap revisi.',
                'Pendaftaran HKI Hak Cipta: Pengurusan surat pencatatan ciptaan resmi dari Ditjen KI Kemenkumham RI secara cepat dan terverifikasi.',
            ],
        },
    ],
    'workflow_heading': 'Alur Menerbitkan Buku Cepat & Transparan',
    'workflow_subheading': '5 langkah terstruktur dari penerimaan naskah hingga buku siap didistribusikan.',
    'workflow_steps': [
        (1, 'Pengiriman Draf Naskah', 'Kirimkan berkas naskah lengkap dalam format .docx melalui formulir kontak online atau kirim langsung ke WhatsApp redaksi.'),
        (2, 'Review Redaksi & Penawaran', 'Tim redaksi menelaah kesiapan naskah, memberikan estimasi waktu pengerjaan, dan merekomendasikan paket terbit yang paling sesuai.'),
        (3, 'Penyuntingan & Desain Sampul', 'Proses copyediting, penataan tata letak interior (layout UNESCO), serta pembuatan 2-3 alternatif konsep desain sampul buku.'),
        (4, 'Registrasi ISBN & Approval Cetak', 'Pengajuan nomor ISBN & KDT ke Perpustakaan Nasional RI, diikuti pengesahan draf cetak akhir (dummy approval) oleh penulis.'),
        (5, 'Cetak Presisi & Pengiriman', 'Buku dicetak dengan mesin grafika berstandar tinggi, dikemas rapi, dan dikirimkan langsung ke alamat penulis serta didistribusikan.'),
    ],
    'faq_heading': 'Pertanyaan yang Sering Diajukan (FAQ)',
    'faq_subheading': 'Informasi penting mengenai hak cipta, legalitas, dan ketentuan pencetakan.',
    'faqs': [
        ('Berapa lama estimasi waktu penerbitan buku dari naskah masuk hingga terbit fisik?', 'Rata-rata proses pengerjaan membutuhkan waktu 14 hingga 25 hari kerja, tergantung kelengkapan naskah dan antrean validasi ISBN di Perpustakaan Nasional RI.'),
        ('Apakah hak cipta buku tetap milik penulis?', 'Ya, 100% hak cipta atas karya tulis sepenuhnya berada di tangan penulis. Penerbit Iwira hanya bertindak sebagai fasilitator penerbitan, legalitas, dan pencetakan.'),
        ('Apakah naskah yang belum rapi bisa dibantu diedit dan dilayout?', 'Tentu. Setiap paket penerbitan kami sudah mencakup layanan copyediting, perapian tanda baca dan tata bahasa sesuai EYD/PUEBI, serta layout interior profesional.'),
        ('Bisakah mencetak buku dalam jumlah sedikit (Print-on-Demand)?', 'Sangat bisa! Kami menyediakan teknologi Print on Demand (POD) berkualitas tinggi sehingga Anda fleksibel mencetak mulai dari 10 eksemplar tanpa harus menanggung biaya cetak massal.'),
    ],
    'related_heading': 'Eksplorasi Halaman Terkait',
    'related_subheading': 'Kenali profil korporasi kami, jelajahi katalog buku terbitan, atau hubungi kontak redaksi langsung.',
    'related_links': [
        {
            'badge': 'Profil',
            'title': 'Tentang Penerbit Iwira',
            'description': 'Kenali profil korporasi, legalitas resmi PT Iwira Media Solusi, visi misi, dan rekam jejak kami.',
            'url_name': 'public:about',
        },
        {
            'badge': 'Katalog',
            'title': 'Katalog Buku Terbitan',
            'description': 'Telusuri koleksi buku ajar, monograf, buku bisnis, dan karya sastra yang telah resmi kami terbitkan.',
            'url_name': 'public:books',
        },
        {
            'badge': 'Kontak',
            'title': 'Konsultasi Redaksi & Kirim Naskah',
            'description': 'Hubungi tim redaksi kami untuk konsultasi paket terbit yang sesuai dengan rencana publikasi Anda.',
            'url_name': 'public:contact',
        },
    ],
}

AUTHOR_GUIDE_DATA = {
    'page_slug': 'panduan-penulis',
    'meta_title': 'Panduan Penulis & Cara Menerbitkan Buku | Penerbit Iwira',
    'meta_description': (
        'Panduan resmi penyiapan naskah buku di Penerbit Iwira: syarat orisinalitas, format Microsoft Word, '
        'anatomi buku standar Dikti, unduhan template naskah, dan alur evaluasi.'
    ),
    'title': 'Panduan Lengkap Calon Penulis Penerbit Iwira',
    'lead': (
        'Pedoman komprehensif penyiapan naskah, format standar perwajahan buku, '
        'unduhan template resmi, serta alur pengajuan naskah ke redaksi Penerbit Iwira (PT Iwira Media Solusi).'
    ),
    'intro_prefix': 'Penerbit Iwira menyambut baik setiap naskah dari kalangan dosen, peneliti, praktisi, mahasiswa, serta pegiat literasi. Setiap naskah yang dikirimkan akan ditelaah oleh tim redaksi kami dalam waktu maksimal ',
    'intro_highlight': '3 hari kerja',
    'intro_suffix': ' untuk memastikan kesiapan teknis dan kelayakan terbit ber-ISBN resmi.',
    'requirements_heading': '1. Syarat Umum & Ketentuan Naskah',
    'requirements_subheading': 'Pastikan berkas naskah Anda memenuhi kriteria orisinalitas dan standar teknis berikut sebelum diajukan:',
    'requirements': [
        {
            'title': 'A. Orisinalitas & Kepatuhan Hukum',
            'items': [
                'Naskah merupakan karya asli (orisinil) dan bukan hasil penjiplakan atau plagiarisme.',
                'Bebas dari sengketa hak cipta, tidak sedang terikat kontrak eksklusif dengan penerbit lain.',
                'Tidak memuat materi yang melanggar hukum yang berlaku di wilayah Republik Indonesia.',
            ],
        },
        {
            'title': 'B. Format Dokumen Naskah',
            'items': [
                'Disusun dalam berkas Microsoft Word (.doc atau .docx).',
                'Jenis huruf standar: Times New Roman atau Calibri ukuran 12 pt, spasi 1.5 baris.',
                'Ukuran bidang kertas A4 dengan margin normal (atas 3 cm, bawah 3 cm, kiri 3 cm, kanan 3 cm).',
                'Ketebalan naskah minimal 60–80 halaman A4 (menghasilkan sekitar 100–160 halaman buku cetak format UNESCO).',
            ],
        },
    ],
    'anatomy_heading': '2. Anatomi & Struktur Kelengkapan Naskah',
    'anatomy_subheading': 'Struktur buku yang rapi mempercepat proses telaah dan memenuhi standar portofolio angka kredit (BKD/KUM):',
    'anatomy_parts': [
        {
            'title': 'Bagian Awal (Preliminary)',
            'items': [
                'Halaman Judul Utama & Subjudul',
                'Halaman Hak Cipta & Informasi Penerbit (KDT/ISBN)',
                'Kata Pengantar (Pimpinan/Pakar) & Prakata Penulis',
                'Daftar Isi, Daftar Tabel, & Daftar Gambar/Bagan (jika ada)',
            ],
        },
        {
            'title': 'Bagian Utama (Text Matter)',
            'items': [
                'Pendahuluan / Bab Pengantar',
                'Batang Tubuh Naskah (Bab-bab pembahasan materi)',
                'Rangkuman & Pertanyaan Diskusi/Latihan (khusus buku ajar)',
                'Studi Kasus & Pembahasan Kontekstual',
            ],
        },
        {
            'title': 'Bagian Akhir (Postliminary)',
            'items': [
                'Daftar Pustaka / Referensi (Standar APA / IEEE / Harvard)',
                'Glosarium (Daftar istilah penting & definisi)',
                'Indeks Subjek & Nama (khusus buku akademik)',
                'Biodata Singkat & Rekam Jejak Penulis (beserta foto formal)',
            ],
        },
    ],
    'templates_heading': '3. Unduh Template Naskah Resmi (Microsoft Word)',
    'templates_subheading': 'Gunakan template yang telah kami siapkan untuk memudahkan penulisan dan tata letak awal naskah Anda:',
    'templates': [
        {
            'badge': 'Akademisi / Dosen',
            'format_label': 'Microsoft Word (.docx)',
            'title': 'Template Buku Ajar',
            'description': 'Format struktur berbasis RPS & panduan Dikti, lengkap dengan tujuan instruksional dan soal latihan.',
            'query_param': 'buku-ajar',
            'button_label': 'Minta Template Buku Ajar',
        },
        {
            'badge': 'Peneliti & Dosen',
            'format_label': 'Microsoft Word (.docx)',
            'title': 'Template Buku Monograf & Referensi',
            'description': 'Standar penyusunan konversi hasil riset, tesis, atau disertasi untuk syarat KUM/BKD dosen.',
            'query_param': 'monograf',
            'button_label': 'Minta Template Monograf',
        },
        {
            'badge': 'Penulis Umum / Fiksi',
            'format_label': 'Microsoft Word (.docx)',
            'title': 'Template Buku Populer & Fiksi',
            'description': 'Tata letak fleksibel untuk karya novel, kumpulan cerpen, antologi puisi, memoar, maupun pengembangan diri.',
            'query_param': 'populer',
            'button_label': 'Minta Template Populer',
        },
    ],
    'evaluation_heading': '4. Alur Evaluasi & Penerimaan Naskah',
    'evaluation_subheading': 'Tahapan terstruktur sejak naskah pertama kali masuk hingga buku terbit resmi:',
    'evaluation_steps': [
        (1, 'Pengiriman Berkas Naskah', 'Hari ke-1', 'Kirimkan berkas naskah lengkap (.doc/.docx) melalui formulir online pengajuan naskah atau kirim via WhatsApp redaksi.'),
        (2, 'Uji Kelayakan & Cek Orisinalitas', 'Maks. 3 Hari Kerja', 'Tim redaksi memeriksa kelengkapan anatomi buku dan menjalankan uji kemiripan (Turnitin / similarity check).'),
        (3, 'Penerbitan LoA (Letter of Acceptance)', 'Resmi & Transparan', 'Jika naskah dinyatakan lolos, redaksi menerbitkan Surat Kesediaan Menerbitkan resmi beserta rincian paket terbit dan MoU.'),
        (4, 'Proses Redaksional & Tata Letak', '7–12 Hari Kerja', 'Naskah diproses oleh copyeditor (perapian EYD/PUEBI), penata letak interior (standar UNESCO), dan desainer cover artistik.'),
        (5, 'Pengurusan ISBN & Cetak Final', '7–10 Hari Kerja', 'Validasi ISBN & KDT Perpustakaan Nasional RI, persetujuan dummy cetak akhir oleh penulis, hingga buku fisik siap didistribusikan.'),
    ],
    'submission_cta': {
        'title': 'Naskah Anda Sudah Siap Dikirim?',
        'description': 'Kirimkan naskah atau konsultasikan kesiapan draf Anda hari ini. Tim redaksi kami siap membantu proses evaluasi dan penerbitan buku ber-ISBN Anda.',
        'button_label': 'Konsultasi & Kirim Naskah',
        'url_name': 'public:contact',
    },
    'faq_heading': 'Pertanyaan yang Sering Diajukan Penulis (FAQ)',
    'faq_subheading': 'Hal-hal penting yang sering ditanyakan seputar proses pengajuan naskah baru.',
    'faqs': [
        ('Apakah ada biaya untuk evaluasi draf naskah awal?', 'Tidak ada biaya sama sekali. Tim redaksi Penerbit Iwira memberikan penelaahan draf naskah dan konsultasi pemilihan paket penerbitan secara gratis.'),
        ('Bagaimana jika naskah saya belum memiliki kata pengantar atau indeks?', 'Tidak perlu khawatir. Tim redaksi kami siap mendampingi dan memberikan rekomendasi penyusunan prakata, kata pengantar, hingga panduan pembuatan glosarium dan indeks.'),
        ('Apakah draf hasil konversi tesis atau disertasi bisa langsung diajukan?', 'Bisa. Kami memiliki pilar layanan spesialis konversi karya ilmiah untuk membantu memparafrase gaya bahasa kaku laporan akademik menjadi bahasa buku teks yang renyah dan memenuhi standar PO-PAK Dikti.'),
        ('Siapa pemegang hak cipta atas buku yang diterbitkan?', 'Hak cipta naskah 100% mutlak milik penulis. Penerbit Iwira hanya bertindak sebagai fasilitator legalitas, penyuntingan, perwajahan buku, dan pencetakan.'),
    ],
    'related_heading': 'Eksplorasi Halaman Terkait',
    'related_subheading': 'Pelajari lebih lanjut paket penerbitan, jelajahi katalog pustaka, atau hubungi kontak redaksi langsung.',
    'related_links': [
        {
            'badge': 'Layanan',
            'title': 'Pilihan Paket Penerbitan',
            'description': 'Bandingkan paket Mandiri, Akademik Unggulan, dan Mahakarya sesuai tujuan publikasi Anda.',
            'url_name': 'public:services',
        },
        {
            'badge': 'Katalog',
            'title': 'Katalog Buku Terbitan',
            'description': 'Lihat ragam karya buku ajar, monograf, dan literatur ber-ISBN yang telah kami terbitkan.',
            'url_name': 'public:books',
        },
        {
            'badge': 'Kontak',
            'title': 'Kirim Naskah ke Redaksi',
            'description': 'Unggah naskah Anda sekarang atau diskusikan rancangan buku langsung bersama editor kami.',
            'url_name': 'public:contact',
        },
    ],
}

CATALOG_PAGE_DATA = {
    'page_slug': 'katalog',
    'meta_title': 'Katalog Buku Terbitan Ber-ISBN | Penerbit Iwira - PT Iwira Media Solusi',
    'meta_description': (
        'Jelajahi katalog buku ajar, monograf, referensi akademik, bisnis UMKM, dan fiksi ber-ISBN resmi '
        'terbitan Penerbit Iwira (PT Iwira Media Solusi).'
    ),
    'categories': ['Semua Kategori', 'Sains & Teknologi', 'Sosial & Humaniora', 'Ekonomi & Bisnis', 'Fiksi & Sastra'],
    'why_choose_title': 'Mengapa Memilih Buku Terbitan Penerbit Iwira?',
    'why_choose_desc': (
        'Kami memastikan setiap buku yang hadir di tangan Anda memiliki nilai ilmiah dan literasi '
        'yang dapat dipertanggungjawabkan, didukung dengan ketahanan fisik jilid yang kuat dan ramah lingkungan.'
    ),
    'why_choose_image': 'public/images/hero-book-mockup.DJSnIKY5_Z8h3ks.webp',
    'why_choose_points': [
        'Legalitas ISBN resmi dan Katalog Dalam Terbitan (KDT) terdaftar di Perpustakaan Nasional RI.',
        'Dicetak menggunakan kertas Bookpaper impor 72 GSM premium yang ringan, tidak tembus tinta, dan nyaman dibaca.',
        'Format dan substansi buku ajar/monograf memenuhi pedoman PO-PAK Kemendikbudristek untuk syarat BKD & KUM dosen.',
        'Kemudahan pemesanan langsung dari penerbit maupun melalui marketplace terkemuka dengan garansi barang asli.',
    ],
}

ANNOUNCEMENTS_PAGE_DATA = {
    'page_slug': 'artikel',
    'meta_title': 'Artikel dan Ruang Literasi | Penerbit Iwira',
    'meta_description': (
        'Artikel berita, pengumuman resmi redaksi, informasi ISBN Perpusnas RI, dan tulisan panduan '
        'menulis ruang literasi dari PT Iwira Media Solusi.'
    ),
    'title': 'Artikel dan Ruang Literasi',
    'lead': (
        'Ikuti berita penerbitan, pengumuman resmi penerimaan naskah, panduan praktis kepenulisan, '
        'informasi legalitas ISBN, hingga strategi distribusi buku untuk dosen, akademisi, dan penulis umum.'
    ),
    'list_heading': 'Artikel & Berita Terbaru',
    'list_subheading': 'Kumpulan artikel berita, pengumuman redaksi, dan panduan literasi terbaru dari redaksi Penerbit Iwira.',
}

ARTICLES_PAGE_DATA = ANNOUNCEMENTS_PAGE_DATA

CONTACT_PAGE_DATA = {
    'page_slug': 'kontak',
    'meta_title': 'Kontak & Konsultasi Redaksi | Penerbit Iwira',
    'meta_description': (
        'Hubungi redaksi Penerbit Iwira (PT Iwira Media Solusi) untuk konsultasi penerbitan buku ber-ISBN, '
        'pengajuan naskah buku ajar/monograf, atau kerja sama kelembagaan.'
    ),
    'title': 'Kontak & Konsultasi Redaksi',
    'lead': (
        'Punya draf naskah yang siap diterbitkan atau ingin konsultasi seputar konversi karya ilmiah? '
        'Hubungi kami dan mari wujudkan karya terbaik Anda.'
    ),
    'form_heading': 'Isi Formulir Konsultasi',
    'response_note': 'Tim redaksi kami akan merespons dalam 1-2 hari kerja.',
    'office_name': 'Kantor Redaksi Penerbit Iwira',
    'company_name': 'PT Iwira Media Solusi',
    'office_location': 'Pontianak, Kalimantan Barat, Indonesia',
    'email': 'iwira@outlook.com',
}
