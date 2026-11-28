# Dokumentasi Custom User Model, Role, dan Permission — Penerbit Iwira

Dokumen ini menjelaskan implementasi autentikasi berbasis email, model pengguna kustom (`accounts.User`), profil tambahan (`UserProfile`), manajemen role & permission, kontrol keamanan, serta strategi migrasi database yang aman.

---

## 1. Custom User Model (`apps.accounts.models.User`)

Menggunakan `AbstractUser` dengan `email` sebagai `USERNAME_FIELD` (`AUTH_USER_MODEL = 'accounts.User'`).

| Field | Tipe | Keterangan |
| --- | --- | --- |
| `email` | `EmailField(unique=True)` | Identitas login utama (`USERNAME_FIELD`), dinormalisasi huruf kecil |
| `username` | `CharField(max_length=150, unique=True, null=True, blank=True)` | Opsional; string kosong otomatis dinormalisasi menjadi `None` |
| `first_name` | `CharField(max_length=150)` | Nama depan (`REQUIRED_FIELDS`) |
| `last_name` | `CharField(max_length=150)` | Nama belakang (`REQUIRED_FIELDS`) |
| `phone` | `CharField(max_length=30, blank=True)` | Nomor telepon / WhatsApp |
| `avatar` | `ImageField(upload_to='avatars/%Y/%m/', blank=True, null=True)` | Foto profil (didukung oleh `Pillow 13.0.0`) |
| `role` | `CharField(choices=Role.choices, default='AUTHOR')` | Peran utama user (`ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR`) |
| `email_verified` | `BooleanField(default=False)` | Status verifikasi email akun |
| `is_active` | `BooleanField(default=True)` | Status aktif akun |
| `is_staff` | `BooleanField(default=False)` | Akses Django Admin |
| `is_superuser` | `BooleanField(default=False)` | Hak penuh superuser |
| `date_joined` | `DateTimeField` | Waktu pendaftaran |
| `updated_at` | `DateTimeField(auto_now=True)` | Waktu pembaruan terakhir |

---

## 2. Model Profil Terpisah (`apps.accounts.models.UserProfile`)

`UserProfile` terhubung `OneToOneField` dengan `User` dan **hanya** menyimpan data tambahan khusus Author/Editor tanpa menduplikasi kolom pada `User`:

- `affiliation` (`CharField`) — institusi / universitas / komunitas
- `expertise` (`CharField`) — bidang keahlian
- `bio` (`TextField`) — biografi singkat
- `orcid_id` (`CharField`) — ORCID / ID peneliti
- `address` (`TextField`) — alamat lengkap
- `created_at`, `updated_at`

`UserProfile` dibuat otomatis saat `User` dibuat melalui signal `post_save` pada `apps/accounts/signals.py`.

---

## 3. Role & Matriks Django Groups / Permissions

Role pada sistem (`User.Role`) disinkronkan secara otomatis ke Django `Group` (juga dapat disinkronkan manual dengan `python manage.py sync_roles`):

| Role | Django Group | Permissions yang Diberikan |
| --- | --- | --- |
| `ADMIN` | `ADMIN` | `add_user`, `change_user`, `delete_user`, `view_user`, `manage_users`, `manage_publisher_data`, `assign_editors`, `review_submissions`, `submit_manuscript`, `view_userprofile`, `change_userprofile`, `view_group`, `change_group` |
| `PUBLISHER` | `PUBLISHER` | `view_user`, `view_userprofile`, `manage_publisher_data`, `assign_editors`, `submit_manuscript` |
| `EDITOR` | `EDITOR` | `view_userprofile`, `review_submissions` |
| `AUTHOR` | `AUTHOR` | `submit_manuscript` |

**Penegakan Otorisasi di Backend (Bukan Hanya Menu UI)**:
- `/dashboard/users/` dilindungi oleh `@role_required(User.Role.ADMIN)` dan `@permission_required('accounts.manage_users', raise_exception=True)`.
- `/dashboard/publisher/` dilindungi oleh `@role_required(User.Role.ADMIN, User.Role.PUBLISHER)` dan `@permission_required('accounts.manage_publisher_data', raise_exception=True)`.
- `/dashboard/settings/` dilindungi oleh `@role_required(User.Role.ADMIN)`.
- Sidebar UI (`templates/dashboard/partials/sidebar.html`) menyembunyikan menu sesuai `perms`, sementara view tetap mengembalikan `403 Forbidden` jika diakses langsung oleh role yang tidak berwenang.

