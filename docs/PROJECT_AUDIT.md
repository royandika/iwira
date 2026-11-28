# PROJECT AUDIT — Sistem Informasi Penerbit Iwira

Tanggal Audit: 28 November 2026  
Lokasi Root: `C:\laragon\www\iwira`

---

## 1. Kondisi Project Saat Ini

- **Framework & Runtime**: Django **6.1.3** berjalan di Python **3.15.0** dalam virtual environment `.venv`.
- **Pemeriksaan Sistem (`manage.py check`)**: `System check identified no issues (0 silenced).`
- **Konfigurasi Inti (`config/settings.py`)**:
  - `DEBUG = True`, `ALLOWED_HOSTS = []`.
  - `INSTALLED_APPS` memuat 6 aplikasi bawaan Django (`admin`, `auth`, `contenttypes`, `sessions`, `messages`, `staticfiles`) serta 3 aplikasi modular di bawah `apps/` (`apps.public`, `apps.accounts`, `apps.dashboard`).
  - `TEMPLATES[0]['DIRS']` diarahkan ke `[BASE_DIR / 'templates']` dengan `APP_DIRS = True`.
  - `STATIC_URL = '/static/'` dan `STATICFILES_DIRS = [BASE_DIR / 'static']`.
  - `MEDIA_URL` dan `MEDIA_ROOT` **belum dikonfigurasi** (diperlukan pada tahap upload naskah/cover).
  - Konfigurasi autentikasi aktif: `LOGIN_URL = 'auth:login'`, `LOGIN_REDIRECT_URL = 'dashboard:index'`, `LOGOUT_REDIRECT_URL = 'public:home'`.
  - Konfigurasi email (`MAILERS`): menggunakan `django.core.mail.backends.console.EmailBackend` (untuk pengembangan lokal).
- **Database & Migrasi**:
  - Engine: `django.db.backends.sqlite3` (`db.sqlite3`).
  - Migrasi bawaan Django (`admin`, `auth`, `contenttypes`, `sessions`) seluruhnya sudah teraplikasi (`[X]`).
  - **Belum ada model domain dan migrasi khusus** pada `apps.public`, `apps.accounts`, maupun `apps.dashboard`. Data katalog buku, penulis, dan artikel saat ini disuplai dari data statis Python (`apps/public/data.py`) serta akun pengguna bawaan `django.contrib.auth.models.User`.
- **Autentikasi Saat Ini**:
  - Menggunakan sistem autentikasi standar Django (`django.contrib.auth`) melalui `apps/accounts/` (`login`, `register`, `logout`) dengan proteksi `@login_required` di seluruh rute `apps/dashboard/`.
  - Belum tersedia mekanisme RBAC/peran terstruktur (Admin, Penerbit, Editor, Author) maupun alur verifikasi email aktif via kode unik/token seperti yang dirumuskan pada `deskripsi.txt`.
- **Integrasi Template & Static**:
  - Template statis sumber di `templates/source/template-public-pages` (72 file) dan `templates/source/tailadmin-dashboard-template` (153 file) sudah tersalin asetnya ke `static/public/` (43 file) dan `static/dashboard/` (135 file), serta telah dikonversi ke inheritance Django pada `templates/public/` dan `templates/dashboard/`.

---

## 2. Struktur Project

