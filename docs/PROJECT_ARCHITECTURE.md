# PROJECT ARCHITECTURE — Sistem Informasi Penerbit Iwira

Dokumen ini menjelaskan arsitektur modular aplikasi Django untuk **Sistem Informasi Penerbit Iwira (PT Iwira Media Solusi)** berdasarkan hasil audit pada [PROJECT_AUDIT.md](file:///C:/laragon/www/iwira/docs/PROJECT_AUDIT.md).

---

## 1. Struktur Folder Proyek

```text
C:\laragon\www\iwira\
├── .venv\                       # Python 3.15.0 virtual environment (Django 6.1.3)
├── apps\
│   ├── __init__.py
│   ├── core\                    # Shared utilities, base mixins, permissions, & helpers lintas app
│   ├── accounts\                # Autentikasi, registrasi author, profil & manajemen peran user
│   ├── publisher\               # Profil resmi penerbit, layanan terbit, panduan penulis & kontak
│   ├── catalog\                 # Katalog buku, kategori, profil penulis, dan registri ISBN/KDT
│   ├── content\                 # Artikel, berita, pengumuman, dan ruang literasi
│   ├── submission\              # Alur pengajuan naskah (Author -> Penerbit -> Editor -> Terbit)
│   ├── communication\           # Diskusi/pesan antara Author, Editor, dan Penerbit pada naskah
│   ├── notifications\           # Notifikasi aktivitas sistem & pengiriman pesan/email
│   ├── public\                  # Presenter/views halaman publik (terintegrasi dengan templates/public)
│   └── dashboard\               # Presenter/views area administrasi terproteksi (templates/dashboard)
├── config\
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── docs\
│   ├── PROJECT_AUDIT.md
│   ├── PROJECT_ARCHITECTURE.md
│   └── TEMPLATE_INTEGRATION.md
├── media\                       # Penyimpanan file upload pengguna (naskah, cover buku, lampiran)
├── static\
│   ├── public\                  # Asset statis khusus halaman publik
│   └── dashboard\               # Asset statis khusus dashboard & autentikasi (TailAdmin)
├── templates\
│   ├── auth\                    # Template halaman autentikasi (/auth/login/, /auth/register/)
│   ├── public\                  # Template halaman publik (base, partials, components, pages)
│   ├── dashboard\               # Template dashboard terproteksi (base, partials, components, pages)
│   └── source\                  # Master template statis asli (READ-ONLY reference)
├── db.sqlite3
├── manage.py
└── requirements.txt
```

---

## 2. Tanggung Jawab Setiap Django App

| App | Namespace / Path | Tanggung Jawab Utama |
| --- | --- | --- |
| `apps.core` | `apps/core/` | Menyediakan pondasi bersama: base mixins, decorator/otorisasi peran (`Admin`, `Penerbit`, `Editor`, `Author`), helper umum, dan abstraksi lintas modul. |
| `apps.accounts` | `apps/accounts/` (`/auth/`) | Mengelola autentikasi Django (`login`, `logout`, `register`), verifikasi akun via email/kode unik, profil pengguna, dan manajemen peran kredensial. |
| `apps.publisher` | `apps/publisher/` | Mengelola informasi kelembagaan Penerbit Iwira (PT Iwira Media Solusi), paket layanan penerbitan, panduan penulis, serta data kontak & pesan konsultasi. |
| `apps.catalog` | `apps/catalog/` | Mengelola entitas katalog buku, kategori keilmuan, daftar & profil penulis, serta pencatatan ISBN/KDT Perpusnas. |
| `apps.content` | `apps/content/` | Mengelola artikel Ruang Literasi, berita, dan pengumuman penerbit. |
| `apps.submission` | `apps/submission/` | Mengelola alur kerja penerbitan (mini-OJS): submit draf naskah oleh Author, penunjukan Editor oleh Penerbit, proses review/revisi, dan pelacakan status terbit. |
| `apps.communication` | `apps/communication/` | Mengelola riwayat komunikasi dan catatan revisi antara Author, Editor, dan Penerbit terkait pengajuan naskah. |
| `apps.notifications` | `apps/notifications/` | Mengelola notifikasi dalam dashboard dan pemicu notifikasi email atas perubahan status naskah, penugasan editor, atau pesan baru. |
| `apps.public` | `apps/public/` (`/`) | Lapisan presentasi dan routing halaman publik yang mengonsumsi template `templates/public/` dan aset `static/public/`. |
| `apps.dashboard` | `apps/dashboard/` (`/dashboard/`) | Lapisan presentasi dan routing dashboard terproteksi (`@login_required`) yang mengonsumsi template `templates/dashboard/` dan aset `static/dashboard/`. |

---

## 3. Hubungan Antar-App

```mermaid
flowchart TD
    Core["apps.core (Shared Base, RBAC & Helpers)"]
    Accounts["apps.accounts (Auth, User & Roles)"]
    Publisher["apps.publisher (Identitas, Layanan, Panduan, Kontak)"]
    Catalog["apps.catalog (Buku, Kategori, Penulis, ISBN)"]
    Content["apps.content (Artikel & Pengumuman)"]
    Submission["apps.submission (Submit Naskah & Review)"]
    Communication["apps.communication (Pesan Author-Editor)"]
    Notifications["apps.notifications (Notifikasi Sistem)"]
    PublicUI["apps.public (Public Views & URLs)"]
    DashboardUI["apps.dashboard (Dashboard Views & URLs)"]

    Core --> Accounts
    Core --> Publisher
    Core --> Catalog
    Core --> Content
    Core --> Submission
    Core --> Communication
    Core --> Notifications

    Accounts --> Submission
    Accounts --> Communication
    Accounts --> Notifications
    Catalog --> Submission
    Submission --> Communication
    Submission --> Notifications
    Communication --> Notifications

    Publisher --> PublicUI
    Catalog --> PublicUI
    Content --> PublicUI

    Accounts --> DashboardUI
    Publisher --> DashboardUI
    Catalog --> DashboardUI
    Content --> DashboardUI
    Submission --> DashboardUI
    Communication --> DashboardUI
    Notifications --> DashboardUI
```

**Prinsip Ketergantungan**:
- `apps.core` tidak bergantung pada app domain lain.
- App domain (`publisher`, `catalog`, `content`, `submission`, `communication`, `notifications`) dapat merujuk ke `apps.core` dan `apps.accounts` (`AUTH_USER_MODEL`), namun menghindari circular import dengan menjaga alur dependensi searah (`submission` -> `catalog`/`accounts`, `communication`/`notifications` -> `submission`).
- `apps.public` dan `apps.dashboard` bertindak sebagai lapisan presentasi/orkestrasi URL & view tanpa mencampurkan asset CSS/JS antar kedua tema.

---

## 4. Konfigurasi Proyek (`config/settings.py` & `config/urls.py`)

- **`INSTALLED_APPS`**:
  - Bawaan Django: `django.contrib.admin`, `django.contrib.auth`, `django.contrib.contenttypes`, `django.contrib.sessions`, `django.contrib.messages`, `django.contrib.staticfiles`.
  - Modular Iwira: `apps.core`, `apps.accounts`, `apps.publisher`, `apps.catalog`, `apps.content`, `apps.submission`, `apps.communication`, `apps.notifications`, `apps.public`, `apps.dashboard`.
- **`TEMPLATES`**:
  - `DIRS`: `[BASE_DIR / 'templates']` dengan `APP_DIRS = True`.
  - Pemisahan template:
    - `templates/public/` → seluruh halaman publik (`apps.public`).
    - `templates/dashboard/` → seluruh halaman dashboard terproteksi (`apps.dashboard`).
    - `templates/auth/` → halaman autentikasi (`apps.accounts`: `login.html`, `register.html`, mewarisi `dashboard/auth_base.html`).
- **Static & Media Files**:
  - `STATIC_URL = '/static/'`
  - `STATICFILES_DIRS = [BASE_DIR / 'static']` (`static/public/` dan `static/dashboard/` terpisah)
  - `STATIC_ROOT = BASE_DIR / 'staticfiles'`
  - `MEDIA_URL = '/media/'`
  - `MEDIA_ROOT = BASE_DIR / 'media'` (disajikan otomatis oleh `config/urls.py` saat `DEBUG = True`)
- **Routing & Authentication**:
  - `ROOT_URLCONF = 'config.urls'` (`''` → `apps.public.urls`, `'auth/'` → `apps.accounts.urls`, `'dashboard/'` → `apps.dashboard.urls`, `'admin/'` → `admin.site.urls`).
  - `LOGIN_URL = 'auth:login'`
  - `LOGIN_REDIRECT_URL = 'dashboard:index'`
  - `LOGOUT_REDIRECT_URL = 'public:home'`
- **Environment Konfigurasi**:
  - Saat ini `config/settings.py` digunakan untuk fase pengembangan lokal (SQLite + `console.EmailBackend`). Pemisahan modul settings development/production belum dipecah karena belum diperlukan pada fase arsitektur ini dan tetap kompatibel untuk dikembangkan via environment variables pada tahap deployment.
