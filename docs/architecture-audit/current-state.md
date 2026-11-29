# Current State Architecture & Database Audit (Phase 01)

Dokumen ini merupakan hasil audit menyeluruh *read-only* terhadap codebase Django Penerbit Iwira dan database aktual `db.sqlite3` per **2026-11-29**, sebelum dilakukan refactoring arsitektur pada fase berikutnya.

---

## 1. Struktur Aplikasi Django & Konfigurasi Inti

### 1.1 `config/settings.py` & `config/urls.py`
- **Framework**: Django `6.1.3`, Python `3.15.0`.
- **Database default**: `django.db.backends.sqlite3` (`db.sqlite3`), dapat diarahkan ke PostgreSQL/MySQL via environment variable (`DB_ENGINE`, `DB_NAME`, dll.).
- **Custom User Model**: `AUTH_USER_MODEL = 'accounts.User'` (login berbasis `email`, bukan `username`).
- **Storage terpisah**:
  - `STATIC_ROOT`: `staticfiles/`, `STATICFILES_DIRS`: `[BASE_DIR / 'static']`.
  - `MEDIA_ROOT`: `media/` (`/media/` dilayani saat `DEBUG=True` di `config/urls.py`).
  - `PRIVATE_MEDIA_ROOT`: `private_media/` (untuk berkas naskah dan lampiran percakapan, tidak diekspos sebagai URL publik).
  - `PRIVATE_DATA_ROOT`: `private_data/`, dengan `PUBLIC_PAGES_CONTENT_FILE = private_data/public_pages_content.json` untuk konten CMS halaman statis & SEO.
- **Root URL Routing (`config/urls.py`)**:
  - `/admin/` → Django Admin.
  - `/auth/` → `apps.accounts.urls` (`app_name='auth'`).
  - `/dashboard/` → `apps.dashboard.urls` (`app_name='dashboard'`).
  - `/` → `apps.public.urls` (`app_name='public'`).
  - Apps domain (`catalog`, `content`, `communication`, `submission`, `publisher`, `core`, `notifications`) memiliki `urls.py` kosong; seluruh endpoint authenticated dashboard saat ini terpusat di `apps/dashboard/`.

### 1.2 Daftar Aplikasi Lokal (`INSTALLED_APPS`)
| App | Peran Aktual | Model Terdaftar | Catatan |
| :--- | :--- | :--- | :--- |
| `apps.core` | Utilitas slug, pencatat aktivitas | `ActivityLog` | Dipakai hampir semua app. |
| `apps.accounts` | Autentikasi, RBAC, profil user | `User`, `UserProfile` | Email-based `AbstractUser`, signals sinkron Group. |
| `apps.submission` | Alur pengajuan & review naskah | `ManuscriptSubmission`, `ManuscriptVersion`, `EditorAssignment`, `EditorialReview`, `SubmissionHistory` | Menyimpan berkas di `PrivateManuscriptStorage`. |
| `apps.catalog` | Katalog buku & kategori | `BookCategory`, `Book`, `PublishedBook` | `PublishedBook` baru ditambahkan berelasi 1-to-1 ke `Book`. |
| `apps.content` | Artikel & pengumuman publik | `Article` | Sebelumnya `Announcement`, di-rename via migrasi `0003`. |
| `apps.communication` | Pesan kontak, chat naskah, notifikasi, log email | `ContactMessage`, `EditorialMessage`, `Conversation`, `Message`, `MessageAttachment`, `Notification`, `EmailNotificationLog` | Memegang notifikasi in-app dan audit log email. |
| `apps.publisher` | Profil kelembagaan penerbit | `PublisherProfile` | `AuthorGuideline` & `PublishingService` dihapus di migrasi `0002`. |
| `apps.notifications` | Placeholder | *(tidak ada model)* | `models.py` masih berisi docstring placeholder. |
| `apps.public` | Halaman publik, layanan konteks & JSON store | *(tidak ada model)* | Membaca DB domain atau fallback `data.py` + `public_pages_content.json`. |
| `apps.dashboard` | Portal UI Admin/Publisher/Editor/Author & DataTables JSON | *(tidak ada model)* | Menampung hampir semua forms, views, DataTables, navigasi. |

---

## 2. Perbandingan `models.py` vs `migrations` vs `db.sqlite3`

