WEBSITE STATIS MANDIRI (EXPORTED BUNDLE)
PT IWIRA MEDIA SOLUSI
=======================================================

Folder 'ekspor' ini adalah bundle website statis independen yang sudah dioptimasi sepenuhnya:
- Tidak membutuhkan dependensi Astro JS, Node.js, atau modul eksternal.
- Seluruh file HTML, CSS, JavaScript, gambar, ikon, dan dokumen tersimpan rapi dan terstruktur di dalam folder ini.
- Semua tautan (link) dan aset menggunakan path relatif mandiri.

CARA MENJALANKAN:
-----------------
1. Langsung Melalui Browser:
   - Cukup klik ganda (double click) file 'buka-website.bat' ATAU langsung klik ganda file 'index.html'.
   - Website akan langsung terbuka di browser Anda (Chrome, Edge, Firefox, Safari) dengan tampilan lengkap, tata letak, warna tema gelap/terang, dan gambar aktif.

2. Menggunakan Web Server Lokal (Opsional):
   - Klik ganda 'jalankan-server-lokal.bat' (otomatis mendeteksi Python / Node jika terinstal).

3. Menggunakan Laragon / Apache / Nginx / Web Hosting:
   - Folder ini dapat langsung dipindahkan ke cPanel public_html, VPS, hosting static, atau Laragon (C:\laragon\www\...).
   - Bekerja baik di root domain maupun di dalam subfolder tanpa perlu konfigurasi tambahan.

STRUKTUR UTAMA FOLDER:
----------------------
├── index.html                   (Halaman Beranda)
├── 404.html                     (Halaman 404 Not Found)
├── buka-website.bat             (Klik ganda untuk membuka langsung di browser)
├── jalankan-server-lokal.bat    (Peluncur server lokal alternatif)
├── _astro/                      (Bundle CSS, JavaScript, dan Gambar Teroptimasi)
├── blog/                        (Halaman Ruang Literasi & Artikel)
├── katalog/                     (Katalog Buku Ber-ISBN Terbitan Iwira)
├── kontak/                      (Halaman Formulir & Kontak)
├── layanan/                     (Paket Layanan Penerbitan Buku)
├── panduan-penulis/             (Panduan & Template Naskah)
├── tentang-kami/                (Profil PT Iwira Media Solusi)
├── images/                      (Aset gambar statis & favicon)
├── manifest.json                (PWA Web Manifest)
└── robots.txt                   (Robots configuration)
