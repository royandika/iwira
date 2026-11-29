# Phase 06 — Data Migration & Regression QA Report

Laporan ini mendokumentasikan hasil audit integritas database, migrasi skema, pengujian regresi lintas fitur, negative permission testing, serta pengukuran performa kueri N+1 setelah refactoring domain **Phase 02–05**.

---

## 1. Integritas Database, Data Existing (`IWR-2026-0001`), & Migrasi

| ID | Test Case | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| DB-01 | Pemeriksaan `PRAGMA foreign_key_check` & `PRAGMA integrity_check` pada `db.sqlite3` | Tidak ada pelanggaran FK dan `integrity_check = ok` | `PRAGMA fk_check: []`, `integrity: [('ok',)]` | **PASS** |
| DB-02 | Konsistensi relasi, nullable, & status domain (`Book`, `BookAuthor`, `Publication`, `CatalogListing`, `ManuscriptSubmission`) | Tidak ada status invalid maupun orphan record | `Invalid sub statuses: 0`, `Invalid pub statuses: 0`, `Orphan BookAuthors: 0`, `Orphan CatalogListings: 0` | **PASS** |
| DB-03 | Aksesibilitas & integritas data submission existing `IWR-2026-0001` | Tetap utuh di DB beserta relasi `author`, `assigned_editor`, `versions`, `assignments`, `history`, `reviews` | `IWR-2026-0001` (`id=1`) status `RECOMMENDED_ACCEPTED`, `author=author@iwira.web.id` (`id=3`), `editor=editor@iwira.web.id` (`id=4`), `v1=jawaban-assignment.pdf`, assignment `ACCEPTED`, `history_count=6`, `reviews_count=1` | **PASS** |
| DB-04 | Konsistensi & reproduksi migrasi dari database SQLite kosong (`migrate` + `makemigrations --check --dry-run`) | Semua migrasi terpasang bersih dan `SalesChannel` default ter-seed | `Fresh DB migrate OK`, channel ter-seed: `['shopee', 'tokopedia', 'website', 'google_play_books']`, `No changes detected` | **PASS** |

---

## 2. Pengujian Regresi Lintas Modul & Negatif Test (`manage.py test`)

Seluruh suite pengujian proyek dijalankan melalui `.\.venv\Scripts\python.exe manage.py test` dan lulus penuh: **`Ran 85 tests in 255.293s — OK`** (0 failure, 0 error, 0 skipped).

| ID | Area / Test Case | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| REG-01 | Auth flow (signup, login, logout, proteksi rute anonim ke login redirect) | User tanpa login redirect (`302`) ke `/auth/login/`, login/logout berfungsi | Terverifikasi di `apps.accounts.tests` & `Phase06RegressionAndPerformanceQATests.test_anonymous_dashboard_access_blocked_and_auth_login_logout_flow` | **PASS** |
| REG-02 | Editorial workflow (draft, upload PDF/DOC/DOCX, screening, assign editor, accept/decline, revision loop, reject, withdraw, internal notes privacy) | Transisi status & audit history valid; `internal_note` tersembunyi dari Author | Terverifikasi di `apps.submission.tests` | **PASS** |
| REG-03 | Book, `BookAuthor`, `Publication` lifecycle (`NOT_STARTED -> IN_PRODUCTION -> READY_TO_PUBLISH -> PUBLISHED -> ARCHIVED`), & validasi kelengkapan rilis | Gagal jika cover/ISBN/metadata kosong; submission `RECOMMENDED_ACCEPTED` tetap tidak berubah menjadi `PUBLISHED` | Terverifikasi di `apps.catalog.tests` (`BookPublicationDomainTests`) | **PASS** |
| REG-04 | `CatalogListing`, `SalesChannel`, `CatalogListingChannel` (`PUBLISHED + HIDDEN` vs `DISPLAYED`, harga, urutan, arsip otomatis hide) | Hanya `Publication.PUBLISHED` + `CatalogListing.is_visible=True` yang tampil di web publik sesuai `display_order` | Terverifikasi di `apps.catalog.tests` (`CatalogListingDomainTests`) & `apps.dashboard.tests_cms` | **PASS** |
| REG-05 | Workflow end-to-end terintegrasi (Author -> Submission -> Editor -> Book -> Production -> Publish -> Catalog -> Public) & 4 badge status UI terpisah | Seluruh alur sukses lintas role serta 4 badge (`Editorial`, `Production`, `Publication`, `Catalog`) terpisah jelas | Terverifikasi di `apps.dashboard.tests_e2e_workflow` (`Phase05EndToEndWorkflowTests`) | **PASS** |
| REG-06 | Halaman publik (`public:home`, `public:about`, `public:books`, `public:book_detail`, `public:articles`, `public:contact`) | HTTP `200` untuk semua halaman aktif, slug non-aktif/tersembunyi `404` | Terverifikasi di `apps.public.tests` & `Phase06RegressionAndPerformanceQATests` | **PASS** |
| NEG-01 | Author mencoba publish buku atau assign editor secara langsung | Ditolak server-side (`HTTP 403`) | `403` untuk POST `publication_transition` & `assign_editor` | **PASS** |
| NEG-02 | Editor mencoba publish buku atau mengubah harga / visibility `CatalogListing` | Ditolak server-side (`HTTP 403`), harga & `is_visible` tidak berubah | `403`, nilai `price=80000` dan `is_visible=False` tetap utuh | **PASS** |
| NEG-03 | Publisher mengakses halaman sensitif Admin (`settings`, `users`, `user_create`, `activity_logs`) | Ditolak server-side (`HTTP 403`) | Semua endpoint Admin mengembalikan `403` | **PASS** |
| NEG-04 | Buku `PUBLISHED` namun `CatalogListing.is_visible=False` diakses di katalog & detail publik | Tidak tampil di `public:books`, `public:book_detail` mengembalikan `404` | Tidak ditemukan di katalog publik & detail `404` | **PASS** |

