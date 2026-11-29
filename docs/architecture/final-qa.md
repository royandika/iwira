# Phase 08 — Final System QA & Architecture Validation

Validasi akhir menyeluruh atas arsitektur domain, konsistensi status, data & migrasi database, keamanan server-side, tampilan website publik, dashboard per role, serta seluruh hasil regresi **Phase 01–08** pada `C:\laragon\www\iwira`.

---

## Ringkasan Status Validasi

| Komponen | Status | Ringkasan Bukti Verifikasi |
|---|---|---|
| **Architecture** | **PASS** | Pemisahan domain penuh `Submission` (`apps.submission`) → `Book` & `BookAuthor` → `Publication` → `CatalogListing` & `CatalogListingChannel` → `SalesChannel` (`apps.catalog`). |
| **Database** | **PASS** | `PRAGMA foreign_key_check: []`, `PRAGMA integrity_check: [('ok',)]`, 0 duplikat ISBN, 0 orphan `Book`/`Publication`/`CatalogListing`, 0 broken submission FK; `IWR-2026-0001` utuh (`RECOMMENDED_ACCEPTED`). |
| **Migration** | **PASS** | `manage.py makemigrations --check --dry-run` menghasilkan `No changes detected`; seluruh migrasi (`catalog.0001` s.d. `0004`, `submission.0001` s.d. `0003`) dapat direproduksi dari database kosong tanpa error. |
| **Submission** | **PASS** | `ManuscriptSubmission.STATUS_CHOICES` murni editorial (`DRAFT`, `SUBMITTED`, `ASSIGNED`, `IN_REVIEW`, `REVISION_REQUIRED`, `RESUBMITTED`, `RECOMMENDED_ACCEPTED`, `REJECTED`, `WITHDRAWN`); tidak ada status produksi/publish/katalog pada Submission. |
| **Production** | **PASS** | Siklus `NOT_STARTED → IN_PRODUCTION → READY_TO_PUBLISH` terisolasi pada `Publication` + layanan `create_book_from_submission()` dan `transition_publication_status()`. |
| **Publication** | **PASS** | Validasi kelengkapan (`validate_completeness_for_release`: cover, ISBN/E-ISBN, penulis, kategori, tahun, halaman, format/ukuran, kertas) wajib lolos sebelum `READY_TO_PUBLISH` / `PUBLISHED`. |
| **Catalog** | **PASS** | `CatalogListing` terpisah dari `Publication.PUBLISHED` (`PUBLISHED + NOT LISTED`, `PUBLISHED + HIDDEN`, `PUBLISHED + DISPLAYED`), mendukung harga cetak/e-book, `featured`, `display_order`, dan saluran penjualan extensible (`SalesChannel`, `CatalogListingChannel`). |
| **Authentication** | **PASS** | Signup, login, logout, verifikasi email, dan redirect (`302`) rute privat ke `auth:login` terverifikasi normal (`apps.accounts.tests` & `tests_regression_qa.py`). |
| **Authorization** | **PASS** | RBAC & object ownership ditegakkan server-side: Author/Editor ditolak `403` untuk action Publisher/produksi/katalog; Editor terisolasi pada penugasannya; Publisher ditolak `403` pada endpoint sensitif Admin. |
| **Public Website** | **PASS** | `apps/public/services.py` hanya menayangkan buku dengan `Publication.production_status == 'PUBLISHED'` **dan** `CatalogListing.is_visible == True`; naskah draft/review, buku produksi, dan `PUBLISHED + HIDDEN` mengembalikan `404` pada detail & tidak tampil di katalog (empty state tampil bersih). |
| **Dashboard** | **PASS** | Publisher melihat pipeline 5 tahap (`Submission → Editorial → Production → Publication → Catalog`) & 4 badge status terpisah; Editor berfokus pada naskah tugas, versi, review, decision, dan revisi tanpa fungsi produksi/katalog; Author berfokus pada submission, versi, status, revisi, komunikasi, dan riwayat. |
| **Regression** | **PASS** | `.\.venv\Scripts\python.exe manage.py check` nol issue; seluruh suite `.\.venv\Scripts\python.exe manage.py test` lulus **`Ran 86 tests in 147.284s — OK`** (0 failure, 0 error, 0 skipped); kueri daftar/detail bebas N+1 (delta 0 antara N=1 dan N=7). |
| **Security** | **PASS** | `CsrfViewMiddleware` aktif penuh, penyimpanan berkas naskah privat di luar `MEDIA_ROOT` (`PrivateManuscriptStorage` + magic-bytes validator `PDF`/`DOC`/`DOCX`), privasi `internal_note` terjaga dari Author (`show_internal_notes=False`), seluruh POST/URL langsung dilindungi permission check server-side. |

---

## Dokumentasi Arsitektur Final

1. [overview.md](file:///C:/laragon/www/iwira/docs/architecture/overview.md)
2. [workflow.md](file:///C:/laragon/www/iwira/docs/architecture/workflow.md)
3. [database.md](file:///C:/laragon/www/iwira/docs/architecture/database.md)
4. [permissions.md](file:///C:/laragon/www/iwira/docs/architecture/permissions.md)

**Kesimpulan:** Seluruh critical requirement **Phase 01–08** terpenuhi tanpa temuan regresi atau pelanggaran arsitektur.

**`FINAL QA APPROVED`**