Hasil pemeriksaan menggunakan `makemigrations --check --dry-run`, `MigrationRecorder.Migration`, dan `PRAGMA table_info` pada `db.sqlite3`:
- **Status Migrasi**: **32 migrasi** telah diterapkan (`accounts`: 1, `admin`: 3, `auth`: 12, `catalog`: 2, `communication`: 3, `content`: 3, `contenttypes`: 2, `core`: 1, `publisher`: 2, `sessions`: 1, `submission`: 2).
- **Konsistensi Schema (`col_diffs`)**: **0 perbedaan kolom** antara definisi `models.py` dan tabel aktual di `db.sqlite3`. `makemigrations --check --dry-run` menghasilkan `No changes detected`.
- **Tabel M2M / Sistem DB-only yang wajar**: `accounts_user_groups`, `accounts_user_user_permissions`, `auth_group_permissions`, `communication_conversation_participants`, `django_migrations`.

---

## 3. Data Aktual di `db.sqlite3`

Total seluruh tabel SQLite dan jumlah baris aktual saat audit:

| Tabel SQLite | Baris | Ringkasan Data Aktual |
| :--- | :---: | :--- |
| `accounts_user` | 4 | `id=1` Roy Andika (`ADMIN`, superuser), `id=2` Penerbit Iwira (`PUBLISHER`), `id=3` Author Penulis (`AUTHOR`), `id=4` Editor Iwira (`EDITOR`). Semuanya aktif & terverifikasi. |
| `accounts_userprofile` | 4 | Satu profil per user. |
| `auth_group` / `auth_group_permissions` | 4 / 21 | 4 group sesuai `User.Role` (`ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR`). |
| `submission_manuscriptsubmission` | 1 | `id=1`, `submission_code='IWR-2026-0001'`, `author_id=3`, `assigned_editor_id=4`, `title='Judul 123'`, `category='Fiksi & Sastra'`, `service_package='Self-Publishing / Populer'`, `estimated_pages=250`, **`current_status='UNDER_REVIEW'`**. |
| `submission_manuscriptversion` | 1 | `id=1`, `submission_id=1`, `version_number=1`, `file='manuscripts/IWR-2026-0001/v1_jawaban-assignment.pdf'`, `uploaded_by_id=3`. |
| `submission_editorassignment` | 1 | `id=1`, `submission_id=1`, `editor_id=4`, `assigned_by_id=2`, `status='ACCEPTED'`. |
| `submission_editorialreview` | 1 | `id=1`, `submission_id=1`, `reviewer_id=4`, `manuscript_version_id=1`, **`decision='ACCEPT'`**, `review_note='Sudah baik dan akan diproses lebih lanjut oleh penerbit'`. |
| `submission_submissionhistory` | 5 | `DRAFT` → `SUBMITTED` → `ASSIGNED` → `UNDER_REVIEW` → `UNDER_REVIEW` (*"Editor mengirim rekomendasi final: Rekomendasi Diterima (menunggu keputusan Publisher)."*). |
| `catalog_book` | 0 | Kosong (website publik `/katalog/` saat ini jatuh ke data statis `apps/public/data.py` `BOOKS`). |
| `catalog_bookcategory` | 0 | Kosong. |
| `catalog_publishedbook` | 0 | Kosong. |
| `content_article` | 10 | 10 artikel dummy (`Berita`: 3, `Pengumuman`: 4, `Literasi`: 3), semuanya `author_id=2` (`Penerbit Iwira`), terpublikasi dengan cover PNG di `media/articles/2026/11/`. |
| `publisher_publisherprofile` | 0 | Kosong (publik menggunakan `private_data/public_pages_content.json` & `data.py`). |
| `communication_notification` | 7 | Notifikasi workflow terkait `IWR-2026-0001`. |
| `communication_emailnotificationlog` | 6 | Log pengiriman email idempoten terkait `IWR-2026-0001`. |
| `core_activitylog` | 22 | Log aktivitas dashboard. |

> **Temuan Kritis pada Data Aktual**: Submission `IWR-2026-0001` sudah memiliki `EditorialReview` dengan `decision = 'ACCEPT'`, tetapi statusnya masih tertahan di `UNDER_REVIEW` karena state machine saat ini tidak memiliki status `RECOMMENDED_ACCEPTED` (editor recommendation hanya dicatat di `SubmissionHistory` dengan `old_status == new_status == 'UNDER_REVIEW'`).