---

## 3. Audit Performa & Pencegahan N+1 Queries

Pengukuran jumlah SQL query dilakukan dengan `CaptureQueriesContext` membandingkan jumlah data **N=1** vs **N=7** set lengkap (`ManuscriptSubmission` + `Book` + `BookAuthor` + `Publication` + `CatalogListing` + `CatalogListingChannel`):

| Halaman / Endpoint | SQL Queries (N=1) | SQL Queries (N=7) | Delta | Status |
|---|---|---|---|---|
| Submission List (`dashboard:dt_submissions`) | `6` | `6` | `0` | **PASS** |
| Submission Detail (`dashboard:submission_detail`) | `17` | `17` | `0` | **PASS** |
| Book List (`dashboard:dt_books`) | `10` | `10` | `0` | **PASS** |
| Publication / ISBN List (`dashboard:dt_isbn`) | `8` | `8` | `0` | **PASS** |
| Catalog List (`dashboard:catalog`) | `16` | `16` | `0` | **PASS** |
| Public Catalog (`public:books`) | `13` | `13` | `0` | **PASS** |

---

## 4. Bug yang Ditemukan & Tindakan Perbaikan

1. **Prefetch cache bypass pada properti relasi model ([models.py](file:///C:/laragon/www/iwira/apps/catalog/models.py))**:
   - *Temuan*: `Book.ordered_authors`, `Book.primary_publication`, dan `CatalogListing.active_channels` memanggil `.select_related()`, `.filter()`, `.order_by()`, atau `.first()` langsung pada `RelatedManager`, sehingga menembus/mengabaikan hasil `prefetch_related(...)` dan berpotensi memicu query N+1 saat daftar buku bertambah.
   - *Perbaikan*: Memanfaatkan `self._prefetched_objects_cache` (`book_authors`, `publications`, `channel_links`) apabila data sudah di-prefetch, lalu melakukan penyaringan/pengurutan di memori sehingga jumlah kueri konstan $O(1)$.
2. **Missing `prefetch_related('publications')` di `publisher_home` ([views.py](file:///C:/laragon/www/iwira/apps/dashboard/views.py))**:
   - *Temuan*: `publisher_home` merender `book.primary_publication.isbn` untuk daftar `db_books[:5]` tanpa prefetch `publications`.
   - *Perbaikan*: Menambahkan `.prefetch_related('publications')` pada queryset `books_qs`.
3. **Pengujian otomatis regresi negatif & performa ([tests_regression_qa.py](file:///C:/laragon/www/iwira/apps/dashboard/tests_regression_qa.py))**:
   - *Tindakan*: Menambahkan `Phase06RegressionAndPerformanceQATests` sebagai guard berkelanjutan sebelum memasuki fase polishing UI.