```text
C:\laragon\www\iwira\
├── .venv\                       # Python 3.15.0 virtual environment
├── apps\
│   ├── __init__.py
│   ├── accounts\                # Modul autentikasi (/auth/login/, /auth/register/, /auth/logout/)
│   │   ├── apps.py
│   │   ├── forms.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── dashboard\               # Modul dashboard (/dashboard/*)
│   │   ├── apps.py
│   │   ├── urls.py
│   │   └── views.py
│   └── public\                  # Modul halaman publik (/, /katalog/, /penulis/, /blog/, /kontak/, dll.)
│       ├── apps.py
│       ├── data.py
│       ├── urls.py
│       └── views.py
├── config\
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── docs\
│   └── TEMPLATE_INTEGRATION.md
├── prompt\
│   ├── prompt_00.md
│   └── prompt_01.md
├── static\
│   ├── public\                  # 43 file (css, js, images, banner-pattern.svg, favicon.ico)
│   └── dashboard\               # 135 file (css, js, images, favicon.ico)
├── templates\
│   ├── public\                  # Base, partials, components, pages publik
│   ├── dashboard\               # Base, auth_base, partials, components, pages dashboard & auth
│   └── source\                  # Master template statis asli (READ-ONLY)
│       ├── template-public-pages\
│       └── tailadmin-dashboard-template\
├── db.sqlite3
├── deskripsi.txt
├── manage.py
├── PROJECT_RULES.md             # Saat ini masih kosong (0 bytes)
└── requirements.txt
```

---

## 3. Teknologi yang Digunakan

- **Backend**: Python `3.15.0`, Django `6.1.3`, SQLite (`db.sqlite3`), Django Template Engine, Django Auth & Messages Framework.
- **Frontend Public (`templates/public` & `template-public-pages`)**:
  - Tailwind CSS v4 (hasil build Astro: `static/public/css/MainLayout.CKfR9JkY.css`).
  - Preline UI (`hs-collapse`, `hs-dark-mode`, `hs-tab`, `hs-accordion`).
  - Lenis Smooth Scroll (`MainLayout.astro_astro_type_script_index_0_lang.D5PEKc2Q.js`).
  - Astro Prefetch script (`page.B9rN1Mby.js`).
  - Google Fonts: `Cinzel Decorative` (700) dan `Dancing Script` (600, 700).
- **Frontend Dashboard (`templates/dashboard` & `tailadmin-dashboard-template`)**:
  - TailAdmin berbasis Tailwind CSS v4 (`static/dashboard/css/style.css`).
  - Google Font: `Outfit` (`100..900` via CSS `@import`).
  - Alpine.js + `$persist` + `@alpinejs/collapse` + custom `$t` i18n store (`static/dashboard/js/bundle.js`).
  - ApexCharts, Flatpickr, dan jsVectorMap (terbundel dalam `bundle.js`).

---

## 4. Struktur Public Template (`templates/public`)

- **Base Layout**: `templates/public/base.html`
  - Mengatur `<head>`, inisialisasi tema gelap (`hs_theme` pada `localStorage`), Lenis smooth scroll, `MainLayout.CKfR9JkY.css`, `navbar.html`, `alerts.html`, blok `content`, `footer.html`, serta script Preline UI (`Zp9N026Q.js`).
- **Partials (`templates/public/partials/`)**:
  - `navbar.html`: Navigasi sticky glassmorphic (`Beranda`, `Katalog Buku`, `Layanan Terbit`, `Penulis`, `Kontak`, `Masuk`/`Dashboard`, toggle dark/light mode, menu responsif mobile).
  - `footer.html`: Footer 5 kolom dengan informasi penerbit, tautan navigasi, form langganan RSS FeedBurner, copyright dinamis, dan ikon sosial media.
  - `breadcrumbs.html`: Navigasi jejak halaman (`Beranda / ...`).
  - `pagination.html`: Navigasi paginasi berbasis `page_obj`.
  - `alerts.html`: Renderer `django.contrib.messages`.
- **Reusable Components (`templates/public/components/`)**:
  - `book_card.html`: Kartu buku katalog (`ISBN`, judul, penulis, ringkasan, halaman/ukuran/tahun, harga cetak & e-book, tombol detail & WhatsApp).
  - `author_card.html`: Kartu profil penulis dengan avatar, bidang, afiliasi, dan jumlah terbitan.
  - `article_card.html`: Kartu artikel/blog dengan gambar overlay gradien dan profil penulis.
- **Pages (`templates/public/pages/`)**:
  - `home.html`, `about.html`, `services.html`, `author_guide.html`, `catalog.html`, `book_detail.html`, `authors.html`, `author_detail.html`, `blog.html`, `blog_detail.html`, `contact.html`, `404.html`.
