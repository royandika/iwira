# PROMPT 10 — FINAL TESTING, SECURITY DAN DEPLOYMENT PREPARATION

Lakukan audit menyeluruh terhadap Sistem Informasi Penerbit Iwira.

Jangan melakukan redesign atau menambahkan fitur baru.

## 1. Django Validation
Jalankan:
- python manage.py check
- python manage.py check --deploy
- python manage.py makemigrations --check
- python manage.py test

Periksa hasil dan selesaikan masalah yang ditemukan.

## 2. Authentication
Uji:
- Login.
- Logout.
- Registration.
- Email verification.
- Expired token.
- Password reset.
- Role redirect.

## 3. Authorization
Uji akses URL langsung untuk setiap role.

Pastikan tidak ada akses silang tanpa permission.

## 4. Submission
Uji:
- Submission draft.
- Submission submit.
- Screening.
- Assignment.
- Review.
- Revision.
- Accept/reject.
- Production.
- Published.

## 5. File Security
Periksa:
- Validasi upload.
- Ukuran file.
- Ekstensi file.
- Private manuscript storage.
- Permission download.
- Penamaan file.
- Risiko path traversal.

## 6. Database
Periksa:
- Relasi foreign key.
- Unique constraints.
- Index.
- Validasi data.
- Cascading deletion.
- Histori transaksi.

Jangan menghapus histori submission yang sudah berjalan.

## 7. Security
Periksa:
- CSRF.
- XSS.
- SQL injection.
- Session security.
- Password policy.
- Secret key.
- Debug mode.
- HTTPS configuration.
- Environment variables.

## 8. UI
Periksa:
- Public website.
- Login/signup.
- Semua dashboard.
- Form.
- Table.
- Modal.
- Responsive behavior.
- Broken images.
- Broken CSS/JS.

## 9. Backup
Dokumentasikan strategi backup database dan manuscript.

## 10. Deployment
Siapkan konfigurasi production yang sesuai lingkungan deployment.

## 11. Dokumentasi
Buat:
- docs/DEPLOYMENT.md
- docs/SECURITY_CHECKLIST.md
- docs/BACKUP_RESTORE.md
- README.md

Jangan menyatakan sistem production-ready sebelum seluruh pemeriksaan penting berhasil.