---

## 4. Audit Model, Relasi, Status, & Lifecycle Saat Ini

### 4.1 Model & Relasi Utama
1. **`apps.submission`**:
   - `ManuscriptSubmission` → FK `author` (`accounts.User`, `CASCADE`), FK `assigned_editor` (`accounts.User`, `SET_NULL`, nullable).
   - `ManuscriptVersion` → FK `submission` (`CASCADE`), FK `uploaded_by` (`accounts.User`, `SET_NULL`), `unique_together=('submission', 'version_number')`.
   - `EditorAssignment` → FK `submission` (`CASCADE`), FK `editor` (`CASCADE`), FK `assigned_by` (`SET_NULL`).
   - `EditorialReview` → FK `submission` (`CASCADE`), FK `reviewer` (`CASCADE`), FK `manuscript_version` (`SET_NULL`, nullable).
   - `SubmissionHistory` → FK `submission` (`CASCADE`), FK `changed_by` (`SET_NULL`, nullable).
2. **`apps.catalog`**:
   - `BookCategory` (`name` unique, `slug` unique, `is_active`, `display_order`).
   - `Book` → FK `category` (`BookCategory`, `PROTECT`), FK `author_user` (`accounts.User`, `SET_NULL`, nullable). **Tidak ada relasi ke `ManuscriptSubmission`**.
   - `PublishedBook` → `OneToOneField` ke `Book` (`CASCADE`, `related_name='catalog_entry'`). Menyimpan metadata etalase (`pages_full`, `paper`, `format_note`, `meta_description`, `author_role`, `author_bio`, `author_slug`, `highlights`, `chapters`, `shopee_url`, `tokopedia_url`, `display_order`).
3. **`apps.communication`**:
   - `Conversation`, `EditorialMessage`, `Notification`, `EmailNotificationLog` berelasi ke `submission.ManuscriptSubmission`. Tidak ada relasi ke `catalog.Book` atau entitas produksi/publikasi.

### 4.2 Status & State Machine Saat Ini
- **`ManuscriptSubmission.current_status`** (11 status dalam satu kolom):
  `DRAFT`, `SUBMITTED`, `SCREENING`, `ASSIGNED`, `UNDER_REVIEW`, `REVISION_REQUIRED`, `REVISION_SUBMITTED`, `ACCEPTED`, `REJECTED`, `IN_PRODUCTION`, `PUBLISHED`.
- **`ALLOWED_TRANSITIONS` (`apps/submission/workflow.py`)**:
  - `ACCEPTED` hanya bisa ke `IN_PRODUCTION` atau `PUBLISHED`.
  - `IN_PRODUCTION` hanya bisa ke `PUBLISHED`.
  - `PUBLISHED` dan `REJECTED` adalah terminal state (`set()`).
  - **Masalah Konseptual**:
    1. **Editorial lifecycle** (`DRAFT`..`RECOMMENDED_ACCEPTED` / `ACCEPTED` / `REJECTED`) tercampur dengan **Production lifecycle** (`IN_PRODUCTION`) dan **Publication lifecycle** (`PUBLISHED`) dalam satu field `ManuscriptSubmission.current_status`.
    2. Status `RECOMMENDED_ACCEPTED` / `RECOMMENDED_REJECTED` (hasil telaah Editor) tidak ada sebagai status tersendiri di `ManuscriptSubmission`.
    3. Ketika `ManuscriptSubmission` mencapai `ACCEPTED`, `IN_PRODUCTION`, atau `PUBLISHED`, **tidak ada mekanisme atau relasi database** yang menghubungkan/mempromosikannya menjadi `Book` maupun `Publication`.
- **`Book.publication_status`** (3 status): `DRAFT`, `PUBLISHED`, `ARCHIVED`.
  - **Masalah Konseptual**:
    1. `Book` mencampur identitas bibliografi (`title`, `subtitle`, `description`, `category`, `cover`, `author`) dengan data publikasi/produksi (`isbn`, `e_isbn`, `publication_year`, `pages`, `format`, `publication_status`) dan harga (`price`, `ebook_price`).
    2. `PublishedBook` otomatis dibuat setiap kali `Book.publication_status == 'PUBLISHED'` melalui signal `sync_published_book_on_save`, serta menyimpan atribut display (`highlights`, `chapters`, `meta_description`) sekaligus channel penjualan (`shopee_url`, `tokopedia_url`) tanpa pemisahan tegas antara `Publication`, `CatalogListing` (`is_visible`), dan `SalesChannel`.
    3. Buku yang berstatus `PUBLISHED` otomatis langsung dianggap tampil di katalog publik (`PublishedBook.objects.filter(book__publication_status=Book.STATUS_PUBLISHED)`), sehingga tidak bisa menyembunyikan buku published dari etalase katalog tanpa menurunkan statusnya ke `DRAFT`/`ARCHIVED`.

