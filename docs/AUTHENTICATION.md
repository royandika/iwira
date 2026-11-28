# Dokumentasi Sistem Autentikasi — Penerbit Iwira

Dokumen ini menjelaskan implementasi lengkap sistem autentikasi, pendaftaran mandiri Author, verifikasi email berbasis signed token, konfigurasi SMTP melalui environment variables, pengelolaan password, dan pengalihan dashboard berbasis peran.

---

## 1. Alur Login (`/auth/login/`)

- **Identitas Login**: Menggunakan **email** (`USERNAME_FIELD = 'email'`) dan **password**.
- **Validasi Akun**: `TailAdminAuthenticationForm` memeriksa kredensial melalui Django `authenticate()`, lalu memvalidasi:
  - `user.is_active == True`
  - `user.email_verified == True`
- Akun yang belum aktif atau belum memverifikasi email **ditolak** dengan pesan error pada komponen alert/form TailAdmin.
- **Remember Me**: Jika tidak dicentang, session kedaluwarsa saat browser ditutup (`set_expiry(0)`).

---

## 2. Sign Up Author & Pembatasan Role (`/auth/register/`)

- **Form Registrasi (`TailAdminRegisterForm`)**:
  - Nama depan (`first_name`)
  - Nama belakang (`last_name`)
  - Email (`email`, unik)
  - Nomor telepon (`phone`, wajib)
  - Password (`password1`) & Konfirmasi password (`password2`)
  - Persetujuan ketentuan penggunaan (`agree_terms`, wajib dicentang)
- **Pembatasan**: Pendaftaran mandiri selalu membuat akun dengan `role = AUTHOR`, `is_active = False`, `email_verified = False`, `is_staff = False`, `is_superuser = False`. Role `ADMIN`, `PUBLISHER`, dan `EDITOR` hanya dibuat oleh administrator melalui mekanisme resmi (`create_privileged_user` / Django Admin).

---

## 3. Alur Verifikasi Email (Django Cryptographic Signing)

1. Author mengisi formulir `/auth/register/`.
2. Akun dibuat dengan status `is_active=False` dan `email_verified=False`.
3. Sistem menghasilkan **signed verification token** menggunakan `django.core.signing.dumps` dengan salt `iwira.accounts.email_verification` (`apps/accounts/emails.py`).
4. Sistem mengirim email verifikasi dalam format **HTML** (`templates/emails/verify_email.html`) dan **plain text** (`templates/emails/verify_email.txt`).
5. Author mengklik tautan `/auth/verify-email/<token>/`.
6. Sistem memvalidasi tanda tangan kriptografis dan masa berlaku token (`EMAIL_VERIFICATION_MAX_AGE`, default `86400` detik / 24 jam).
   - Jika valid: `is_active=True` dan `email_verified=True` diaktifkan, lalu menampilkan halaman sukses masuk.
   - Jika kedaluwarsa (`SignatureExpired`) atau tidak valid (`BadSignature`): mengembalikan HTTP `400` dengan informasi jelas dan tautan `/auth/resend-verification/`.

---

## 4. Konfigurasi Email & Keamanan Rahasia (`config/settings.py`)

Konfigurasi **Django 6.1 `MAILERS`** dan `SECRET_KEY` membaca environment variables (tanpa hardcode password SMTP, API key, atau secret key):

| Environment Variable | Fungsi | Default Pengembangan |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Secret key Django | Key acak lokal tersimpan di `.dev_secret_key` saat `DEBUG=True` (wajib diisi saat `DEBUG=False`) |
| `DJANGO_DEBUG` | Mode debug | `True` |
| `DJANGO_EMAIL_BACKEND` | Backend mailer | Otomatis `smtp.EmailBackend` jika `EMAIL_HOST` diisi, selain itu `console.EmailBackend` |
| `EMAIL_HOST` | Host SMTP | `''` |
| `EMAIL_PORT` | Port SMTP | `587` |
| `EMAIL_HOST_USER` | Username SMTP | `''` |
| `EMAIL_HOST_PASSWORD` | Password SMTP | `''` |
| `EMAIL_USE_TLS` | TLS SMTP | `True` |
| `EMAIL_USE_SSL` | SSL SMTP | `False` |
| `DEFAULT_FROM_EMAIL` | Pengirim default | `Penerbit Iwira <no-reply@iwiramediasolusi.web.id>` |
| `EMAIL_VERIFICATION_MAX_AGE` | Masa berlaku token (detik) | `86400` |

Template contoh tersedia pada [`.env.example`](file:///C:/laragon/www/iwira/.env.example).

---

## 5. Manajemen Password

Menggunakan class-based views bawaan `django.contrib.auth.views` dengan form & template TailAdmin:

- **Lupa Password**: `/auth/password-reset/` (`auth:password_reset`) → mengirim email HTML & text (`templates/emails/password_reset_email.html`, `.txt`, `password_reset_subject.txt`) ke `/auth/password-reset/done/`.
- **Reset Password**: `/auth/reset/<uidb64>/<token>/` (`auth:password_reset_confirm`) → `/auth/reset/done/` (`auth:password_reset_complete`).
- **Ubah Password (Login Diperlukan)**: `/auth/password-change/` (`auth:password_change`) → `/auth/password-change/done/` (`auth:password_change_done`).

---

## 6. Pengalihan Dashboard Berdasarkan Role

Setelah login berhasil (`TailAdminLoginView.get_success_url()` & `get_dashboard_url_for_user()`), pengguna diarahkan sesuai perannya (kecuali terdapat parameter `?next=` yang valid):

| Role | Named URL | Path |
| --- | --- | --- |
| `ADMIN` | `dashboard:admin_home` | `/dashboard/admin/` |
| `PUBLISHER` | `dashboard:publisher_home` | `/dashboard/penerbit/` |
| `EDITOR` | `dashboard:editor_home` | `/dashboard/editor/` |
| `AUTHOR` | `dashboard:author_home` | `/dashboard/author/` |

Setiap rute dashboard peran dilindungi decorator `@role_required(...)` sehingga akses lintas peran ditolak dengan `403 Forbidden`.

---

## 7. Daftar Template Autentikasi (`templates/auth/` & `templates/emails/`)

- `templates/auth/`: `login.html`, `register.html`, `verification_sent.html`, `verify_result.html`, `resend_verification.html`, `password_reset_form.html`, `password_reset_done.html`, `password_reset_confirm.html`, `password_reset_complete.html`, `password_change_form.html`, `password_change_done.html` (seluruhnya mewarisi desain TailAdmin dari `templates/dashboard/auth_base.html` atau `templates/dashboard/base.html`).
- `templates/emails/`: `verify_email.html`, `verify_email.txt`, `password_reset_email.html`, `password_reset_email.txt`, `password_reset_subject.txt`.

---

## 8. Pengujian

Seluruh pengujian berada di [tests.py](file:///C:/laragon/www/iwira/apps/accounts/tests.py) dan dijalankan dengan:

```powershell
.\.venv\Scripts\python.exe manage.py test apps.accounts -v 2
```
