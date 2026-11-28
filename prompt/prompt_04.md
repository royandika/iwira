# PROMPT 04 — AUTHENTICATION SYSTEM

Implementasikan sistem authentication Penerbit Iwira menggunakan Django Authentication.

Gunakan Custom User Model yang sudah dibuat.

## 1. Login
- Login menggunakan email dan password.
- Validasi kredensial.
- Tolak akun yang belum aktif atau belum terverifikasi.
- Tampilkan error menggunakan komponen template asli.
- Redirect berdasarkan role.

## 2. Sign Up Author
Form:
- Nama depan.
- Nama belakang.
- Email.
- Nomor telepon.
- Password.
- Konfirmasi password.
- Persetujuan ketentuan penggunaan.

Hanya role AUTHOR yang dapat mendaftar secara mandiri.

Role lainnya dibuat oleh administrator yang berwenang.

## 3. Email Verification
Alur:
1. Author melakukan registrasi.
2. Buat akun dalam kondisi belum aktif.
3. Generate signed verification token.
4. Kirim email verifikasi.
5. Author membuka link verifikasi.
6. Validasi token dan masa berlaku.
7. Aktifkan akun dan tandai email terverifikasi.

Gunakan Django signing atau mekanisme token Django yang aman.

## 4. Email
Gunakan konfigurasi SMTP melalui environment variables.

Jangan hardcode:
- SMTP password.
- API key.
- Secret key.

Buat email template HTML dan text.

## 5. Password
Implementasikan:
- Forgot password.
- Reset password.
- Change password.

Gunakan mekanisme bawaan Django jika memungkinkan.

## 6. Redirect
- ADMIN → dashboard admin.
- PUBLISHER → dashboard publisher.
- EDITOR → dashboard editor.
- AUTHOR → dashboard author.

## 7. Template
Gunakan desain dari `templates/dashboard/` untuk login dan sign up.

Pertahankan seluruh desain, font, CSS, JS dan responsive behavior.

## 8. Testing
Uji registrasi, verifikasi, token expired, token invalid, login, logout, reset password dan redirect setiap role.

Buat dokumentasi `docs/AUTHENTICATION.md`.