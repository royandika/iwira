# LAPORAN ANALISIS REVERSE ENGINEERING & AUDIT TEKNIS SISTEM INFORMASI PENERBITAN BUKU — PENERBIT IWIRA

**Identitas Proyek:** Sistem Informasi Penerbitan Buku — Penerbit Iwira (`PT Iwira Media Solusi`)  
**Lokasi Workspace:** `C:\laragon\www\iwira`  
**Tanggal Analisis:** 4 Desember 2026  
**Versi Teknologi Terverifikasi:** Python `3.15.0` · Django `6.1.3` · PostgreSQL (Supabase Pooler) · `psycopg[binary] 3.3.9` · `Pillow 13.0.0` · `asgiref 3.13.0` · `sqlparse 0.6.1` · `tzdata 2026.6`  
**Sifat Laporan:** Analisis *read-only* berbasis inspeksi langsung *source code*, skema database aktual (`PostgreSQL` & `db.sqlite3`), serta konfigurasi runtime tanpa mengubah kode maupun data proyek.

---

## Daftar Isi

1. [Executive Summary](#1-executive-summary)
2. [Project Overview & Technology Stack](#2-project-overview--technology-stack)
3. [System Architecture](#3-system-architecture)
4. [Application & Module Inventory](#4-application--module-inventory)
5. [Business Process Analysis](#5-business-process-analysis)
6. [Database Architecture & Data Dictionary](#6-database-architecture--data-dictionary)
7. [Entity Relationship Analysis](#7-entity-relationship-analysis)
8. [Algorithm & Business Logic Analysis](#8-algorithm--business-logic-analysis)
9. [Application Workflow & Data Flow](#9-application-workflow--data-flow)
10. [User Interface Analysis](#10-user-interface-analysis)
11. [Security Audit](#11-security-audit)
12. [Integration & Deployment Architecture](#12-integration--deployment-architecture)
13. [Code Quality & Technical Debt](#13-code-quality--technical-debt)
14. [Identified Issues & Risk Assessment](#14-identified-issues--risk-assessment)
15. [Recommendations & Improvement Roadmap](#15-recommendations--improvement-roadmap)
16. [Conclusion](#16-conclusion)
17. [Appendices](#17-appendices)

---

## 1. Executive Summary

Sistem Informasi Penerbitan Buku **Penerbit Iwira** adalah aplikasi web monolitik modular berbasis **Django 6.1.3** dan **Python 3.15.0** yang mengintegrasikan portal website publik, manajemen alur pengajuan dan penelaahan (*peer review*) naskah buku, manajemen produksi dan registrasi ISBN, kurasi katalog komersial beserta tautan kanal penjualan (*marketplace*), pengelolaan artikel literasi, serta komunikasi editorial terstruktur.

Berdasarkan inspeksi langsung terhadap seluruh basis kode (`18.573` baris kode Python di `apps/`, `config/`, dan `manage.py`; `88` berkas template HTML aktif dengan `6.596` LOC), basis data aktual **PostgreSQL Supabase** (`34` tabel, `41` catatan migrasi), serta snapshot lokal **`db.sqlite3`** (`35` tabel, `37` catatan migrasi), berikut ringkasan temuan utama:

- **Kekuatan Arsitektur & Keamanan (`AUD-12`):** Pemisahan media publik (`DynamicPublicMediaStorage`) dan berkas privat (`PrivateManuscriptStorage`) dirancang secara matang. Berkas naskah (`.pdf`, `.doc`, `.docx` maks. `15 MB`) dan lampiran pesan (maks. `10 MB`) divalidasi menggunakan *magic bytes* serta struktur internal arsip ZIP DOCX (`[Content_Types].xml`), disimpan di penyimpanan privat tanpa URL publik, dan hanya dapat diunduh melalui *streaming* `FileResponse` terotorisasi dengan sanitasi nama berkas (`get_valid_filename`). Proteksi akses menggabungkan dekorator `@role_required` dan `@permission_required` serta filter kepemilikan (*anti-IDOR*), sedangkan seluruh tabel dinamis DataTables merender HTML secara aman via `format_html` tanpa filter `|safe`.
- **Risiko Kritis Kesiapan Deployment (`AUD-01`, `AUD-02`):** Konfigurasi `vercel.json` hanya menyertakan `{apps/public/**,templates/public/**}` dalam `includeFiles`, sehingga pada target *serverless* Vercel seluruh modul dan template dashboard/autentikasi/email berisiko tidak ikut terpaket. Selain itu, penyimpanan pengaturan SEO website (`WebsiteSeoSettingsView`) menulis langsung ke berkas lokal `private_data/website_seo.json`, yang akan gagal pada sistem berkas *read-only* di lingkungan *serverless*.
- **Celah Logika & Utang Teknis (`AUD-03` – `AUD-11`):** Teridentifikasi beberapa inkonsistensi implementasi, antara lain logika *fallback* katalog publik (`_using_db_catalog()`) yang memeriksa status `Publication.PUBLISHED` tanpa mengecek keberadaan `CatalogListing` aktif, koeksistensi model pesan *legacy* (`EditorialMessage`) dengan sistem percakapan modern (`Conversation`/`Message`), direktori penulis (`/penulis/` dan `dt_authors`) yang masih sepenuhnya statis dari `apps/public/data.py`, editor Quill yang membuang format HTML saat simpan (`quill.getText()`), dua aplikasi kosong/legacy (`apps.notifications` dan `apps.publisher`), serta *schema drift* antara `db.sqlite3` dan database aktif PostgreSQL.

> **Konvensi Pelaporan:** Dalam seluruh dokumen ini, setiap pernyataan dibedakan secara eksplisit antara **Fakta Implementasi** (diverifikasi langsung dari baris kode/skema database), **Inferensi Teknis** (dampak arsitektural yang disimpulkan dari fakta), dan **Rekomendasi** (langkah perbaikan yang disarankan).

---

## 2. Project Overview & Technology Stack

### 2.1 Identitas & Tujuan Sistem
Aplikasi dirancang untuk mengelola dua wajah layanan **PT Iwira Media Solusi (Penerbit Iwira)**:
1. **Portal Website Publik (`apps.public`):** Etalase profil penerbit, layanan penerbitan, panduan penulis, katalog buku ber-ISBN beserta tautan pembelian, direktori penulis, ruang literasi/artikel, dan formulir kontak publik.
2. **Portal Dashboard Terpadu (`apps.dashboard` & `apps.accounts`):** Ruang kerja berbasis peran (*Role-Based Access Control*) bagi empat aktor internal/eksternal terautentikasi: **Admin**, **Publisher**, **Editor**, dan **Author**.

### 2.2 Tumpukan Teknologi (*Technology Stack*) Terverifikasi

| Lapisan | Komponen / Pustaka | Versi / Spesifikasi Aktual | Sumber Verifikasi |
|---|---|---|---|
| **Bahasa & Runtime** | Python | `3.15.0` (`.venv`) | Eksekusi `.venv\Scripts\python.exe` |
| **Framework Web** | Django | `6.1.3` (`asgiref==3.13.0`, `sqlparse==0.6.1`) | `requirements.txt` & runtime |
| **Driver & Media** | `psycopg[binary]`, `Pillow`, `tzdata` | `psycopg 3.3.9`, `Pillow 13.0.0`, `tzdata 2026.6` | `requirements.txt` & `.venv` |
| **Basis Data Utama (Aktif)** | PostgreSQL (Supabase Transaction Pooler) | Host `aws-0-ap-south-1.pooler.supabase.com:6543`, SSL `require`, `34` tabel | `.env`, `config/settings.py`, inspeksi live |
| **Basis Data Lokal (Snapshot)** | SQLite 3 (`db.sqlite3`) | `35` tabel (tertinggal 4 migrasi dari skema kode) | `db.sqlite3` mode *read-only* |
| **Object Storage** | Custom REST Client `urllib.request` ke Supabase Storage v1 | Bucket `iwira-public-media` & `iwira-private-media` | `apps/core/storage.py` |
| **Frontend Publik** | Tailwind CSS v4 (kompilasi statis `MainLayout.CKfR9JkY.css`) + Google Fonts | `Cinzel Decorative`, `Dancing Script` | `templates/public/base.html` |
| **Frontend Dashboard** | TailAdmin Tailwind, Alpine.js (`bundle.js`), jQuery, DataTables, SweetAlert2, Quill.js | Seluruh aset di-hosting lokal di `static/` | `templates/dashboard/base.html` |
| **Server & Target Deploy** | WSGI (`config/wsgi.py`), ASGI (`config/asgi.py`), Vercel | `vercel.json` (`app = application`) | `vercel.json`, `config/wsgi.py` |

### 2.3 Struktur Direktori Utama Workspace

```text
iwira/
├── config/                     # Konfigurasi inti Django (settings.py, urls.py, wsgi.py, asgi.py)
├── apps/                       # 10 aplikasi domain & antarmuka (accounts, catalog, communication, content, core, dashboard, notifications, public, publisher, submission)
├── templates/                  # Template aktif: auth/ (11), dashboard/ (51), emails/ (7), public/ (23) + source/ (225 referensi TailAdmin)
├── static/                     # Aset statis: dashboard/ (144 file), public/ (43 file), vendor/quill/ (5 file)
├── private_data/               # Pengaturan SEO website lokal (website_seo.json) & .htaccess
├── media/ & private_media/     # Direktori penyimpanan media lokal fallback (jika Supabase Storage nonaktif)
├── manage.py, requirements.txt, vercel.json, .env.example, db.sqlite3
```

---

## 3. System Architecture

### 3.1 System Context Diagram
Diagram konteks berikut menggambarkan batas sistem Penerbit Iwira serta seluruh interaksi dengan lima kelompok aktor pengguna dan lima dependensi infrastruktur eksternal/lokal berdasarkan kode aktual.

![Diagram 01 — System Context Diagram](./diagrams/svg/01_system_context.svg)

**Legenda & Penjelasan Interpretatif (Diagram 01):**  
- **Kotak Biru (Aktor):** Lima entitas pengguna aktual: *Pengunjung Publik* (tanpa login), `Author`, `Editor`, `Publisher`, dan `Admin`.  
- **Kotak Hitam (Sistem):** Aplikasi monolitik Django 6.1.3 sebagai pusat pemrosesan logika penerbitan.  
- **Garis Putus-Putus (Eksternal/Persistensi):** Koneksi ORM ke PostgreSQL Supabase (`:6543`), komunikasi REST API HTTPS ke dua bucket Supabase Storage (`iwira-public-media` dan `iwira-private-media`), pengiriman email melalui SMTP backend, serta operasi baca/tulis berkas lokal `private_data/website_seo.json`.

### 3.2 High-Level System Architecture
Secara arsitektural, aplikasi menerapkan pola **Modular Layered Monolith** di atas Django MVT (*Model-View-Template*) yang diperkaya dengan lapisan *Domain Services* (`workflow.py`, `services.py`) untuk memisahkan logika bisnis kompleks dari *HTTP Views*.

![Diagram 02 — High-Level System Architecture](./diagrams/svg/02_high_level_architecture.svg)

**Legenda & Penjelasan Interpretatif (Diagram 02):**  
1. **Lapisan Presentasi (Kuning):** Memisahkan estetika portal publik (`templates/public/`) dari antarmuka operasional dashboard (`templates/dashboard/`).  
2. **Lapisan Gateway & Middleware (Biru Muda):** `config/wsgi.py` meneruskan request melewati tepat **7 middleware** (`SecurityMiddleware`, `SessionMiddleware`, `CommonMiddleware`, `CsrfViewMiddleware`, `AuthenticationMiddleware`, `MessageMiddleware`, `XFrameOptionsMiddleware` pada `config/settings.py:137-145`) menuju `config/urls.py`.  
3. **Lapisan Aplikasi & Domain Services (Indigo):** Views pada `apps/dashboard/views.py` dan `apps/dashboard/datatables_views.py` mendelegasikan aturan status dan transaksi atomik ke `apps/submission/workflow.py`, `apps/catalog/services.py`, dan `apps/communication/services.py`.  
4. **Lapisan Persistensi & Integrasi (Hijau):** Abstraksi storage pada `apps/core/storage.py` memilih penyimpanan lokal atau Supabase Storage secara dinamis melalui `DynamicPublicMediaStorage` dan `PrivateManuscriptStorage`.

### 3.3 Konfigurasi Django & Middleware (`config/settings.py`)
- **Pemuatan Konfigurasi (`.env`):** `config/settings.py:14-35` mengimplementasikan fungsi kustom `_load_dotenv()` (tanpa dependensi eksternal `python-dotenv`) untuk memuat variabel lingkungan sebelum `SECRET_KEY`, `DEBUG`, dan `DATABASE_URL` dibaca.
- **Manajemen `SECRET_KEY` (`config/settings.py:55-68`):** Jika `DJANGO_SECRET_KEY` kosong, saat `DEBUG=True` sistem otomatis membuat/membaca berkas `.dev_secret_key`; saat `DEBUG=False`, sistem mewajibkan `DJANGO_SECRET_KEY` atau membangkitkan `ImproperlyConfigured` (kecuali saat perintah `collectstatic`).
- **Context Processors (`config/settings.py:157-170`):** Menambahkan 3 *custom context processors*: `apps.dashboard.context_processors.dashboard_navigation`, `dashboard_notifications`, dan `system_settings_context` di samping 4 bawaan Django.

### 3.4 Application Module Diagram
Diagram berikut memetakan pengelompokan 10 aplikasi internal di bawah `apps/` beserta status aktivasinya.

![Diagram 03 — Application Module Diagram](./diagrams/svg/03_application_modules.svg)

**Penjelasan Interpretatif (Diagram 03):**  
Arsitektur modul terbagi menjadi empat klaster jelas: **Fondasi (`core`, `accounts`)**, **Domain Bisnis (`submission`, `catalog`, `communication`, `content`)**, **Antarmuka (`public`, `dashboard`)**, serta dua modul **Legacy/Kosong (`publisher`, `notifications`)** yang tetap terdaftar di `INSTALLED_APPS` (`config/settings.py:119-135`) namun tidak memiliki model aktif (`0 model`).

---

## 4. Application & Module Inventory

Inventaris lengkap tersedia dalam berkas terstruktur [`inventory/modules_inventory.csv`](./inventory/modules_inventory.csv). Tabel berikut merangkum seluruh 10 aplikasi internal proyek:

| App (`apps.*`) | Status | Model | Migrasi | File `.py` | LOC Python | URL / Admin / Tests | Fungsi & Tanggung Jawab Utama |
|---|---|---:|---:|---:|---:|---|---|
| `apps.core` | Aktif | 2 | 4 | 17 | 1.025 | Ya / Ya / Ya | Audit `ActivityLog`, `SystemSettings` singleton, Storage Supabase/Lokal, sinyal *orphan cleanup* & SQLite WAL |
| `apps.accounts` | Aktif | 2 | 1 | 17 | 1.531 | Ya / Ya / Ya | Custom `User` (login email, 4 role), `UserProfile`, registrasi, verifikasi email bertanda tangan, RBAC Groups |
| `apps.submission` | Aktif | 5 | 3 | 14 | 2.181 | Ya / Ya / Ya | State machine 9 status naskah, versi berkas privat, penugasan editor, peer review, histori transisi |
| `apps.catalog` | Aktif | 7 | 5 | 14 | 2.205 | Ya / Ya / Ya | Kategori, master `Book`, `BookAuthor`, produksi `Publication` & ISBN, `SalesChannel`, `CatalogListing` |
| `apps.communication` | Aktif (Ganda) | 7 | 3 | 13 | 1.469 | Ya / Ya / Ya | `ContactMessage`, `Conversation`/`Message`/`MessageAttachment`, `EditorialMessage` (legacy), `Notification`, `EmailNotificationLog` |
| `apps.content` | Aktif | 1 | 3 | 14 | 506 | Ya / Ya / Tidak | Manajemen artikel `Article` (Berita, Pengumuman, Literasi) dengan dukungan penjadwalan (`scheduled_for`) |
| `apps.public` | Aktif | 0 | 0 | 9 | 2.219 | Ya / Tidak / Ya | Rute website publik, layanan agregasi & *fallback* (`data.py`), penyimpanan SEO JSON (`website_seo.json`) |
| `apps.dashboard` | Aktif | 0 | 0 | 14 | 6.742 | Ya / Tidak / Ya | Portal UI terpadu 4 role, 53 rute view/aksi, 12 endpoint DataTables JSON, 19 Form classes, *dynamic sidebar* |
| `apps.publisher` | Legacy Kosong | 0 | 4 | 12 | 191 | Ya / Tidak / Tidak | Cangkang bekas profil penerbit; seluruh model telah dihapus di migrasi `0002` & `0004` |
| `apps.notifications` | Kosong | 0 | 0 | 8 | 16 | Ya / Tidak / Tidak | Placeholder app tanpa model, view, atau logika bisnis (notifikasi ditangani di `apps.communication`) |
| **Total (`apps/*`)** | **8 Aktif / 2 Kosong** | **24** | **23** | **132** | **18.085** | — | Ditambah `config/` (`466 LOC`) dan `manage.py` (`22 LOC`) = **`18.573 LOC` Python total** |

### Analisis Mendalam per Modul Utama
1. **`apps.accounts` (`1.531 LOC`):** Menggantikan model `User` bawaan Django melalui `AUTH_USER_MODEL = 'accounts.User'` dengan `USERNAME_FIELD = 'email'`. Menegakkan verifikasi email sebelum login (`EmailAuthenticationForm.confirm_login_allowed` di `apps/accounts/forms.py:139-148`) dan menyinkronkan 4 Django `Group` (`ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR`) secara otomatis via sinyal `post_migrate` (`apps/accounts/signals.py`).
2. **`apps.core` (`1.025 LOC`):** Menyediakan infrastruktur lintas modul: `ActivityLog` (`log_activity()`), `SystemSettings` (pola singleton ber-`pk=1`), *storage backend* `SupabasePublicStorage` / `SupabasePrivateStorage` / `DynamicPublicMediaStorage` (`apps/core/storage.py`), serta pembersihan media yatim (*orphan cleanup*) pada sinyal `pre_save` dan `post_delete` di dalam `transaction.on_commit()` (`apps/core/signals.py`).
3. **`apps.submission` (`2.181 LOC`):** Jantung proses editorial penerbitan. Mengelola kode unik naskah (`IWR-YYYY-0001`), pembatasan transisi melalui kamus `ALLOWED_TRANSITIONS`, penguncian nomor versi inkremental (`ManuscriptVersion`), penugasan `EditorAssignment`, serta formulir telaah `EditorialReview`.
4. **`apps.catalog` (`2.205 LOC`):** Memisahkan secara bersih antara **entitas karya bibliografis (`Book`)**, **edisi/status produksi & legalitas ISBN (`Publication`)**, dan **penawaran komersial publik (`CatalogListing` + `CatalogListingChannel`)**. Pemisahan ini mencegah naskah yang baru ber-ISBN namun belum dikurasi harga/deskripsinya langsung bocor ke etalase publik.
5. **`apps.communication` (`1.469 LOC`):** Menyimpan dua generasi arsitektur komunikasi: pesan flat 1-ke-1 `EditorialMessage` dan thread naskah terstruktur `Conversation` → `Message` → `MessageAttachment`. Selain itu mengelola `Notification` in-app dan `EmailNotificationLog` dengan `idempotency_key` untuk mencegah pengiriman email ganda.
6. **`apps.dashboard` (`6.742 LOC`):** Merupakan modul terbesar (`37%` dari total Python LOC). Menyimpan seluruh *controller views* (`views.py`, `1.949 LOC`), 12 endpoint AJAX DataTables (`datatables_views.py`, `801 LOC`), 19 kelas form (`forms.py`, `1.055 LOC`), konfigurasi menu berbasis hak akses (`navigation.py`, `312 LOC`), dan cakupan pengujian peran (`tests.py`, `951 LOC`).

---

## 5. Business Process Analysis

### 5.1 Aktor, Peran & Matriks Hak Akses (RBAC)
Hak akses diimplementasikan melalui `User.Role` dan 5 *custom permissions* pada `apps/accounts/models.py:84-90`, yang dipetakan otomatis ke grup Django oleh `ROLE_PERMISSION_MAP` (`apps/accounts/permissions.py:12-34`):

| Aktor / Role | Custom Permissions yang Dimiliki | Ruang Lingkup Bisnis & Pembatasan |
|---|---|---|
| **Pengunjung Publik** | *(Anonim / Tanpa Login)* | Melihat halaman publik statis (`home`, `tentang-kami`, `layanan`, `panduan-penulis`), katalog buku ber-ISBN tampil, direktori penulis statis, artikel terbit, dan mengirim `ContactMessage`. |
| **Author** (`AUTHOR`) | `submit_manuscript` | Registrasi mandiri, verifikasi email, membuat draft/submit naskah, mengunggah revisi PDF/DOCX, menarik naskah (`withdraw`), berkomunikasi di thread `Conversation` naskah miliknya, dan mengunduh versi naskahnya sendiri. |
| **Editor** (`EDITOR`) | `review_submissions` | Menerima/menolak penugasan `EditorAssignment`, mengunduh berkas naskah yang ditugaskan kepadanya (`assigned_editor=user`), menulis/mengirim `EditorialReview`, serta berdiskusi di thread naskah terkait. |
| **Publisher** (`PUBLISHER`) | `manage_publisher_data`, `assign_editors`, `review_submissions`, `submit_manuscript` | Screening kelengkapan naskah, menunjuk/mengganti editor, menetapkan keputusan final editorial, membuat master `Book` dari naskah diterima, mengelola produksi `Publication`/ISBN, mengkurasi `CatalogListing` & `SalesChannel`, mengelola kategori, artikel, dan pesan kontak. |
| **Admin** (`ADMIN` / Superuser) | Seluruh 5 permission (+ `manage_users`) + *bypass* filter kepemilikan | Seluruh kapabilitas `Publisher`, `Editor`, dan `Author`, ditambah manajemen akun & role pengguna (`/dashboard/users/`), `SystemSettings`, metadata SEO (`/dashboard/website-settings/seo/`), audit `ActivityLog`, serta Django Admin (`/admin/`). |

> **Catatan Audit Permission (`AUD-08`):** Pada `apps/accounts/models.py:88`, deskripsi permission `manage_publisher_data` masih tertulis *"Dapat mengelola data penerbit, layanan, dan panduan"*, meskipun fitur manajemen halaman profil penerbit, layanan, dan panduan telah dihapus dan dikembalikan menjadi HTML statis.

### 5.2 UML Use Case Diagram
![Diagram 04 — UML Use Case Diagram](./diagrams/svg/04_uml_use_case.svg)

**Penjelasan Interpretatif (Diagram 04):**  
Diagram memperlihatkan segmentasi tegas antara kapabilitas publik (tanpa login) dan tiga domain dashboard terproteksi. Peran `Publisher` menjadi titik tumpu operasional bisnis penerbitan (menghubungkan tahap editorial dan tahap produksi/katalog), sedangkan `Admin` mengawasi manajemen pengguna, konfigurasi sistem, dan log audit.

### 5.3 Alur Bisnis End-to-End (Business Process Flowchart)
![Diagram 08 — Business Process Flowchart](./diagrams/svg/08_business_process_flowchart.svg)

**Penjelasan Interpretatif (Diagram 08):**  
Proses bisnis penerbitan berjalan berurutan dari pendaftaran Author hingga buku tampil pada katalog publik:
1. **Akuisisi Naskah:** Author mengunggah draf (`DRAFT`) atau langsung mengajukan (`SUBMITTED`).
2. **Screening Administratif:** Publisher memeriksa kelengkapan; jika kurang lengkap dikembalikan ke `SCREENING_REVISION`, jika layak diteruskan ke penugasan Editor (`EDITOR_ASSIGNED`).
3. **Peer Review:** Editor menerima tugas (`IN_REVIEW`) dan mengirimkan rekomendasi telaah (`EditorialReview`). Jika menolak tugas, naskah kembali ke antrean `SUBMITTED`.
4. **Keputusan Final:** Publisher memutuskan `REVISION_REQUIRED` (siklus revisi oleh Author kembali ke `SUBMITTED`), `REJECTED`, atau `RECOMMENDED_ACCEPTED`.
5. **Konversi Produksi & Katalogisasi:** Naskah berstatus `RECOMMENDED_ACCEPTED` dikonversi menjadi master `Book` beserta `BookAuthor` dan `Publication(NOT_STARTED)`, diproses pracetak/ISBN (`IN_PRODUCTION` → `READY_TO_PUBLISH` → `PUBLISHED`), lalu dikurasi ke `CatalogListing` agar muncul di `/katalog/`.

### 5.4 Workflow Proses Bisnis Utama

#### A. Workflow Pengajuan & Telaah Naskah (`apps.submission`)
![Diagram 09 — Workflow State Machine Naskah](./diagrams/svg/09_workflow_submission_editorial.svg)

State machine pada `ManuscriptSubmission.ALLOWED_TRANSITIONS` (`apps/submission/models.py:137-147`) memodelkan 9 status dengan **3 status terminal** (`RECOMMENDED_ACCEPTED`, `REJECTED`, `WITHDRAWN`). Catatan penting dari kode aktual: status `IN_REVIEW` hanya mengizinkan transisi ke `REVISION_REQUIRED`, `RECOMMENDED_ACCEPTED`, atau `REJECTED` (Author tidak dapat melakukan `withdraw` saat naskah sudah aktif ditelaah Editor di `IN_REVIEW`, sesuai `withdraw_submission` di `apps/submission/workflow.py`).

#### B. Workflow Produksi, ISBN & Publikasi Katalog (`apps.catalog`)
![Diagram 10 — Workflow Produksi & Publikasi Katalog](./diagrams/svg/10_workflow_publication_catalog.svg)

`Publication.PUBLICATION_ALLOWED_TRANSITIONS` (`apps/catalog/models.py:300-306`) mengizinkan fleksibilitas editorial antar 5 status produksi (`NOT_STARTED`, `IN_PRODUCTION`, `READY_TO_PUBLISH`, `PUBLISHED`, `ARCHIVED`). Namun, transisi menuju `PUBLISHED` atau `READY_TO_PUBLISH` dijaga oleh fungsi validasi ISBN apabila nomor ISBN diisi (`clean_isbn`, `validate_and_normalize_isbn`). Untuk tampil pada website publik, status `PUBLISHED` **harus** disertai objek `CatalogListing` dengan `is_visible=True`.

---

## 6. Database Architecture & Data Dictionary

### 6.1 Kondisi Basis Data Aktual: PostgreSQL (Supabase) vs `db.sqlite3`
Inspeksi langsung terhadap kedua basis data mengungkap **perbedaan skema (*schema drift*, Temuan `AUD-05`)**:
- **Basis Data Aktif — PostgreSQL Supabase (`aws-0-ap-south-1.pooler.supabase.com:6543`):** Memiliki **34 tabel** dan **41 baris `django_migrations`** (sinkron 100% dengan 23 berkas migrasi proyek di `apps/*/migrations/` ditambah 18 migrasi bawaan Django `admin`, `auth`, `contenttypes`, `sessions`). Data operasional awal yang tercatat saat inspeksi meliputi `accounts_user=4` (1 per role), `content_article=10`, `catalog_saleschannel=4`, `catalog_book=1`, `catalog_publication=1` (`READY_TO_PUBLISH`), `catalog_cataloglisting=0`, `submission_manuscriptsubmission=1` (`RECOMMENDED_ACCEPTED`), `core_systemsettings=1`, dan `core_activitylog=33`.
- **Snapshot Lokal — `db.sqlite3` (`C:\laragon\www\iwira\db.sqlite3`):** Memiliki **35 tabel** dan **37 baris `django_migrations`**. Snapshot ini tertinggal 4 migrasi (`core.0003`, `core.0004`, `publisher.0003`, `publisher.0004`), sehingga masih menyimpan tabel lama `core_publicpagecontentstore` (`4 baris`) dan `publisher_publisherprofile` (`0 baris`), serta **belum memiliki tabel `core_systemsettings`**.

> **Temuan Constraint Fisik Database (`AUD-13`):** Pemeriksaan terhadap `information_schema.referential_constraints` pada PostgreSQL maupun `PRAGMA foreign_key_list` pada SQLite mengonfirmasi bahwa seluruh relasi Foreign Key di tingkat DDL fisik didefinisikan dengan aturan **`ON DELETE NO ACTION`**. Perilaku `CASCADE`, `PROTECT`, dan `SET_NULL` ditegakkan sepenuhnya oleh Django ORM di lapisan aplikasi, bukan oleh *cascade constraint* database mentah.

### 6.2 Database Schema Diagram (Kolom, PK/FK/UK & Tipe Data)
![Diagram 07 — Database Schema Diagram](./diagrams/svg/07_database_schema.svg)

**Penjelasan Interpretatif (Diagram 07):**  
Diagram skema menampilkan 17 tabel domain inti lintas `accounts`, `core`, `submission`, `catalog`, dan `content` beserta kunci utama (`PK`), kunci unik (`UK`), serta kunci tamu (`FK`) aktual sebagaimana tercatat pada PostgreSQL (kolom tabel `communication_*` dirinci pada Kamus Data di bawah dan [`models_data_dictionary.csv`](./inventory/models_data_dictionary.csv)).

### 6.3 Kamus Data Lengkap (24 Model Kustom)

Inventaris atribut kolom secara mendetail (`272` baris field dan relasi balik) tersedia di [`inventory/models_data_dictionary.csv`](./inventory/models_data_dictionary.csv). Ringkasan tujuan, kolom kunci, relasi, dan aturan setiap model disajikan sebagai berikut:

#### Klaster A — `apps.core` (2 Model)
1. **`core_activitylog` (`ActivityLog`, `apps/core/models.py`):** Log audit aksi pengguna (`actor` FK→`User` `SET_NULL`, `action`, `target_type`, `target_label`, `description`, `created_at`). PostgreSQL berisi 33 baris termasuk 10 histori lama `AuthorGuideline`.
2. **`core_systemsettings` (`SystemSettings`, `apps/core/models.py`):** Pengaturan singleton (`pk=1` dijaga pada `save()` dan `get_solo()`) berisi `site_title` (default `'Penerbit Iwira'`), `notification_email`, dan `updated_at`.

#### Klaster B — `apps.accounts` (2 Model)
3. **`accounts_user` (`User`, `apps/accounts/models.py`):** Custom user berbasis `AbstractUser` tanpa field `username`; `email` bersifat unik (`USERNAME_FIELD='email'`). Atribut utama: `role` (`ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR`), `phone`, `email_verified` (`Boolean`), `avatar` (`ImageField` ke `avatars/`).
4. **`accounts_userprofile` (`UserProfile`, `apps/accounts/models.py`):** Profil diperluas 1-to-1 ke `User` (`CASCADE`), menyimpan `institution`, `bio`, `address`, `city`, `website`, dan `updated_at`.

#### Klaster C — `apps.submission` (5 Model)
5. **`submission_manuscriptsubmission` (`ManuscriptSubmission`):** Entitas pengajuan naskah. Field kunci: `submission_code` (`UNIQUE`, format `IWR-YYYY-0001`), `author` (FK→`User` `CASCADE`), `assigned_editor` (FK→`User` `SET_NULL`), `title`, `subtitle`, `category`, `keywords`, `service_package`, `synopsis`, `estimated_pages`, `current_status` (9 pilihan status, berindeks), `current_version_number`, `screening_notes`, `final_decision_note`, `submitted_at`, `decided_at`.
6. **`submission_manuscriptversion` (`ManuscriptVersion`):** Versi berkas naskah terikat pada `submission` (`CASCADE`) dengan keunikan majemuk `(submission, version_number)`. Menyimpan `file` pada `PrivateManuscriptStorage`, `original_filename`, `file_size`, `checksum_sha256`, `author_note`, `uploaded_by` (`SET_NULL`).
7. **`submission_editorassignment` (`EditorAssignment`):** Riwayat penugasan editor (`submission`, `editor`, `assigned_by`, `response_status`: `PENDING`/`ACCEPTED`/`DECLINED`, `assignment_note`, `response_note`, `is_active`).
8. **`submission_editorialreview` (`EditorialReview`):** Hasil penelaahan naskah oleh `reviewer` (`recommendation`: `ACCEPT`/`MINOR_REVISION`/`MAJOR_REVISION`/`REJECT`, `notes_for_author`, `notes_for_publisher`, `is_submitted`, `round_number`).
9. **`submission_submissionhistory` (`SubmissionHistory`):** Jejak perubahan status tak termodifikasi (`from_status`, `to_status`, `actor`, `note`, `created_at`).

#### Klaster D — `apps.catalog` (7 Model)
10. **`catalog_bookcategory` (`BookCategory`):** Kategori buku (`name` UK, `slug` UK, `description`, `display_order`, `is_active`).
11. **`catalog_book` (`Book`):** Master data bibliografis buku (`title`, `subtitle`, `slug` UK, `category` FK `PROTECT`, `source_submission` 1-to-1 opsional `SET_NULL`, `description`, `cover` ke `books/covers/%Y/`).
12. **`catalog_bookauthor` (`BookAuthor`):** Kontributor buku terurut (`book` `CASCADE`, `author` FK opsional→`User` `SET_NULL`, `author_name`, `role`: `PRIMARY`/`CO_AUTHOR`/`EDITOR`/`CONTRIBUTOR`, `display_order`).
13. **`catalog_publication` (`Publication`):** Edisi produksi & legalitas (`book` `CASCADE`, `edition_name`, `production_status` 5 status, `isbn`, `isbn_normalized` berindeks, `e_isbn`, `e_isbn_normalized` berindeks, `isbn_registered_at`, `pages`, `size`, `year`, `cover`, `is_primary`, `published_at`). Constraint: `UniqueConstraint` kondisional `unique_primary_publication_per_book` (`Q(is_primary=True)`).
14. **`catalog_saleschannel` (`SalesChannel`):** Master kanal penjualan (`code` UK, `name`, `icon_name`, `base_domain`, `display_order`, `is_active`). Seed default memiliki 4 kanal: `shopee`, `tokopedia`, `website`, `google_play_books`.
15. **`catalog_cataloglisting` (`CatalogListing`):** Metadata komersial & tampilan publik (`publication` 1-to-1 `CASCADE`, `is_visible`, `featured`, `display_order`, `price`, `ebook_price`, `catalog_description`, `pages_full`, `paper`, `format_note`, `highlights` `JSONField`, `chapters` `JSONField`, `meta_description`, `author_role`, `author_bio`, `author_slug`).
16. **`catalog_cataloglistingchannel` (`CatalogListingChannel`):** Tautan marketplace spesifik per listing (`catalog_listing`, `channel`, `url`, `is_active`) dengan keunikan `(catalog_listing, channel)`.

#### Klaster E — `apps.content` & `apps.communication` (8 Model)
17. **`content_article` (`Article`):** Konten Ruang Literasi (`title`, `slug` UK, `category`: `Berita`/`Pengumuman`/`Literasi`, `excerpt`, `content`, `cover_image`, `author` FK `SET_NULL`, `author_name`, `is_published`, `scheduled_for`, `published_at`).
18. **`communication_contactmessage` (`ContactMessage`):** Pesan formulir `/kontak/` (`first_name`, `last_name`, `email`, `phone`, `subject`, `message`, `status`: `NEW`/`READ`/`ARCHIVED`).
19. **`communication_editorialmessage` (`EditorialMessage`):** Model pesan 1-to-1 *legacy* (`sender`, `recipient`, `related_submission`, `subject`, `body`, `is_read`).
20. **`communication_conversation` (`Conversation`):** Thread diskusi resmi terikat 1-to-1 ke `ManuscriptSubmission` (`submission` 1-to-1 `CASCADE`, `subject`, `created_by`, `participants` M2M→`User`).
21. **`communication_message` (`Message`):** Pesan dalam `Conversation` (`conversation` `CASCADE`, `sender` `CASCADE`, `body`, `created_at`).
22. **`communication_messageattachment` (`MessageAttachment`):** Lampiran privat pada `Message` (`message` `CASCADE`, `file` via `PrivateManuscriptStorage`, `original_filename`, `file_size`, `uploaded_at`).
23. **`communication_notification` (`Notification`):** Notifikasi in-app (`recipient` `CASCADE`, `related_submission` `SET_NULL`, `notification_type`, `title`, `message`, `target_url`, `is_read`, `read_at`).
24. **`communication_emailnotificationlog` (`EmailNotificationLog`):** Log pengiriman email (`idempotency_key` `UNIQUE`, `recipient`, `related_submission`, `notification_type`, `subject`, `sent_at`).

---

## 7. Entity Relationship Analysis

### 7.1 Entity Relationship Diagram (ERD Lengkap dengan Kardinalitas)
![Diagram 06 — Complete Entity Relationship Diagram](./diagrams/svg/06_erd_complete.svg)

**Penjelasan Interpretatif (Diagram 06):**  
- **Sentralitas Entitas `ACCOUNTS_USER` & `SUBMISSION_MANUSCRIPTSUBMISSION`:** Hampir seluruh tabel transaksional berpusat pada pengguna dan naskah. Pemisahan `User` dengan `UserProfile` (1:1) menjaga tabel autentikasi tetap ramping, sedangkan `ManuscriptSubmission` berelasi 1:N dengan `ManuscriptVersion`, `EditorAssignment`, `EditorialReview`, dan `SubmissionHistory` untuk mempertahankan jejak audit historis.
- **Jembatan Domain Editorial → Katalog (`1:0..1`):** `Book.source_submission` merupakan `OneToOneField(null=True, blank=True, on_delete=models.SET_NULL)` sehingga satu naskah yang diterima paling banyak menghasilkan satu master buku, namun buku dapat pula dibuat secara manual oleh Publisher tanpa melalui alur submission.
- **Kebijakan Penghapusan (`PROTECT` vs `SET_NULL` vs `CASCADE`):** `Book.category` menggunakan `on_delete=models.PROTECT` agar kategori yang masih menaungi buku tidak dapat dihapus sembarangan, sedangkan relasi histori (`Actor`, `Author` artikel/buku, `source_submission`) menggunakan `SET_NULL` demi menjaga keutuhan arsip histori.

### 7.2 UML Class Diagram Domain Inti
![Diagram 05 — UML Class Diagram](./diagrams/svg/05_uml_class_domain.svg)

**Penjelasan Interpretatif (Diagram 05):**  
Diagram kelas menunjukkan metode domain penting di dalam model, seperti `User.has_role()` dan `ManuscriptSubmission.can_transition_to()`. Selain relasi antar-tabel, arsitektur `Book` → `Publication` (1:N dengan 1 *primary publication* unik) → `CatalogListing` (1:1 opsional) memperlihatkan dukungan edisi majemuk (cetak/revisi/e-book) pada satu judul buku yang sama.

---

## 8. Algorithm & Business Logic Analysis

Bagian ini mendokumentasikan mekanisme algoritmik aktual yang teridentifikasi di dalam basis kode:

1. **Pembangkitan Kode Naskah Unik & Retry (`apps/submission/models.py` & `workflow.py`):**  
   Setiap pengajuan baru menerima kode berformat `IWR-<TAHUN>-<4_DIGIT_URUT>` (contoh: `IWR-2026-0001`). Generator menghitung nomor urut terakhir untuk tahun berjalan (`submission_code__startswith=f'IWR-{year}-'`) dan dibungkus dalam mekanisme *retry* hingga batas percobaan tertentu guna menghindari *race condition* `IntegrityError` jika dua author mengajukan naskah secara bersamaan.
2. **State Machine Transisi Status (`apps/submission/models.py:137-147` & `apps/catalog/models.py:300-306`):**  
   - *Naskah:* Fungsi `transition_submission_status()` memeriksa `submission.can_transition_to(target_status)` terhadap kamus `ALLOWED_TRANSITIONS`, memperbarui `current_status`, mencatat `submitted_at`/`decided_at`, dan secara atomik (`transaction.atomic()`) menyisipkan entri ke `SubmissionHistory` serta `ActivityLog`.
   - *Publikasi:* `transition_publication_status()` memvalidasi transisi terhadap `PUBLICATION_ALLOWED_TRANSITIONS` dan mewajibkan validasi ISBN bila field `isbn`/`e_isbn` terisi.
3. **Normalisasi & Validasi Checksum ISBN-10 / ISBN-13 (`apps/catalog/models.py` & `services.py`):**  
   Input ISBN dibersihkan dari tanda hubung dan spasi menjadi `isbn_normalized` / `e_isbn_normalized`. Algoritma memverifikasi panjang digit (`10` dengan karakter cek `0-9/X` menggunakan bobot modulus `11`, atau `13` dengan prefiks `978`/`979` menggunakan bobot bergantian `1` dan `3` modulus `10`). Selain memeriksa format, fungsi validasi juga memastikan tidak ada duplikasi ISBN lintas buku.
4. **Validasi Berkas Multi-Lapis (*Magic Bytes* & Integritas ZIP DOCX) (`apps/submission/validators.py:1-57` & `apps/communication/validators.py:1-66`):**  
   - Ekstensi diizinkan hanya `.pdf`, `.doc`, `.docx` untuk naskah (maks. `15 MB`) dan tambahan `.txt`, `.png`, `.jpg`, `.jpeg`, `.webp` untuk lampiran pesan (maks. `10 MB`).
   - File PDF harus diawali header `%PDF-`; file `.doc` harus diawali tanda tangan biner OLE2 (`\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1`); file `.docx` harus diawali header ZIP `PK` **dan** lolos verifikasi `zipfile.ZipFile` berisi entri wajib `[Content_Types].xml`.
   - Setelah lolos validasi, `compute_file_sha256()` menghitung digest SHA-256 berkas naskah (`ManuscriptVersion.checksum_sha256`).
5. **Mesin Server-Side DataTables Generik (`apps/dashboard/datatables.py:1-113`):**  
   Menyediakan dua fungsi generik: `queryset_datatable_response` (berbasis Django ORM `Q` *search* + `order_by` + slicing `OFFSET/LIMIT`) dan `sequence_datatable_response` (untuk data statis Python `list/tuple`, digunakan pada `dt_authors`). Parameter `length` dibatasi maksimal `100` baris per permintaan (`min(raw_length, 100)`) guna mencegah penyalahgunaan query *dump* berukuran raksasa.
6. **Sistem Status 4-Domain Terpadu (`apps/catalog/services.py` — `build_workflow_status_badges`):**  
   Menggabungkan status dari 4 dimensi terpisah agar Publisher/Author melihat gambaran utuh: `(1) Editorial Status` (`ManuscriptSubmission`), `(2) Production Status` (`Publication`), `(3) ISBN Availability`, dan `(4) Public Catalog Visibility` (`CatalogListing.is_visible`).
7. **Algoritma Penjadwalan Artikel & Pembersihan Media Yatim:**  
   - `ArticleQuerySet.published()` (`apps/content/models.py`) memfilter `is_published=True` dengan syarat `scheduled_for IS NULL` atau `scheduled_for <= timezone.now()`, sehingga artikel terjadwal otomatis tayang tanpa memerlukan *cron job* terpisah.
   - `apps/core/signals.py` menunda penghapusan berkas fisik lama (`User.avatar`, `Book.cover`, `Publication.cover`, `Article.cover_image`) ke dalam `transaction.on_commit()` agar file tidak ikut terhapus apabila transaksi database di-*rollback*.
8. **Logika Fallback Website Publik & Anomali Terdeteksi (`apps/public/services.py`):**  
   - *Anomali Katalog (`AUD-03`):* `_using_db_catalog()` (`apps/public/services.py:281-287`) hanya memeriksa `Publication.objects.filter(production_status=Publication.STATUS_PUBLISHED).exists()`, bukan memeriksa apakah ada `CatalogListing(is_visible=True)` yang terikat pada publikasi terbit tersebut. Akibatnya, jika terdapat 1 publikasi berstatus `PUBLISHED` namun `CatalogListing`-nya masih tersembunyi/belum dibuat, halaman `/katalog/` menampilkan daftar kosong alih-alih *fallback* atau pesan terarah.
   - *Anomali Artikel (`AUD-09`):* `get_articles_context()` (`apps/public/services.py:418`) pada kondisi `total_live == 1` tidak mengecualikan artikel *featured* dari `remaining_qs`, menyebabkan artikel tunggal tersebut dirender ganda.
   - *Direktori Penulis (`AUD-07`):* `get_authors_context()` dan `get_author_detail_context()` (`apps/public/services.py:363-401`) serta `dt_authors()` (`apps/dashboard/datatables_views.py:537`) membaca daftar statis `AUTHORS` pada `apps/public/data.py` tanpa kueri ke `User`/`UserProfile`/`BookAuthor`.


---

## 9. Application Workflow & Data Flow

### 9.1 Data Flow Diagram (DFD) Sistem
![Diagram 13 — Data Flow Diagram (DFD)](./diagrams/svg/13_data_flow_diagram.svg)

**Legenda & Penjelasan Interpretatif (Diagram 13):**  
DFD merangkum lima proses transformasi data utama (`1.0` s.d. `5.0`) terhadap lima *data store* logis (`D1`–`D5`). Aliran berkas sensitif (`Naskah PDF/DOCX` dan `Lampiran`) terisolasi pada *data store* `D3` (*Private Storage*), sedangkan media publik dan konfigurasi SEO berada pada `D5`. Tidak ada aliran langsung dari pengunjung publik (`E_VIS`) menuju `D2` maupun `D3`.

### 9.2 Sequence Diagram Proses Inti

#### A. Sequence Diagram Pengajuan, Penugasan & Review Naskah
![Diagram 11 — Sequence Diagram Submission & Review](./diagrams/svg/11_sequence_submission_review.svg)

**Penjelasan Interpretatif (Diagram 11):**  
Diagram sekuens memperlihatkan kolaborasi sinkron antara tiga aktor (`Author`, `Publisher`, `Editor`). Setiap mutasi status di `apps.submission.workflow` menuliskan catatan audit ganda (`SubmissionHistory` dan `ActivityLog`), serta memicu `communication.services` untuk membuat notifikasi in-app dan catatan `EmailNotificationLog` secara idempoten. Pengunduhan naskah oleh Editor disalurkan melalui view backend `download_manuscript_version` — bukan URL bucket langsung.

#### B. Sequence Diagram Konversi Produksi, ISBN & Publikasi Katalog
![Diagram 12 — Sequence Diagram Catalog Publishing](./diagrams/svg/12_sequence_catalog_publishing.svg)

**Penjelasan Interpretatif (Diagram 12):**  
Pasca naskah berstatus `RECOMMENDED_ACCEPTED`, Publisher mengonversinya menjadi `Book` + `Publication` melalui `create_book_from_submission()`. Saat cover buku diperbarui, sinyal `core.signals` menjadwalkan penghapusan cover lama ke `transaction.on_commit()`. Hanya setelah `Publication` berstatus `PUBLISHED` **dan** `CatalogListing` dibuat dengan `is_visible=True`, pengunjung publik dapat mengaksesnya di `/katalog/`.

### 9.3 Request-Response Lifecycle Diagram
![Diagram 14 — Request-Response Lifecycle](./diagrams/svg/14_request_response_lifecycle.svg)

**Penjelasan Interpretatif (Diagram 14):**  
Setiap request melewati tepat 7 lapisan middleware Django sebelum masuk ke salah satu dari 92 rute URL (atau Django Admin). Di dalam view, dekorator keamanan (`@login_required`, `@role_required`, `@permission_required`) dievaluasi lebih dahulu sebelum logika objek dan rendering salah satu dari 4 tipe respons: halaman HTML penuh (diperkaya 3 *custom context processors*), payload JSON DataTables (`{draw, recordsTotal, recordsFiltered, data}`), *streaming* biner `FileResponse`, atau pola *Post-Redirect-Get* (PRG) disertai notifikasi flash yang dikonversi menjadi popup SweetAlert2.

### 9.4 Authentication & Authorization Flow
![Diagram 15 — Authentication & RBAC Flow](./diagrams/svg/15_auth_and_rbac_flow.svg)

**Penjelasan Interpretatif (Diagram 15):**  
Proses masuk sistem menerapkan validasi dua lapis: status akun aktif (`is_active=True`) dan verifikasi email (`email_verified=True`). Pengguna yang belum memverifikasi email diarahkan untuk mengirim ulang tautan bertanda tangan `TimestampSigner` (`salt='accounts.email-verification'`, kedaluwarsa `86400 detik`). Setelah login, `/dashboard/` merutekan pengguna secara otomatis ke halaman beranda masing-masing peran (`/dashboard/admin/`, `/dashboard/penerbit/`, `/dashboard/editor/`, `/dashboard/author/`).

### 9.5 Dependency Diagram Antar Aplikasi & Modul
![Diagram 17 — Inter-App Dependency Diagram](./diagrams/svg/17_module_dependency.svg)

**Penjelasan Interpretatif (Diagram 17):**  
Graf ketergantungan memperlihatkan struktur **Directed Acyclic Graph (DAG)** yang sehat tanpa ketergantungan siklik yang merusak: `core` berada di lapisan dasar, `accounts` bergantung pada `core`, modul domain (`submission`, `catalog`, `communication`, `content`) berada di lapisan tengah, dan modul antarmuka (`dashboard`, `public`) berada di puncak. `apps.publisher` dan `apps.notifications` terisolasi sebagai modul tanpa dependensi aktif dari modul lain.

---

## 10. User Interface Analysis

### 10.1 Inventaris & Struktur Template (`88 HTML` Aktif)
- **Website Publik (`templates/public/`, `23` file HTML, `2.040 LOC`):** Menggunakan tata letak dasar `templates/public/base.html` dengan CSS Tailwind terkompilasi (`MainLayout.CKfR9JkY.css`). Halaman profil/statis (`about.html`, `services.html`, `author_guide.html`, `contact.html`) saat ini di-*hardcode* langsung sebagai HTML statis dengan *breadcrumbs*, *feature cards*, serta integrasi metadata SEO dinamis dari `private_data/website_seo.json` melalui `public/views.py` dan `page_content_store.py`.
- **Halaman Autentikasi (`templates/auth/` & `templates/dashboard/pages/auth/`, `11` + `2` file HTML, `600 LOC`):** Seluruh halaman autentikasi (`login`, `register`, `password_reset*`, `password_change*`, `verify_result`, `verification_sent`, `resend_verification`) menggunakan tata letak **1 kolom terpusat** melalui `templates/dashboard/auth_base.html`.
- **Dashboard Terpadu (`templates/dashboard/`, `51` file HTML, `3.854 LOC`):** Mengadaptasi desain **TailAdmin** dengan navigasi dinamis (`apps/dashboard/navigation.py`), komponen reusable (`data_table.html`, `form_field.html`, `modal.html`, `stat_card.html`, `workflow_status_badges.html`), **DataTables server-side**, konfirmasi hapus **SweetAlert2** (`swal-handlers.js`), dan editor **Quill.js** (`quill-handlers.js`).
- **Template Email (`templates/emails/`, `3 HTML` + `4 TXT`):** Menyediakan versi HTML dan *plain-text* untuk verifikasi email, reset password, serta notifikasi perubahan status workflow.
- **Template Referensi Tak Terpakai (`templates/source/tailadmin-dashboard-template/`, `225` file, `43.632 LOC HTML`):** Berkas HTML/aset sumber mentah TailAdmin masih berada di dalam direktori `templates/source/` meskipun tidak direferensikan oleh satu pun view runtime (`AUD-14`).

### 10.2 Temuan Interaksi UI & JavaScript
- **DataTables (`static/dashboard/js/datatables-handlers.js`):** Seluruh 12 tabel dashboard bekerja secara *server-side processing* dengan inisialisasi deklaratif melalui atribut `data-datatable-url`, `data-dt-non-orderable`, dan mode kompak (`data-dt-compact="true"`, `pageLength=5`) untuk ringkasan beranda.
- **Quill.js Plain-Text Stripping (`AUD-06`):** Pada `static/vendor/quill/quill-handlers.js:11-28`, seluruh `<textarea>` (kecuali yang memiliki atribut `data-quill-skip`) otomatis dibungkus editor WYSIWYG Quill lengkap dengan tombol `bold`, `italic`, `underline`, `strike`, `list`, `blockquote`, dan `link`. Namun saat sinkronisasi (`syncTextareaFromQuill`), skrip memanggil `quill.getText()` (bukan `quill.root.innerHTML`), sehingga seluruh pemformatan kaya yang diklik pengguna dibuang saat pengiriman form. Di sisi lain, perilaku ini secara tidak sengaja mencegah penyimpanan tag HTML mentah di database.

---

## 11. Security Audit

Audit keamanan dilakukan dengan memeriksa kontrol autentikasi, otorisasi, manajemen sesi, sanitasi input/output, unggahan berkas, serta pengelolaan konfigurasi rahasia pada *source code* aktual:

| Aspek Keamanan | Implementasi Aktual Terverifikasi | Penilaian & Celah |
|---|---|---|
| **Autentikasi & Password** | `AUTH_USER_MODEL='accounts.User'` (`email` unik). Empat validator password aktif (`UserAttributeSimilarityValidator`, `MinimumLengthValidator`, `CommonPasswordValidator`, `NumericPasswordValidator`). Login dicegah jika `is_active=False` atau `email_verified=False`. Token verifikasi memakai `TimestampSigner` dengan `max_age=86400` detik (`config/settings.py:345`). | **Kuat.** Tidak ada *rate limiting* / *account lockout* bawaan pada `/auth/login/` maupun `/kontak/` (tergantung proteksi *edge*/WAF). |
| **Otorisasi (RBAC & Anti-IDOR)** | Kombinasi dekorator `@role_required(...)` (`apps/accounts/permissions.py`) + `@permission_required(..., raise_exception=True)`. Pada level objek, view dan DataTables memfilter `author=request.user` (untuk Author) dan `assigned_editor=request.user` (untuk Editor) serta membatasi akses thread `Conversation` hanya kepada `participants`. | **Sangat Baik (`AUD-12`).** Teruji pula melalui suite test kontrol akses peran di `apps/dashboard/tests.py`. |
| **CSRF & Metode HTTP** | `CsrfViewMiddleware` aktif global; seluruh aksi mutasi (`delete`, `withdraw`, `toggle-publish`, `toggle-visibility`, `mark-read`, `logout`) dijaga dekorator `@require_POST`. Token CSRF juga disuntikkan ke form hapus di dalam baris JSON DataTables (`datatables_views.py:269`). | **Kuat.** |
| **XSS (Cross-Site Scripting)** | Pemindaian seluruh `templates/**/*.html` dan `apps/**/*.py` mengonfirmasi **0 penggunaan filter `\|safe`** di template. Seluruh HTML sel DataTables dibangun menggunakan `django.utils.html.format_html()`. `mark_safe` hanya dipakai pada 4 string HTML statis tanpa interpolasi input pengguna (`datatables_views.py:68,76,124,666`). | **Sangat Baik.** Risiko Stored/Reflected XSS pada template dan DataTables sangat minimal. |
| **SQL Injection** | Seluruh query menggunakan Django ORM terparameterisasi (`filter`, `Q`, `annotate`, `order_by`). Pemetaan kolom pengurutan DataTables (`order_fields`) memvalidasi indeks kolom terhadap whitelist tuple statis (`apps/dashboard/datatables.py`) sebelum meneruskan ke `order_by()`. | **Aman.** |
| **Keamanan Upload & Download Berkas** | Validasi berkas (`apps/submission/validators.py`, `apps/communication/validators.py`) memeriksa ekstensi, batas ukuran (`15 MB` naskah / `10 MB` lampiran), *magic bytes* (`%PDF-`, `\xD0\xCF\x11\xE0...`, `PK`), dan validasi integritas struktur ZIP `[Content_Types].xml` untuk DOCX. Berkas privat disimpan di `PrivateManuscriptStorage` (memanggil `.url()` memicu `ValueError`) dan diunduh via `FileResponse` + `get_valid_filename` + `@never_cache`. | **Sangat Baik.** Mencegah *path traversal*, pemalsuan ekstensi, dan kebocoran URL langsung. |
| **Session, Cookie & HTTPS** | Saat `DJANGO_DEBUG=False`: `SECURE_SSL_REDIRECT=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`, `SECURE_HSTS_SECONDS=31536000`, `SECURE_CONTENT_TYPE_NOSNIFF=True`, `X_FRAME_OPTIONS='DENY'`, `SESSION_COOKIE_HTTPONLY=True` (`config/settings.py:274-308`). | **Baik** untuk produksi apabila `DJANGO_DEBUG=False` diset dengan benar di environment target. |
| **Manajemen Rahasia (`.env`)** | `.env`, `.dev_secret_key`, dan `.env*` sudah tercantum dalam `.gitignore`. `apps/core/storage.py` mendukung kunci modern `sb_secret_...` melalui header `apikey` maupun legacy JWT `service_role`. | **Waspada (`AUD-11`):** Pastikan `.env.vercel` maupun `.env` lokal tidak pernah di-*commit*; folder lokal tak terpakai (`articles/`, `avatars/`, `manuscripts/`, `prompt/`) belum masuk `.gitignore`. |

---

## 12. Integration & Deployment Architecture

### 12.1 Deployment Architecture Diagram
![Diagram 16 — Deployment Architecture](./diagrams/svg/16_deployment_architecture.svg)

**Penjelasan Interpretatif (Diagram 16):**  
Arsitektur dirancang untuk berjalan dalam dua mode lingkungan:
1. **Lingkungan Lokal (Development):** Menjalankan `.venv` Python `3.15.0` di Windows/Laragon, dapat terhubung ke `db.sqlite3` (jika `DATABASE_URL` kosong) atau langsung ke PostgreSQL Supabase, serta menyimpan media di direktori lokal `media/` dan `private_media/`.
2. **Lingkungan Produksi Target (Vercel + Supabase):** Aplikasi dijalankan sebagai fungsi WSGI *serverless* (`config/wsgi.py` mengekspor `application` dan `app`) yang terhubung via SSL ke **Supabase PostgreSQL Transaction Pooler (`:6543`, `DB_CONN_MAX_AGE=0`)**, mengirim file lewat HTTPS ke **Supabase Storage REST API**, serta mengirimkan email transaksional melalui **SMTP TLS (`587`)**.

### 12.2 Kesenjangan Kritis Kesiapan Produksi (Deployment Readiness Gaps)
1. **Paket *Serverless* Tidak Lengkap (`AUD-01` — CRITICAL):**  
   Pada `vercel.json:3-6`, tertulis:
   ```json
   "functions": {
     "config/wsgi.py": {
       "includeFiles": "{apps/public/**,templates/public/**}"
     }
   }
   ```
   Karena `includeFiles` membatasi berkas tambahan hanya pada `apps/public/**` dan `templates/public/**`, modul `apps/dashboard/**`, `apps/submission/**`, `templates/dashboard/**`, `templates/auth/**`, `templates/emails/**`, dan `private_data/**` berisiko tidak ikut terpaket oleh builder Vercel saat deploy produksi, sehingga seluruh fitur login dan dashboard gagal berjalan.
2. **Penulisan File Lokal pada Runtime Read-Only (`AUD-02` — HIGH):**  
   `apps/public/page_content_store.py` membaca dan menulis `private_data/website_seo.json` menggunakan operasi I/O disk lokal. Pada platform *serverless* seperti Vercel (`/var/task` bersifat *read-only*), setiap upaya menyimpan pengaturan melalui `/dashboard/website-settings/seo/` akan menghasilkan `OSError` / `PermissionError`, dan perubahan file di kontainer *ephemeral* tidak akan tersinkron ke instance lain.
3. **Integrasi Storage Tanpa SDK Pihak Ketiga (`apps/core/storage.py`):**  
   Pengembang mengimplementasikan klien REST kustom (`BaseSupabaseStorage`) hanya dengan pustaka standar Python `urllib.request`, sehingga tidak membebani ukuran bundle Vercel dengan `supabase-py`. Namun, pada `DynamicPublicMediaStorage._use_supabase()` (`apps/core/storage.py:228-235`), jika `MEDIA_ROOT` di-override dalam pengujian tanpa `SUPABASE_STORAGE_ENABLED=True`, storage otomatis beralih ke `FileSystemStorage` (pola isolasi tes yang baik).

---

## 13. Code Quality & Technical Debt

1. **Koeksistensi Sistem Pesan Ganda (`AUD-04`):**  
   Model *legacy* `EditorialMessage` (`apps/communication/models.py:63-91`) dan sistem percakapan modern `Conversation`/`Message`/`MessageAttachment` hidup berdampingan. Akibatnya, ringkasan metrik pesan belum terbaca pada `editor_home` dan `author_home` (`apps/dashboard/views.py:232,260`) masih menghitung `EditorialMessage.objects.filter(recipient=request.user, is_read=False)`, sedangkan pengguna berinteraksi melalui UI thread `Conversation` pada `/dashboard/messages/`.
2. **Aplikasi Kosong & Peninggalan Migrasi (`AUD-08`):**  
   - `apps/notifications/` hanya berisi file kerangka bawaan `startapp` (`16 LOC` total, `0` model, `0` URL).  
   - `apps/publisher/` menyisakan `191 LOC` dan `4` file migrasi tanpa satu pun model aktif pasca penghapusan `AuthorGuideline`, `PublishingService`, dan `PublisherProfile`.
3. **Konsentrasi Kode di `apps/dashboard` (`6.742 LOC`):**  
   File `apps/dashboard/views.py` mencapai `1.949 LOC` dan `apps/dashboard/forms.py` mencapai `1.055 LOC` dalam satu berkas monolitik per komponen. Pemecahan per sub-domain (misalnya `views/submissions.py`, `views/catalog.py`, `views/admin.py`) akan meningkatkan keterbacaan dan kemudahan uji unit.
4. **Cakupan Pengujian & Aset Non-Runtime (`AUD-14`):**  
   - `apps/content/tests.py` belum memiliki pengujian unit khusus (hanya diuji tidak langsung melalui pengujian dashboard/public).  
   - Folder `templates/source/tailadmin-dashboard-template/` (`225` file, `43.632 LOC`) serta direktori lokal tak terpakai di root (`articles/`, `avatars/`, `manuscripts/`, `prompt/`) masih bercampur di dalam workspace proyek.
5. **Pengaturan Bahasa & Zona Waktu (`AUD-10`):**  
   `config/settings.py:211-214` masih menetapkan `LANGUAGE_CODE = 'en-us'` dan `TIME_ZONE = 'UTC'`, padahal seluruh antarmuka bisnis, pesan error form, dan format tanggal publik ditujukan bagi pengguna Indonesia (`id`, `Asia/Jakarta`).

---

## 14. Identified Issues & Risk Assessment

Seluruh temuan audit direkapitulasi pada tabel prioritas berikut dan didokumentasikan pula dalam [`inventory/security_and_audit_findings.csv`](./inventory/security_and_audit_findings.csv):

| ID | Tingkat Risiko | Kategori | Komponen / Lokasi Aktual | Ringkasan Temuan & Dampak |
|---|---|---|---|---|
| **AUD-01** | **CRITICAL** | Deployment | `vercel.json:3-6` | `includeFiles` hanya memaketkan `apps/public/**` & `templates/public/**`; rute auth, dashboard, dan email gagal saat deploy Vercel. |
| **AUD-02** | **HIGH** | Storage / Deploy | `apps/public/page_content_store.py`; `private_data/website_seo.json` | Simpan metadata SEO menulis ke filesystem lokal; gagal di filesystem *read-only* Vercel. |
| **AUD-03** | **HIGH** | Business Logic | `apps/public/services.py:281-340` | `_using_db_catalog()` mengecek `Publication.PUBLISHED` tanpa mengecek `CatalogListing(is_visible=True)`; katalog `/katalog/` dapat tampil kosong saat listing = 0. |
| **AUD-04** | **MEDIUM** | Technical Debt | `apps/communication/models.py`; `apps/dashboard/views.py:232,260` | Dual model `EditorialMessage` vs `Conversation`; metrik unread di beranda Editor/Author mengacu ke tabel legacy. |
| **AUD-05** | **MEDIUM** | Database Drift | `db.sqlite3` vs PostgreSQL Supabase | `db.sqlite3` tertinggal 4 migrasi (`core.0003-0004`, `publisher.0003-0004`) dan masih berisi 2 tabel usang (`core_publicpagecontentstore`, `publisher_publisherprofile`). |
| **AUD-06** | **MEDIUM** | UX / Logic | `static/vendor/quill/quill-handlers.js:11-28` | Toolbar Quill menampilkan rich text namun `syncTextareaFromQuill` mengambil `quill.getText()` sehingga format hilang saat simpan. |
| **AUD-07** | **MEDIUM** | Integration | `apps/public/services.py:363-401`; `datatables_views.py:537` | Direktori Penulis publik & dashboard membaca list statis `AUTHORS` di `data.py`, terputus dari `BookAuthor`/`User` DB. |
| **AUD-08** | **LOW** | Hygiene | `apps/notifications/`, `apps/publisher/`, `accounts/models.py:88` | Dua app kosong di `INSTALLED_APPS` & deskripsi permission `manage_publisher_data` masih menyebut layanan/panduan. |
| **AUD-09** | **LOW** | Logic / UI | `apps/public/services.py:418` | Artikel tunggal (`total_live == 1`) dirender dua kali (sebagai featured dan item daftar reguler). |
| **AUD-10** | **LOW** | I18N / Timezone | `config/settings.py:211-214` | `LANGUAGE_CODE='en-us'` dan `TIME_ZONE='UTC'` tidak selaras dengan pengguna lokal Indonesia. |
| **AUD-11** | **LOW** | Repo Hygiene | `.gitignore`; root `articles/`, `avatars/`, `manuscripts/`, `prompt/` | Direktori artefak dev lokal belum tercantum di `.gitignore`. |
| **AUD-12** | **INFO** | Security (+) | `validators.py`, `storage.py`, `datatables_views.py` | Kontrol keamanan berlapis (*magic bytes*, ZIP DOCX check, private download stream, RBAC ganda, `format_html` anti-XSS) berjalan solid. |
| **AUD-13** | **LOW** | Performance | `apps/catalog/models.py`, `datatables_views.py` | Seluruh FK fisik SQL memakai `ON DELETE NO ACTION` (logika di ORM); kueri pencarian `icontains` belum memakai indeks GIN/trigram. |
| **AUD-14** | **INFO** | Repo / Tests | `templates/source/` (225 file); `apps/content/tests.py` | Berkas referensi template TailAdmin `43.632 LOC` berada di repo runtime; `apps.content` belum memiliki unit test khusus. |

---

## 15. Recommendations & Improvement Roadmap

| Fase | Prioritas | Item Perbaikan Konkret | Target Komponen |
|---|---|---|---|
| **Fase 1: Segera (Pre-Production Blocker)** | **P0** | 1. Perbaiki `vercel.json` (`includeFiles`) agar menyertakan seluruh `apps/**`, `templates/**`, `config/**`, dan `private_data/**` (atau hapus pembatasan parsial) lalu verifikasi smoke test `/auth/login/` dan `/dashboard/` pada preview deployment.<br>2. Migrasikan penyimpanan `website_seo.json` ke kolom `JSONField` di `SystemSettings` (atau Supabase Storage) agar `WebsiteSeoSettingsView` berfungsi di lingkungan *read-only* Vercel.<br>3. Perbaiki `_using_db_catalog()` di `apps/public/services.py` agar mensyaratkan minimal 1 `CatalogListing(is_visible=True, publication__production_status='PUBLISHED')`. | `vercel.json`, `apps/core/models.py`, `apps/public/page_content_store.py`, `apps/public/services.py` |
| **Fase 2: Jangka Pendek (1–2 Minggu)** | **P1** | 1. Konsolidasikan seluruh pesan dan metrik `unread_messages_count` pada `editor_home` dan `author_home` ke model `Conversation`/`Message`, lalu deprecate `EditorialMessage`.<br>2. Sinkronkan atau bersihkan `db.sqlite3` (`migrate`) serta perbarui `LANGUAGE_CODE='id'` dan `TIME_ZONE='Asia/Jakarta'`.<br>3. Perbaiki `get_articles_context()` untuk mencegah duplikasi ketika jumlah artikel live = 1, dan selaraskan perilaku editor Quill (`quill-handlers.js`) dengan ekspektasi UI.<br>4. Tambahkan test unit khusus untuk `apps.content` (`ArticleQuerySet.published()` & penjadwalan). | `apps/dashboard/views.py`, `apps/communication/`, `config/settings.py`, `static/vendor/quill/`, `apps/content/tests.py` |
| **Fase 3: Jangka Menengah (1 Bulan)** | **P2** | 1. Integrasikan halaman `/penulis/` dan `dt_authors` dengan data aktual `BookAuthor` + `UserProfile` berbuku terbit (dengan fallback opsional).<br>2. Refaktor `apps/dashboard/views.py` (`1.949 LOC`) dan `forms.py` (`1.055 LOC`) menjadi paket modular berdasarkan domain (`submissions`, `catalog`, `editorial`, `admin`).<br>3. Hapus aplikasi kosong `apps.notifications` dan `apps.publisher` setelah memverifikasi skema migrasi bersih, serta pindahkan `templates/source/` ke luar direktori runtime. | `apps/public/services.py`, `apps/dashboard/`, `apps/notifications/`, `apps/publisher/`, `templates/source/` |
| **Fase 4: Optimasi Lanjutan** | **P3** | 1. Tambahkan *rate limiting* (misalnya `django-ratelimit` / *edge limit*) pada endpoint `/auth/login/`, `/auth/register/`, dan `/kontak/`.<br>2. Tambahkan indeks PostgreSQL `GinIndex`/`pg_trgm` untuk kolom pencarian katalog buku dan daftar naskah saat volume data membesar. | `apps/accounts/views.py`, `apps/public/views.py`, `apps/catalog/models.py` |

---

## 16. Conclusion

Secara fundamental, **Sistem Informasi Penerbitan Buku Penerbit Iwira** memiliki fondasi arsitektur domain yang sangat solid dan terstruktur dengan baik untuk aplikasi monolitik Django 6.1.3. Pemisahan tegas antara *Editorial Workflow* (`apps.submission`), *Produksi & Katalogisasi* (`apps.catalog`), *Penyimpanan Privat vs Publik* (`apps.core.storage`), serta *Kontrol Akses Berlapis* (`apps.accounts.permissions`) menunjukkan pemahaman rekayasa perangkat lunak yang matang terhadap kebutuhan industri penerbitan buku.

Kendati demikian, sistem saat ini berada pada fase transisi antara implementasi awal berbasis konten statis dan operasi database penuh, dengan dua kendala kritis menjelang rilis produksi *serverless* Vercel (`AUD-01` cakupan `vercel.json` dan `AUD-02` persistensi `website_seo.json` pada disk lokal) serta beberapa utang teknis berisiko menengah (`AUD-03` kondisi kosong katalog saat listing = 0, `AUD-04` dual model pesan, dan `AUD-05` *schema drift* pada `db.sqlite3`). Menyelesaikan item Fase 1 dan Fase 2 pada Peta Jalan Perbaikan akan menjadikan sistem sepenuhnya siap operasi produksi dengan reliabilitas, integritas data, dan pemeliharaan jangka panjang yang optimal.

---

## 17. Appendices

### Lampiran A — Daftar Seluruh Diagram Arsitektur & Visualisasi (`./docs/system-analysis/diagrams/`)

| No | Nama Berkas Sumber (`.mmd`) | Berkas Render (`.svg`) | Jenis Diagram | Bagian Laporan |
|---:|---|---|---|---|
| 01 | [`01_system_context.mmd`](./diagrams/01_system_context.mmd) | `diagrams/svg/01_system_context.svg` | System Context Diagram | §3.1 |
| 02 | [`02_high_level_architecture.mmd`](./diagrams/02_high_level_architecture.mmd) | `diagrams/svg/02_high_level_architecture.svg` | High-Level System Architecture | §3.2 |
| 03 | [`03_application_modules.mmd`](./diagrams/03_application_modules.mmd) | `diagrams/svg/03_application_modules.svg` | Application Module Diagram | §3.4 |
| 04 | [`04_uml_use_case.mmd`](./diagrams/04_uml_use_case.mmd) | `diagrams/svg/04_uml_use_case.svg` | UML Use Case Diagram | §5.2 |
| 05 | [`05_uml_class_domain.mmd`](./diagrams/05_uml_class_domain.mmd) | `diagrams/svg/05_uml_class_domain.svg` | UML Class Diagram | §7.2 |
| 06 | [`06_erd_complete.mmd`](./diagrams/06_erd_complete.mmd) | `diagrams/svg/06_erd_complete.svg` | Entity Relationship Diagram (ERD) | §7.1 |
| 07 | [`07_database_schema.mmd`](./diagrams/07_database_schema.mmd) | `diagrams/svg/07_database_schema.svg` | Database Schema Diagram | §6.2 |
| 08 | [`08_business_process_flowchart.mmd`](./diagrams/08_business_process_flowchart.mmd) | `diagrams/svg/08_business_process_flowchart.svg` | Business Process Flowchart | §5.3 |
| 09 | [`09_workflow_submission_editorial.mmd`](./diagrams/09_workflow_submission_editorial.mmd) | `diagrams/svg/09_workflow_submission_editorial.svg` | Workflow State Machine Naskah | §5.4A |
| 10 | [`10_workflow_publication_catalog.mmd`](./diagrams/10_workflow_publication_catalog.mmd) | `diagrams/svg/10_workflow_publication_catalog.svg` | Workflow Produksi & Katalog | §5.4B |
| 11 | [`11_sequence_submission_review.mmd`](./diagrams/11_sequence_submission_review.mmd) | `diagrams/svg/11_sequence_submission_review.svg` | Sequence Diagram Submission & Review | §9.2A |
| 12 | [`12_sequence_catalog_publishing.mmd`](./diagrams/12_sequence_catalog_publishing.mmd) | `diagrams/svg/12_sequence_catalog_publishing.svg` | Sequence Diagram Catalog Publishing | §9.2B |
| 13 | [`13_data_flow_diagram.mmd`](./diagrams/13_data_flow_diagram.mmd) | `diagrams/svg/13_data_flow_diagram.svg` | Data Flow Diagram (DFD) | §9.1 |
| 14 | [`14_request_response_lifecycle.mmd`](./diagrams/14_request_response_lifecycle.mmd) | `diagrams/svg/14_request_response_lifecycle.svg` | Request-Response Lifecycle | §9.3 |
| 15 | [`15_auth_and_rbac_flow.mmd`](./diagrams/15_auth_and_rbac_flow.mmd) | `diagrams/svg/15_auth_and_rbac_flow.svg` | Authentication & RBAC Flow | §9.4 |
| 16 | [`16_deployment_architecture.mmd`](./diagrams/16_deployment_architecture.mmd) | `diagrams/svg/16_deployment_architecture.svg` | Deployment Architecture | §12.1 |
| 17 | [`17_module_dependency.mmd`](./diagrams/17_module_dependency.mmd) | `diagrams/svg/17_module_dependency.svg` | Inter-App Dependency Diagram | §9.5 |

### Lampiran B — Daftar Berkas Inventaris (`./docs/system-analysis/inventory/`)
1. [`modules_inventory.csv`](./inventory/modules_inventory.csv) — Inventaris 10 aplikasi Django internal.
2. [`models_data_dictionary.csv`](./inventory/models_data_dictionary.csv) — Kamus data 24 model & 272 field/relasi.
3. [`database_tables_actual.csv`](./inventory/database_tables_actual.csv) — Matriks perbandingan 34 tabel PostgreSQL vs 35 tabel `db.sqlite3`.
4. [`url_routes_inventory.csv`](./inventory/url_routes_inventory.csv) — Inventaris 92 rute URL aplikasi + handler view.
5. [`security_and_audit_findings.csv`](./inventory/security_and_audit_findings.csv) — Daftar 14 temuan audit (`AUD-01` s.d. `AUD-14`).
6. [`inventory_summary.md`](./inventory/inventory_summary.md) — Ringkasan eksekutif inventaris codebase & basis data.

### Lampiran C — Referensi Kunci Lokasi Source Code Terverifikasi
- **Konfigurasi Utama:** `config/settings.py` (387 LOC), `config/urls.py` (46 LOC), `config/wsgi.py` (17 LOC), `vercel.json` (8 LOC).
- **Storage & Audit Inti:** `apps/core/models.py`, `apps/core/storage.py` (266 LOC), `apps/core/signals.py` (92 LOC), `apps/core/apps.py`.
- **Autentikasi & RBAC:** `apps/accounts/models.py` (131 LOC), `apps/accounts/permissions.py` (101 LOC), `apps/accounts/forms.py` (305 LOC), `apps/accounts/views.py` (184 LOC).
- **Workflow Naskah:** `apps/submission/models.py` (363 LOC), `apps/submission/workflow.py` (694 LOC), `apps/submission/validators.py` (57 LOC), `apps/submission/storage.py` (67 LOC).
- **Katalog & ISBN:** `apps/catalog/models.py` (634 LOC), `apps/catalog/services.py` (362 LOC), `apps/catalog/admin.py` (111 LOC).
- **Komunikasi & Konten:** `apps/communication/models.py` (283 LOC), `apps/communication/services.py` (415 LOC), `apps/communication/validators.py` (66 LOC), `apps/content/models.py` (102 LOC).
- **Portal Publik & Dashboard:** `apps/public/services.py` (492 LOC), `apps/public/page_content_store.py`, `apps/dashboard/navigation.py` (312 LOC), `apps/dashboard/datatables.py` (113 LOC), `apps/dashboard/datatables_views.py` (801 LOC), `apps/dashboard/forms.py` (1.055 LOC), `apps/dashboard/views.py` (1.949 LOC).
