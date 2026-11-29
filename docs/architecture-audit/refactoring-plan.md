# Architecture Refactoring Plan (Phase 02 – Phase 08)

Rencana perubahan bertahap ini disusun berdasarkan hasil audit pada [`current-state.md`](file:///C:/laragon/www/iwira/docs/architecture-audit/current-state.md) dengan prinsip **mempertahankan fitur yang sudah stabil** dan **memisahkan 4 lifecycle secara tegas**: Editorial, Production, Publication, dan Catalog/Display.

---

## Target Arsitektur Konseptual

```text
AUTHOR
  → ManuscriptSubmission (Editorial Lifecycle: DRAFT → ... → RECOMMENDED_ACCEPTED → ACCEPTED / REJECTED)
      → Book (Master Bibliographic Identity + cover tunggal + FK opsional ke submission)
          → Publication (Production & Publication Lifecycle: DRAFT / IN_PRODUCTION → READY_TO_PUBLISH → PUBLISHED → ARCHIVED)
              → CatalogListing (Public Display Control: is_visible, is_featured, display_order, price, ebook_price, metadata katalog)
                  → SalesChannel (Marketplace / Purchase Links: Shopee, Tokopedia, Google Play Books, WhatsApp, dll.)
```

Aturan batas domain:
- `ManuscriptSubmission` **tidak** lagi menyimpan status produksi/publikasi buku (`IN_PRODUCTION`, `PUBLISHED`).
- `Book` **hanya** menyimpan identitas bibliografi inti dan gambar sampul tunggal (`Book.cover`).
- `Publication` menangani tahapan pracetak/produksi, ISBN/E-ISBN, spesifikasi fisik, tahun/tanggal terbit, dan status terbit.
- `CatalogListing` mengontrol apakah sebuah `Publication` yang sudah `PUBLISHED` ditampilkan ke website publik (`is_visible`), beserta harga jual dan konten tampilan katalog.
- `SalesChannel` menampung link channel penjualan secara terstruktur (tidak terpaku pada kolom statis).

---

## Rencana Bertahap

### Phase 02 — Refactor Submission Workflow (`apps/submission`)
- **Tujuan**: Menjadikan modul submission murni mengurus *Editorial Lifecycle*.
- **Langkah**:
  1. Pertahankan model `ManuscriptSubmission`, `ManuscriptVersion`, `EditorAssignment`, `EditorialReview`, dan `SubmissionHistory`.
  2. Tambahkan status rekomendasi editor pada `ManuscriptSubmission`: `RECOMMENDED_ACCEPTED` (dan opsi `RECOMMENDED_REJECTED` atau penanda rekomendasi yang jelas sebelum keputusan final Publisher).
  3. Perbarui `submit_editor_review` di `apps/submission/workflow.py`: saat Editor memberi rekomendasi `ACCEPT`, transisikan status submission ke `RECOMMENDED_ACCEPTED` (selaras dengan data `IWR-2026-0001` yang sudah memiliki `EditorialReview(decision='ACCEPT')`).
  4. Keluarkan/hentikan pemakaian `STATUS_IN_PRODUCTION` dan `STATUS_PUBLISHED` dari transisi editorial baru pada `FinalEditorialDecisionForm` & `make_final_editorial_decision` (dengan tetap menjaga migrasi data historis yang aman).
  5. Pastikan `EditorialReview`, `ManuscriptVersion`, `EditorAssignment`, `SubmissionHistory`, dan `communication` tetap berfungsi penuh.

### Phase 03 — Refactor Book & Publication Domain (`apps/catalog`)
- **Tujuan**: Memisahkan identitas bibliografi (`Book`) dari data produksi & legalitas publikasi (`Publication`).
- **Langkah**:
  1. Rapikan `Book` agar berfokus pada identitas bibliografi: `title`, `subtitle`, `slug`, `author`, `author_user`, `category`, `description`, `cover` (tetap satu-satunya sumber gambar sampul), serta relasi opsional `submission` (`OneToOneField` atau `ForeignKey` ke `submission.ManuscriptSubmission` untuk buku yang lahir dari naskah Author).
  2. Buat model **`Publication`** berelasi ke `Book` yang menampung Production & Publication Lifecycle:
     - `status`: `DRAFT` / `IN_PRODUCTION` → `READY_TO_PUBLISH` → `PUBLISHED` → `ARCHIVED`.
     - Legalitas & fisik cetak: `isbn`, `e_isbn`, `edition`, `publication_year`, `pages`, `pages_full`, `format`, `paper`, `production_notes`, `ready_at`, `published_at`.
  3. Buat migrasi skema & migrasi data (`RunPython`) non-destruktif agar data `Book` yang ada di environment apa pun berpindah mulus ke pasangan `Book` + `Publication`.

### Phase 04 — Implement Catalog Listing & Sales Channels (`apps/catalog`, `apps/public`)
- **Tujuan**: Memisahkan keputusan publikasi (`Publication.status == PUBLISHED`) dari visibilitas etalase publik (`CatalogListing`) dan link penjualan (`SalesChannel`).
- **Langkah**:
  1. Ganti/evolusikan `PublishedBook` menjadi model **`CatalogListing`** yang berelasi ke `Publication`:
     - Kontrol tayang: `is_visible` (default terkontrol, hanya `Publication` berstatus `PUBLISHED` yang boleh tampil), `is_featured`, `display_order`.
     - Data komersial & tampilan detail: `price`, `ebook_price`, `format_note`, `meta_description`, `author_slug`, `author_role`, `author_bio`, `highlights`, `chapters`.
  2. Buat model **`SalesChannel`** berelasi ke `CatalogListing` (atau `Publication`) untuk menyimpan channel penjualan (`Shopee`, `Tokopedia`, `Google Play Books`, `Marketplace Lainnya`, URL, `is_active`, urutan).
  3. Perbarui `apps/public/services.py` (`_using_db_catalog`, `get_catalog_context`, `get_book_detail_context`, `get_missing_model_dependencies`) untuk membaca `CatalogListing` yang `is_visible=True` dan `publication__status='PUBLISHED'`, serta tetap mengambil gambar dari `publication.book.cover`.
  4. Pertahankan mekanisme fallback ke `apps/public/data.py` apabila belum ada listing aktif di database.

### Phase 05 — Integrate End-to-End Publishing Workflow (`apps/submission`, `apps/catalog`, `apps/dashboard`, `apps/communication`)
- **Tujuan**: Menyambungkan seluruh alur `Author → Submission → Editorial Review → Recommended Accepted → Accepted → Book & Publication → Published → CatalogListing → Public Catalog`.
- **Langkah**:
  1. Sediakan aksi/service di sisi Publisher untuk membuat/mengkonversi `ManuscriptSubmission` berstatus `ACCEPTED` menjadi entitas `Book` + `Publication` (`IN_PRODUCTION`), tanpa menduplikasi data secara liar.
  2. Kelola transisi `Publication` (`IN_PRODUCTION` → `READY_TO_PUBLISH` → `PUBLISHED`) dan validasi ISBN sebelum `PUBLISHED`.
  3. Kelola penerbitan `CatalogListing` dan `SalesChannel` dari `Publication` yang sudah `PUBLISHED`.
  4. Integrasikan notifikasi & activity log untuk perpindahan antar fase.

### Phase 06 — Data Migration & Regression QA
- **Tujuan**: Menjamin integritas database dan kelangsungan data eksisting tanpa regresi.
- **Langkah**:
  1. Verifikasi kondisi `IWR-2026-0001` (yang saat ini `UNDER_REVIEW` dengan `EditorialReview(decision='ACCEPT')`) agar selaras ke status `RECOMMENDED_ACCEPTED` dan dapat dilanjutkan ke `ACCEPTED` → `Book` → `Publication` → `CatalogListing`.
  2. Audit foreign key, unique constraint, nullable fields, tidak adanya orphan records, dan konsistensi migrasi (`makemigrations --check --dry-run`).
  3. Jalankan full regression tests untuk `accounts`, `submission`, `catalog`, `communication`, `dashboard`, `public`, dan `core`.

### Phase 07 — Update UI to Match Final Architecture (`templates/dashboard`, `templates/public`, `apps/dashboard`)
- **Tujuan**: Menyelaraskan tampilan dashboard (Books, Submissions, Production/Publication, Catalog Listing, Sales Channels) dan website publik dengan model final.
- **Langkah**:
  1. Perbarui form, views, sidebar menu, dan DataTables server-side di `apps/dashboard/` agar mencerminkan pemisahan Editorial (`Submissions`), Bibliografi (`Books`), Produksi/Publikasi (`Publications`), dan Etalase (`Catalog Listings` + `Sales Channels`).
  2. Perbarui `templates/public/pages/catalog.html` dan `book_detail.html` untuk merender link penjualan dinamis dari `SalesChannel` dan daftar buku dari `CatalogListing`.
  3. Pertahankan desain TailAdmin & Public theme serta larangan modifikasi source referensi template asli.

### Phase 08 — Final System QA & Architecture Validation
- **Tujuan**: Validasi akhir seluruh arsitektur, RBAC, lifecycle boundaries, keamanan storage privat, dan pengujian end-to-end penuh (`python manage.py check`, `makemigrations --check --dry-run`, `python manage.py test`).
