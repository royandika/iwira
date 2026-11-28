# PROMPT 03 — CUSTOM USER MODEL DAN ROLE MANAGEMENT

Implementasikan sistem user untuk Penerbit Iwira berdasarkan arsitektur project.

## 1. Custom User Model
Gunakan satu Custom User Model berbasis AbstractUser atau pendekatan Django yang sesuai.

Field minimal:
- email (unique)
- username (jika masih diperlukan)
- first_name
- last_name
- phone
- avatar
- role
- email_verified
- is_active
- is_staff
- is_superuser
- date_joined
- updated_at

Gunakan email sebagai USERNAME_FIELD.

## 2. Role
Sediakan role:
- ADMIN
- PUBLISHER
- EDITOR
- AUTHOR

## 3. Permission
Gunakan Django Groups dan Permissions untuk membedakan kewenangan.

Jangan hanya mengandalkan penyembunyian menu.

## 4. Profil
Jika diperlukan, buat model profil terpisah untuk informasi tambahan author/editor.

Jangan menyimpan informasi yang sama di dua tabel tanpa alasan.

## 5. Keamanan
- Password menggunakan mekanisme hashing Django.
- Jangan menyimpan password dalam plaintext.
- User author tidak boleh mengubah role sendiri.
- User tidak boleh mengubah status verifikasi sendiri.
- Pembuatan admin dan publisher hanya melalui mekanisme yang diizinkan.

## 6. Database
Periksa kondisi database dan migrations sebelum membuat perubahan.

Jika project sudah memiliki migrasi User bawaan, jangan melakukan migrasi penggantian secara otomatis. Laporkan risiko dan siapkan strategi migrasi yang aman.

## 7. Dokumentasi
Buat `docs/USER_AND_PERMISSION.md`.

## 8. Testing
Uji:
- Pembuatan user.
- Login menggunakan email.
- Password hashing.
- Role assignment.
- Permission.
- Pencegahan perubahan role oleh user biasa.

Jangan melanjutkan ke submission atau content management pada tahap ini.