- **Aset & Catatan Visual**:
  - Sumber asli (`templates/source/template-public-pages`) mencakup juga halaman `admin/` (Decap CMS statis) dan duplikasi rute bahasa Inggris (`contact/`, `services/`) yang tidak perlu dijadikan runtime Django.
  - `MainLayout.CKfR9JkY.css` bergantung pada path relatif `../banner-pattern.svg`.

---

## 5. Struktur Dashboard Template (`templates/dashboard`)

- **Base Layouts**:
  - `templates/dashboard/base.html`: Layout utama dashboard dengan `preloader.html`, `sidebar.html`, `header.html`, `alerts.html`, blok `breadcrumbs`, blok `content`, `footer.html`, serta `bundle.js`.
  - `templates/dashboard/auth_base.html`: Layout split-screen 2 kolom untuk halaman autentikasi (`login.html`, `register.html`) dengan panel branding dan floating dark-mode toggle.
- **Partials (`templates/dashboard/partials/`)**:
  - `preloader.html`: Spinner preloader saat load.
  - `sidebar.html`: Sidebar collapsible desktop/mobile dengan grup menu `MENU UTAMA` (`Dashboard`, `Penerbitan`, `Administrasi`, `Profil Pengguna`) dan `LAINNYA` (`Website Publik`).
  - `header.html`: Topbar sticky dengan tombol toggle sidebar, search bar (`⌘K`), theme toggler, dropdown notifikasi, dan dropdown profil pengguna + form `POST` logout.
  - `breadcrumbs.html`, `footer.html`, `alerts.html`, `pagination.html`.
- **Reusable Components (`templates/dashboard/components/`)**:
  - `stat_card.html`: Kartu metrik statistik dengan ikon dan badge persentase/status.
  - `data_table.html`: Pembungkus tabel responsif dengan header, tombol aksi, dan paginasi.
  - `form_field.html`: Renderer field Django Form dengan label, tanda wajib (`*`), helper text, dan error state.
  - `modal.html`: Dialog modal Alpine.js (`backdrop-blur`).
- **Pages (`templates/dashboard/pages/`)**:
  - Autentikasi: `auth/login.html`, `auth/register.html`.
  - Dashboard & Manajemen: `index.html`, `books.html`, `authors.html`, `categories.html`, `isbn.html`, `articles.html`, `users.html`, `publisher.html`, `profile.html`, `settings.html`.

---

## 6. Daftar Dependency

### Python Dependencies (`requirements.txt` & `.venv`)
| Package | Versi | Keterangan |
| --- | --- | --- |
| `Django` | `6.1.3` | Web framework utama |
| `asgiref` | `3.13.0` | ASGI support untuk Django |
| `sqlparse` | `0.6.1` | Parser SQL untuk Django ORM |
| `tzdata` | `2026.6` | Data zona waktu Windows |

### Frontend Dependencies
- **Public**:
  - Tailwind CSS v4 (precompiled static CSS)
  - Preline UI (bundled JS)
  - Lenis (`1.3.25`, bundled JS)
  - Google Fonts CDN (`Cinzel Decorative`, `Dancing Script`)
- **Dashboard**:
  - Tailwind CSS v4 TailAdmin (precompiled static CSS)
  - Alpine.js + `@alpinejs/persist` + `@alpinejs/collapse` (bundled in `bundle.js`)
  - ApexCharts, Flatpickr, jsVectorMap (bundled in `bundle.js`)
  - Google Fonts CDN (`Outfit`)

---

## 7. Potensi Konflik

1. **Konflik CSS/JS Public vs Dashboard**:
   - Kedua template menggunakan Tailwind CSS v4 dengan konfigurasi token berbeda (Public: `orange-400`/`yellow-500`/`neutral-*` + Preline; Dashboard: `brand-500`/`gray-*` + Alpine). Tidak boleh dimuat bersamaan di satu layout yang sama.