---

## 4. Kontrol Keamanan

1. **Password Hashing**: Seluruh pembuatan dan pembaruan password menggunakan `set_password()` / `UserCreationForm` (PBKDF2 Django), tidak pernah plaintext.
2. **Pendaftaran Mandiri Terbatas (`TailAdminRegisterForm`)**: Pendaftaran publik melalui `/auth/register/` selalu menetapkan `role=AUTHOR`, `email_verified=False`, `is_staff=False`, `is_superuser=False` meskipun payload POST dimanipulasi.
3. **Perlindungan Profil Mandiri (`ProfileUpdateForm`)**: Form edit profil (`/dashboard/profile/`) hanya mengizinkan field `first_name`, `last_name`, `phone`, `avatar`, dan field `UserProfile`; field `role` dan `email_verified` tidak terekspos dan tidak diproses.
4. **Lapisan Layanan Terotorisasi (`apps/accounts/services.py`)**:
   - `create_privileged_user(actor, ...)` untuk membuat `ADMIN` / `PUBLISHER`.
   - `assign_user_role(actor, target_user, new_role)` untuk mengubah role.
   - `set_email_verified(actor, target_user, verified)` untuk mengubah status verifikasi email.
   - Ketiganya menolak non-admin dengan `PermissionDenied`.

---

## 5. Audit Database & Strategi Migrasi Aman (Section 6)

### Kondisi Database Saat Ini (`db.sqlite3`)
- Tabel migrasi bawaan Django (`admin`, `auth`, `contenttypes`, `sessions` — total **18 migrasi**) sudah tercatat di `django_migrations`.
- Hasil inspeksi isi tabel:
  - `auth_user`: **0 baris**
  - `auth_group`: **0 baris**
  - `django_admin_log`: **0 baris**

### Risiko Penggantian `AUTH_USER_MODEL` Mid-Project
- Mengubah `AUTH_USER_MODEL` dari bawaan `auth.User` menjadi `accounts.User` setelah `admin.0001_initial` dan `auth.0001_initial` telanjur dimigrasikan pada `db.sqlite3` akan menimbulkan `InconsistentMigrationHistory` (`Migration admin.0001_initial is applied before its dependency accounts.0001_initial`) apabila `manage.py migrate` langsung dijalankan tanpa penyesuaian database.
- Oleh karena itu, sesuai aturan keamanan migrasi, **`db.sqlite3` tidak di-reset atau ditimpa secara otomatis**.

### Strategi Migrasi Aman yang Direkomendasikan

#### Opsi A — Database Masih Kosong (`auth_user` = 0 baris, kondisi saat ini)
Karena tidak ada data user/admin yang perlu dipertahankan di `db.sqlite3`:
1. Buat backup `db.sqlite3`:
   ```powershell
   Copy-Item db.sqlite3 db.sqlite3.bak
   ```
2. Hapus `db.sqlite3` lalu jalankan migrasi bersih dari awal:
   ```powershell
   Remove-Item db.sqlite3
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py sync_roles
   .\.venv\Scripts\python.exe manage.py createsuperuser
   ```

#### Opsi B — Jika Sudah Ada Data di `auth_user` (Lingkungan Staging/Produksi)
1. Ekspor data user existing (`dumpdata auth.user auth.group`) dan buat snapshot backup penuh database.
2. Pada database baru/bersih dengan `AUTH_USER_MODEL = 'accounts.User'`, jalankan `migrate` dan `sync_roles`.
3. Jalankan skrip migrasi data (ETL) untuk memetakan record `auth.user` lama ke `accounts.User` (menjamin setiap user memiliki `email` unik, mempertahankan hash `password`, dan memetakan role + `Group`).
4. Verifikasi login, hash password, dan relasi foreign key sebelum switchover trafik.
