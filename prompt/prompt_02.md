# PROMPT 02 — DJANGO PROJECT ARCHITECTURE

Berdasarkan hasil audit pada `docs/PROJECT_AUDIT.md`, siapkan arsitektur project Django untuk Sistem Informasi Penerbit Iwira.

## Target
Membuat struktur aplikasi modular, scalable, mudah dipelihara, dan mengikuti best practice Django.

## Django Apps
Siapkan struktur:
- core
- accounts
- publisher
- catalog
- content
- submission
- communication
- notifications

Buat hanya app yang belum tersedia. Jangan menduplikasi app existing.

## Konfigurasi
Periksa dan sesuaikan:
- INSTALLED_APPS
- TEMPLATES
- STATIC_URL
- STATICFILES_DIRS
- STATIC_ROOT
- MEDIA_URL
- MEDIA_ROOT
- ROOT_URLCONF
- LOGIN_URL
- LOGIN_REDIRECT_URL
- LOGOUT_REDIRECT_URL

Pisahkan konfigurasi development dan production hanya jika memang diperlukan dan tidak merusak project existing.

## Template
Gunakan:
- `templates/public/` untuk public website.
- `templates/dashboard/` untuk dashboard.
- `templates/auth/` untuk autentikasi.

## Static
Pisahkan:
- `static/public/`
- `static/dashboard/`

## Dokumentasi
Buat `docs/PROJECT_ARCHITECTURE.md`.

Dokumentasikan tanggung jawab setiap app, hubungan antar-app, struktur folder, dan konfigurasi.

## Batasan
Jangan membuat seluruh model bisnis dahulu.
Jangan mengubah desain template.
Jangan menghapus implementasi existing.
Jangan membuat fitur di luar ruang lingkup tahap ini.

Setelah selesai, jalankan pemeriksaan Django dan perbaiki error konfigurasi yang ditemukan.