2. **Konflik Kunci Dark Mode di `localStorage`**:
   - Public menggunakan key `hs_theme` (`'dark'` / `'default'`), sedangkan Dashboard/TailAdmin menggunakan key `darkMode` (`true` / `false`). Keduanya sama-sama memanipulasi class `.dark` pada `<html>` sehingga transisi antar halaman publik dan dashboard tidak otomatis sinkron jika tidak ditangani.
3. **Konflik Path Relatif dalam Bundle Statis**:
   - `MainLayout.CKfR9JkY.css` memakai `url('../banner-pattern.svg')` sehingga struktur relatif `static/public/css/` terhadap `static/public/banner-pattern.svg` harus dijaga.
   - `bundle.js` pada source TailAdmin memakai path relatif `./images/...` (perlu selalu mengarah ke `/static/dashboard/images/...` pada file hasil salinan agar tidak 404 pada URL bersarang seperti `/dashboard/books/`).
4. **Penamaan App `auth`**:
   - `deskripsi.txt` menyebut nama modul `auth`. Penggunaan nama app Python `auth` berpotensi bertabrakan dengan `django.contrib.auth`; penggunaan `apps/accounts` dengan URL prefix `/auth/` dan `app_name = 'auth'` menghindari konflik impor modul sambil mempertahankan URL dan namespace `auth`.
5. **Template Source di Dalam `templates/source/`**:
   - Karena `TEMPLATES[0]['DIRS']` menunjuk ke `templates/`, folder `templates/source/` ikut berada di bawah direktori template root. Pastikan tidak ada view Django yang merujuk ke prefix `source/...` dan pertimbangkan kebijakan isolasi/deployment agar file `.zip`/`.bat` di `templates/source/` tidak ikut terekspos saat `collectstatic`/packaging.
6. **Kompatibilitas Ekosistem Python 3.15.0**:
   - Python 3.15 masih sangat baru; bila nanti menambah paket pihak ketiga (mis. `Pillow` untuk upload gambar, `python-dotenv`, `whitenoise`), perlu memastikan ketersediaan binary wheel untuk Python 3.15 di Windows.
7. **Sisa Referensi Brand Template Awal di Source**:
   - Beberapa file sumber public (seperti `404.html` dan `blog/`) masih memiliki metadata/teks sisa `ScrewFast` yang perlu dipastikan bersih di template Django.

---

## 8. Rekomendasi Struktur Django

Pertahankan pemisahan modular yang sudah terbentuk dan lengkapi secara bertahap sesuai domain Sistem Informasi Penerbit Iwira (`deskripsi.txt`):

```text
C:\laragon\www\iwira\
├── config\                  # Settings, root URLs, WSGI/ASGI (tambahkan split settings/env jika siap produksi)
├── apps\
│   ├── accounts\            # User/Profile/Role (Admin, Penerbit, Editor, Author) + Email Verification
│   ├── public\              # Landing pages, Katalog Buku, Profil Penulis, Artikel/Pengumuman, Kontak
│   ├── catalog\ (opsional)  # Atau tetap di apps/public + apps/publishing untuk Buku, Kategori, Penulis, ISBN
│   ├── submissions\         # Alur submit naskah Author -> Penugasan Editor -> Review/Revisi -> Terbit
│   └── dashboard\           # Views/CRUD terproteksi per role
├── templates\
│   ├── public\
│   └── dashboard\
├── static\
│   ├── public\
│   └── dashboard\
├── media\                   # Upload file naskah (.docx/.pdf) & cover buku (via MEDIA_ROOT)
└── docs\
```

---

## 9. Rekomendasi Tahapan Implementasi

1. **Tahap 1 — Finalisasi Aturan Proyek & Konfigurasi Media/Environment**
   - Lengkapi `PROJECT_RULES.md` (saat ini kosong) dengan standar coding, role akses, dan konvensi repo.
   - Siapkan konfigurasi `MEDIA_URL` / `MEDIA_ROOT`, `STATIC_ROOT`, serta variabel lingkungan (`.env`) untuk `SECRET_KEY`, `DEBUG`, dan SMTP email.
