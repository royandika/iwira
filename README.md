# Portal Penerbit IWIRA — PT Iwira Media Solusi

Sistem Informasi Penerbitan Buku berbasis **Django 6.1.3** yang menggabungkan website publik profil penerbit & katalog buku dengan portal dashboard editorial internal (mengadopsi tema **TailAdmin**) serta alur pengajuan naskah buku ber-ISBN bergaya **OJS (Open Journal Systems)** sederhana.

---

## Fitur Utama

1. **Website Publik ([`apps/public`](file:///C:/laragon/www/iwira/apps/public))**
   - Halaman beranda, tentang kami, layanan penerbitan, panduan penulis, katalog buku & detail buku, daftar penulis, pengumuman/artikel, serta formulir konsultasi/kontak (`ContactMessage`).
2. **Autentikasi & RBAC 4 Peran ([`apps/accounts`](file:///C:/laragon/www/iwira/apps/accounts))**
   - Custom `User` berbasis email dengan verifikasi email bertoken (`signing`), reset kata sandi, dan isolasi peran/izin (`ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR`).
3. **Dashboard TailAdmin & CMS Penerbit ([`apps/dashboard`](file:///C:/laragon/www/iwira/apps/dashboard), [`apps/catalog`](file:///C:/laragon/www/iwira/apps/catalog), [`apps/content`](file:///C:/laragon/www/iwira/apps/content), [`apps/publisher`](file:///C:/laragon/www/iwira/apps/publisher))**
   - Manajemen buku, kategori (dilindungi `PROTECT`), pengumuman terjadwal, layanan penerbitan, panduan penulis, profil penerbit, pesan kontak, serta log aktivitas.
4. **Manajemen Pengajuan Naskah OJS-Inspired ([`apps/submission`](file:///C:/laragon/www/iwira/apps/submission))**
   - Alur lengkap 11 status (`DRAFT` s.d. `PUBLISHED`) dengan `submission_code` otomatis (`IWR-YYYY-0001`), validasi state-machine server-side, multi-versi berkas (`ManuscriptVersion`) tanpa menimpa versi lama, histori penugasan/penggantian editor (`EditorAssignment`), pemisahan `review_note` vs `internal_note` (`EditorialReview`), audit trail (`SubmissionHistory`), serta penyimpanan privat di `PRIVATE_MEDIA_ROOT`.
5. **Komunikasi & Notifikasi ([`apps/communication`](file:///C:/laragon/www/iwira/apps/communication))**
   - Percakapan terhubung ke submission (`Conversation`, `Message`, `MessageAttachment` privat tervalidasi), pusat notifikasi in-app (`Notification`) dengan status read/unread, serta pengiriman email idempoten (`EmailNotificationLog`).

---

## Menjalankan di Lingkungan Pengembangan Lokal

```powershell
# 1. Aktifkan virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Pasang dependensi (jika baru setup)
pip install -r requirements.txt

# 3. Validasi sistem & jalankan test suite
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test -v 2

# 4. Jalankan server lokal
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

> Catatan: salin [`.env.example`](file:///C:/laragon/www/iwira/.env.example) menjadi `.env` saat mengatur environment lokal kustom atau server produksi.

---

## Dokumentasi Lengkap

- [Arsitektur Proyek](file:///C:/laragon/www/iwira/docs/PROJECT_ARCHITECTURE.md)
- [Autentikasi & Keamanan Akun](file:///C:/laragon/www/iwira/docs/AUTHENTICATION.md)
- [Hak Akses & Peran Pengguna](file:///C:/laragon/www/iwira/docs/USER_AND_PERMISSION.md)
- [Dashboard & Manajemen Konten](file:///C:/laragon/www/iwira/docs/DASHBOARD_AND_PERMISSIONS.md)
- [Alur Pengajuan Naskah Buku](file:///C:/laragon/www/iwira/docs/SUBMISSION_WORKFLOW.md)
- [Komunikasi & Notifikasi](file:///C:/laragon/www/iwira/docs/COMMUNICATION_AND_NOTIFICATIONS.md)
- [Panduan Deployment Produksi](file:///C:/laragon/www/iwira/docs/DEPLOYMENT.md)
- [Daftar Periksa Keamanan](file:///C:/laragon/www/iwira/docs/SECURITY_CHECKLIST.md)
- [Strategi Backup & Restore](file:///C:/laragon/www/iwira/docs/BACKUP_RESTORE.md)

## Aktivasi server
$ .\.venv\Scripts\Activate.ps1
$ py manage.py runserver