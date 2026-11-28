# Daftar Periksa Keamanan — Portal Penerbit IWIRA

Checklist ini memverifikasi kontrol keamanan aplikasi berdasarkan hasil audit akhir sebelum rilis produksi.

---

## 1. Konfigurasi Inti & Transport Security (`config/settings.py`)
- [x] `DJANGO_DEBUG` wajib `False` di produksi.
- [x] `DJANGO_SECRET_KEY` tidak boleh kosong ketika `DEBUG=False` (`ImproperlyConfigured` jika hilang); `.dev_secret_key` dan `.env` dikecualikan di [`.gitignore`](file:///C:/laragon/www/iwira/.gitignore).
- [x] `DJANGO_ALLOWED_HOSTS` wajib diisi ketika `DEBUG=False`.
- [x] HTTPS & Cookie Security otomatis aktif saat `DEBUG=False`:
  - `SECURE_SSL_REDIRECT = True`
  - `SESSION_COOKIE_SECURE = True`, `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = 'Lax'`
  - `CSRF_COOKIE_SECURE = True`, `CSRF_COOKIE_SAMESITE = 'Lax'`
  - `SECURE_HSTS_SECONDS = 31536000` (include subdomains & preload)
  - `X_FRAME_OPTIONS = 'DENY'`, `SECURE_CONTENT_TYPE_NOSNIFF = True`, `SECURE_REFERRER_POLICY = 'same-origin'`
- [x] `python manage.py check --deploy` lolos tanpa error maupun warning ketika environment produksi disetel.

## 2. Autentikasi & Otorisasi
- [x] Password di-hash menggunakan validator bawaan Django (`MinimumLengthValidator` min. 8 karakter, similarity, common password, numeric).
- [x] Registrasi Author membuat akun non-aktif sampai token bertanda tangan (`django.core.signing`, `EMAIL_VERIFICATION_MAX_AGE`) diverifikasi; token kedaluwarsa dan token tidak valid ditolak.
- [x] `role_required` & `@permission_required` menegakkan isolasi antar-peran (`ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR`).
- [x] Object-level ownership diverifikasi server-side: Author hanya mengakses submission & percakapannya sendiri; Editor hanya mengakses submission yang ditugaskan kepadanya.

## 3. Keamanan Berkas & Pencegahan Path Traversal
- [x] Berkas naskah (`ManuscriptVersion`) dan lampiran percakapan (`MessageAttachment`) disimpan via [PrivateManuscriptStorage](file:///C:/laragon/www/iwira/apps/submission/storage.py) di `PRIVATE_MEDIA_ROOT`, terpisah dari `MEDIA_ROOT` (`/media/`).
- [x] `.url` pada `PrivateManuscriptStorage` membangkitkan `ValueError`; pengunduhan wajib melalui endpoint terotorisasi (`dashboard:download_manuscript`, `dashboard:download_attachment`).
- [x] Validasi ekstensi, batas ukuran (`<= 15 MB` naskah, `<= 10 MB` lampiran), dan magic-byte signature ([validators.py](file:///C:/laragon/www/iwira/apps/submission/validators.py), [validators.py](file:///C:/laragon/www/iwira/apps/communication/validators.py)).
- [x] Sanitasi nama file pada `manuscript_upload_path`, `attachment_upload_path`, serta header unduhan `FileResponse` menggunakan `get_valid_filename(Path(str(...).replace('\\', '/')).name)` untuk mencegah path traversal (`../`, `\`).

## 4. Proteksi Input, State Machine & Audit Trail
- [x] `CsrfViewMiddleware` aktif di seluruh form POST; lolos uji dengan `enforce_csrf_checks=True`.
- [x] Escape XSS otomatis Django template aktif (`|safe` tidak digunakan pada input pengguna).
- [x] Query filter & pencarian memakai Django ORM terparameterisasi (aman dari SQL injection).
- [x] Transisi status submission dikunci oleh state machine (`ALLOWED_TRANSITIONS` di [workflow.py](file:///C:/laragon/www/iwira/apps/submission/workflow.py)); manipulasi parameter status dari client ditolak.
- [x] `SubmissionHistory`, `ManuscriptVersion`, `EditorAssignment`, `EditorialReview`, dan submission yang telah diajukan diproteksi dari penghapusan di Django Admin ([admin.py](file:///C:/laragon/www/iwira/apps/submission/admin.py)).
- [x] `EditorialReview.internal_note` tidak pernah ditampilkan di tampilan maupun notifikasi Author.
- [x] Pengiriman email notifikasi penting dicatat secara atomik pada `EmailNotificationLog` (`idempotency_key` unik) untuk mencegah email ganda saat retry/refresh.