---

## 5. Audit Security, Auth, RBAC, Views, Templates, Admin, JS, & Tests

### 5.1 Autentikasi & Permission
- `accounts/models.py` + `accounts/permissions.py`: Role `ADMIN`, `PUBLISHER`, `EDITOR`, `AUTHOR` disinkronkan via `post_save`/`post_migrate` signals ke `auth.Group`.
- Semua view dashboard dilindungi `@role_required(...)` dan `@permission_required(...)` dengan object-level isolation (`Author` hanya melihat submission miliknya; `Editor` hanya melihat submission yang ditugaskan kepadanya).
- `PrivateManuscriptStorage` menyimpan dokumen di `private_media/` dan `url()` melempar `ValueError`; pengunduhan hanya lewat view terotorisasi (`dashboard:download_manuscript`, `dashboard:download_attachment`).
- Registrasi publik memakai signed token verifikasi email (`accounts/emails.py`).

### 5.2 Forms, Views, & Templates
- Hampir seluruh form (`ManuscriptSubmissionForm`, `EditorialReviewForm`, `FinalEditorialDecisionForm`, `BookForm`, `PublishedBookForm`, `ArticleForm`) dan views berada di `apps/dashboard/forms.py` & `apps/dashboard/views.py`.
- Tabel dashboard menggunakan server-side DataTables JSON (`apps/dashboard/datatables_views.py` + `apps/dashboard/datatables.py`) sebanyak 13 endpoint `datatables/...` yang diinisialisasi otomatis oleh `static/dashboard/js/datatables-handlers.js`.
- Konfirmasi form menggunakan SweetAlert2 (`static/dashboard/js/swal-handlers.js` via atribut `data-swal-confirm`).
- Rich text textarea memakai Quill (`static/vendor/quill/quill-handlers.js`), dan array dinamis halaman Tentang Kami memakai `static/dashboard/js/about-collections.js`.
- Tidak ada REST API eksternal; satu-satunya JSON endpoint adalah DataTables (`dashboard:dt_*`, dilindungi session + `@role_required` + `@permission_required`).

### 5.3 Django Admin
- Seluruh model domain terdaftar di `admin.py` masing-masing app (`UserAdmin`, `BookAdmin` + `PublishedBookInline`, `PublishedBookAdmin`, `ArticleAdmin`, `ManuscriptSubmissionAdmin`, dll.).
- `ManuscriptSubmissionAdmin`, `ManuscriptVersionAdmin`, `EditorAssignmentAdmin`, `EditorialReviewAdmin`, `SubmissionHistoryAdmin`, `ActivityLogAdmin` memblokir penghapusan audit trail (`has_delete_permission` `False` kecuali draft submission).

### 5.4 Test Suite Saat Ini
- Total **70 test** terdistribusi pada:
  - `apps/accounts/tests.py`: 14 test (auth, register, email verification, RBAC).
  - `apps/communication/tests.py`: 6 test (conversation privacy, attachments, notification idempotency).
  - `apps/core/tests_audit.py`: 5 test (audit log, admin protections, static assets, route status).
  - `apps/dashboard/tests.py`: 18 test (RBAC matrix, sidebar role menu, user CRUD, DataTables endpoints, XSS/HTML sanitization, activity logs).
  - `apps/dashboard/tests_cms.py`: 10 test (book category CRUD, book + `PublishedBook` CRUD, article CRUD, `seed_dummy_articles`, publisher profile, contact message, static JSON editor, SEO settings).
  - `apps/public/tests.py`: 9 test (public pages, SEO tags, 404, static assets, pagination).
  - `apps/submission/tests.py`: 8 test (OJS submission workflow, versioning, editor review, file validation, private download).

---

## 6. Dependency Antar Aplikasi