2. **Tahap 2 — Perancangan Model Database & Migrasi Awal**
   - Model User & Role (`admin`, `penerbit`, `editor`, `author`) + tabel `EmailVerificationToken` (kode unik / link verifikasi).
   - Model Master Konten (`PublisherProfile`, `Category`, `AuthorProfile`, `Book`, `ISBNRecord`, `Article`, `ServicePackage`, `ContactInquiry`).
   - Model Alur Submit Naskah (`ManuscriptSubmission`, `SubmissionStatusHistory`, `EditorialAssignment`, `SubmissionMessage/Comment`).
3. **Tahap 3 — Autentikasi Mandiri & Verifikasi Email (`apps/accounts`)**
   - Integrasikan alur sign-up Author dengan pengiriman kode unik / link verifikasi via email, aktivasi akun (`is_active`), serta redirect dashboard berdasarkan role.
4. **Tahap 4 — Integrasi Data Dinamis Public (`apps/public`)**
   - Migrasikan data statis dari `apps/public/data.py` ke QuerySet ORM (`Book`, `AuthorProfile`, `Article`, `Category`), aktifkan pencarian, filter kategori server-side, dan simpan pesan form kontak ke database.
5. **Tahap 5 — Dashboard Role-Based & CRUD (`apps/dashboard`)**
   - Terapkan decorator/mixin permission berbasis role (`Admin`, `Penerbit`, `Editor`, `Author`).
   - Implementasikan CRUD Buku, Penulis, Kategori, ISBN, Artikel, Pengumuman, Layanan, Data Penerbit, dan Manajemen Pengguna.
6. **Tahap 6 — Sistem Submit Naskah (Mini-OJS Penerbit)**
   - Author submit draf naskah & pantau progres; Penerbit menunjuk Editor; Editor mengulas, memberi catatan revisi, memperbarui status hingga siap pengajuan ISBN & terbit.
7. **Tahap 7 — Pengujian & Hardening**
   - Unit/integration test untuk permission antar role, validasi upload file (ekstensi & ukuran), CSRF, dan verifikasi visual lintas viewport.

---

## 10. Risiko Teknis yang Harus Diperhatikan

- **Keamanan Upload File Naskah**: Naskah `.doc/.docx/.pdf` dan gambar cover harus divalidasi tipe MIME/ekstensi serta ukuran maksimalnya, serta disimpan di `MEDIA_ROOT` dengan kontrol akses (naskah mentah tidak boleh dapat diakses publik secara langsung).
- **Otorisasi Lintas Peran (Privilege Escalation)**: Setiap endpoint dashboard harus memeriksa role pengguna (misalnya Author hanya boleh mengakses draf miliknya sendiri, Editor hanya naskah yang ditugaskan kepadanya), bukan hanya `@login_required`.
- **Ketergantungan CDN Eksternal untuk Font**: Font `Cinzel Decorative`, `Dancing Script`, dan `Outfit` saat ini dimuat via Google Fonts (`fonts.googleapis.com`). Pada lingkungan intranet/offline, font akan fallback ke font sistem jika tidak di-self-host.
- **Konfigurasi Email `console.EmailBackend`**: Pada `config/settings.py`, backend email masih console; fitur verifikasi email registrasi Author di produksi membutuhkan konfigurasi SMTP yang valid serta penanganan kedaluwarsa token.
- **Database SQLite untuk Konkurensi Tinggi**: `db.sqlite3` memadai untuk tahap pengembangan dan trafik awal, tetapi untuk produksi multi-user dengan unggah naskah simultan perlu dipertimbangkan migrasi ke PostgreSQL.
- **Keamanan `SECRET_KEY` & `DEBUG`**: Pastikan `SECRET_KEY` produksi tidak hardcoded di `settings.py` dan `DEBUG` diset `False` saat deployment.