- `apps.core` ← diimpor oleh `accounts`, `catalog`, `content`, `communication`, `submission`, `dashboard`.
- `apps.accounts` ← menjadi FK target `catalog`, `content`, `submission`, `communication`, `core`, serta RBAC `dashboard`.
- `apps.submission` ← diimpor oleh `communication` (conversation & notifications) dan `dashboard` (views, forms, DataTables).
- `apps.catalog` ← diimpor oleh `public` (`services.py`) dan `dashboard` (`views.py`, `forms.py`, `datatables_views.py`).
- `apps.communication` ← mengimpor `submission.storage` (`PrivateManuscriptStorage`) dan mereferensikan `submission.ManuscriptSubmission` via string FK; diimpor oleh `submission.workflow`, `dashboard`.
- `apps.public` ← mengimpor `catalog`, `content`, `publisher`; `dashboard` mengimpor `public.data` dan `public.page_content_store`.

---

## 7. Bagian yang Harus Dipertahankan vs Perlu Di-Refactor

### Harus Dipertahankan
1. Model `accounts.User` (email auth), `accounts.UserProfile`, `ROLE_PERMISSIONS`, dan sinyal Group RBAC.
2. Inti model editorial `ManuscriptSubmission`, `ManuscriptVersion`, `EditorAssignment`, `EditorialReview`, `SubmissionHistory` beserta `PrivateManuscriptStorage` dan `validate_manuscript_file`.
3. `apps.communication` (`Conversation`, `Message`, `MessageAttachment`, `Notification`, `EmailNotificationLog`) dan `apps.core.ActivityLog`.
4. CMS halaman statis berbasis JSON privat (`private_data/public_pages_content.json`), `Article` (`content_article`), Quill, SweetAlert2 handlers, dan server-side DataTables.
5. `Book.cover` sebagai sumber tunggal gambar sampul antara dashboard dan publik.

### Perlu Di-Refactor
1. **Pemisahan 4 Lifecycle**:
   - **Editorial Lifecycle (`apps.submission`)**: `ManuscriptSubmission` hanya menangani hingga rekomendasi editor (`RECOMMENDED_ACCEPTED` / `RECOMMENDED_REJECTED`) dan keputusan editorial Publisher (`ACCEPTED` / `REJECTED`), tidak lagi menyimpan `IN_PRODUCTION` & `PUBLISHED`.
   - **Book & Publication Lifecycle (`apps.catalog` / domain publikasi)**: Memisahkan `Book` (identitas bibliografi: `title`, `subtitle`, `slug`, `description`, `category`, `cover`, `author`, link opsional ke `submission`) dari **`Publication`** (data produksi, status `PRODUCTION` → `READY_TO_PUBLISH` → `PUBLISHED` → `ARCHIVED`, ISBN/E-ISBN, halaman, format, kertas, tahun terbit, jadwal/tanggal terbit).
   - **Catalog / Display Lifecycle**: Mengganti/merefaktor `PublishedBook` menjadi **`CatalogListing`** yang berelasi ke `Publication` (bukan langsung ke `Book` yang statusnya campur aduk) dengan flag kontrol visibilitas eksplisit (`is_visible`, `is_featured`, `display_order`, `price`, `ebook_price`, `highlights`, `chapters`, SEO) sehingga buku `PUBLISHED` dapat dipilih tampil atau disembunyikan di katalog publik.
   - **Sales Channel**: Memisahkan `shopee_url` / `tokopedia_url` menjadi model **`SalesChannel`** (misal `Shopee`, `Tokopedia`, `WhatsApp`, `Google Play Books`, dll.) yang berelasi ke `CatalogListing` atau `Publication` agar fleksibel dan tidak terkunci 2 kolom statis.
2. **Transisi Otomatis `Editor Review` → `Submission`**: Ketika Editor mengirim rekomendasi `ACCEPT`/`REJECT`, status submission harus dapat memasuki `RECOMMENDED_ACCEPTED` / `RECOMMENDED_REJECTED` (tidak tertahan di `UNDER_REVIEW`).
3. **Jembatan Editorial → Production**: Menyediakan alur eksplisit dari submission berstatus `ACCEPTED` untuk menghasilkan/menautkan record `Book` + `Publication`.

---

## 8. Analisis Risiko Refactoring

| Kategori Risiko | Deskripsi Risiko | Mitigasi |
| :--- | :--- | :--- |
| **Data Eksisting (`IWR-2026-0001`)** | Submission `IWR-2026-0001` berstatus `UNDER_REVIEW` tetapi sudah punya `EditorialReview(decision='ACCEPT')`. Jika state machine baru mensyaratkan `RECOMMENDED_ACCEPTED` sebelum `ACCEPTED`, data eksisting bisa terjebak. | Sertakan data migration (atau kompatibilitas transisi `UNDER_REVIEW` → `ACCEPTED` / auto-migrate `IWR-2026-0001` ke `RECOMMENDED_ACCEPTED`) serta uji regresi khusus data eksisting pada Phase 06. |
| **Migration Risk (`catalog_book` & `catalog_publishedbook`)** | Memindah kolom dari `Book` (`isbn`, `pages`, `publication_status`, dll.) ke `Publication` dan mengganti `PublishedBook` ke `CatalogListing` akan menimbulkan `RemoveField`/`DeleteModel` bila tidak dikelola bertahap. | Gunakan pola multi-step migration: tambah tabel baru (`Publication`, `CatalogListing`, `SalesChannel`), migrasi data (`RunPython`) bila ada row di environment lain, baru hapus/rapikan kolom usang setelah sinkronisasi teruji. |
| **Broken Dependency Risk (`apps.public` & `apps.dashboard`)** | `apps.public.services` (termasuk `get_missing_model_dependencies`, `_using_db_catalog`, `get_catalog_context`), `apps.dashboard.forms`, `views.py`, `datatables_views.py`, dan `tests_cms.py` langsung mengakses `Book.isbn`, `Book.publication_status`, `PublishedBook`. | Pertahankan interface context serializer ke template publik (`book['isbn']`, `book['cover_url']`, `book['price_print']`, dll.) dan perbarui seluruh consumer sekaligus di tiap fase + jalankan seluruh test suite. |
| **Submission Status Constant Breaking Tests** | `apps/submission/tests.py`, `apps/communication/tests.py`, dan `apps/dashboard/tests.py` menguji transisi ke `IN_PRODUCTION` dan `PUBLISHED` pada `ManuscriptSubmission`. | Update test workflow bersamaan dengan pemindahan lifecycle `IN_PRODUCTION`/`PUBLISHED` ke domain `Publication` di Phase 02 & Phase 05, bukan mengubah secara sepihak tanpa menyesuaikan test & UI. |

---

## 9. Rekomendasi Urutan Refactoring

1. **Phase 02 — Refactor Submission Workflow**: Murnikan `ManuscriptSubmission` ke editorial lifecycle (`DRAFT` → `SUBMITTED` → `SCREENING` → `ASSIGNED` → `UNDER_REVIEW` → `REVISION_REQUIRED` / `REVISION_SUBMITTED` → `RECOMMENDED_ACCEPTED` / `RECOMMENDED_REJECTED` → `ACCEPTED` / `REJECTED`), pisahkan status non-editorial secara bersih.
2. **Phase 03 — Refactor Book & Publication Domain**: Pisahkan `Book` (bibliografi + relasi opsional ke `ManuscriptSubmission` + `cover` tunggal) dan `Publication` (produksi, ISBN, format, status `PRODUCTION`/`READY_TO_PUBLISH`/`PUBLISHED`/`ARCHIVED`).
3. **Phase 04 — Implement Catalog Listing & Sales Channels**: Implementasikan `CatalogListing` (terhubung ke `Publication`, `is_visible`, `is_featured`, `display_order`, `price`, `ebook_price`, `highlights`, `chapters`) dan `SalesChannel`.
4. **Phase 05 — Integrate End-to-End Workflow**: Hubungkan alur `Author → Submission → Review → Recommended Accepted → Accepted → Book & Publication → Published → CatalogListing → Public Catalog`.
5. **Phase 06 — Data Migration & Regression QA**: Migrasi data aman (termasuk verifikasi `IWR-2026-0001`), validasi integrity DB, foreign key, dan regression test.
6. **Phase 07 — Update UI to Match Final Architecture**: Perbarui template dashboard & halaman publik sesuai domain terpisah tanpa mengubah source referensi template.
7. **Phase 08 — Final System QA & Architecture Validation**: Audit akhir seluruh sistem, permission, status per domain, dan end-to-end test.
