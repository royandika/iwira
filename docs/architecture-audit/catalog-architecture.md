# Arsitektur Katalog Publik & Kurasi Etalase (Phase 04)

Dokumen ini menjelaskan pemisahan tegas antara domain publikasi (`Publication`) dan domain etalase komersial website (`CatalogListing`), beserta struktur saluran penjualan extensible (`SalesChannel` dan `CatalogListingChannel`).

---

## 1. Prinsip Utama: `Publication ≠ CatalogListing`

Status produksi/terbit pada `Publication` **tidak sama** dengan keputusan penayangan komersial pada website publik:

- **`Publication` (`catalog_publication`)**: Menyatakan kesiapan legal, ISBN/E-ISBN, spesifikasi fisik, dan status rilis penerbitan (`NOT_STARTED`, `IN_PRODUCTION`, `READY_TO_PUBLISH`, `PUBLISHED`, `ARCHIVED`).
- **`CatalogListing` (`catalog_listing`)**: Menyatakan keputusan kuratorial & komersial penerbit untuk menayangkan publikasi yang telah `PUBLISHED` di etalase publik (`is_visible`, `featured`, `display_order`, `price`, `ebook_price`, `catalog_description`).

Akibatnya:
- `Publication.production_status == PUBLISHED` **tidak otomatis** membuat atau mengaktifkan `CatalogListing.is_visible = True`.
- Kombinasi status yang valid untuk buku terbit:
  - `PUBLISHED + NOT IN CATALOG` (belum ditambahkan ke katalog -> tidak tampil di website).
  - `PUBLISHED + HIDDEN` (`CatalogListing.is_visible = False` -> sudah disiapkan datanya di dashboard, tetap tersembunyi di website).
  - `PUBLISHED + DISPLAYED` (`CatalogListing.is_visible = True` -> tampil di halaman katalog, beranda, dan halaman detail buku).

---

## 2. Alur Kerja Katalog (`PUBLISHED → ADD TO CATALOG → DISPLAYED`)

```text
Publication (production_status = PUBLISHED)
   │  (Tidak otomatis tampil di katalog publik)
   ▼  Publisher klik "Tambahkan ke Katalog" (add_publication_to_catalog)
CatalogListing (is_visible = False / HIDDEN)
   │  Publisher mengatur:
   │   - Harga cetak (price) & e-book (ebook_price)
   │   - Deskripsi katalog (catalog_description)
   │   - Tautan saluran pembelian (CatalogListingChannel → SalesChannel)
   │   - Penanda unggulan (featured) & urutan tampil (display_order)
   ▼  Publisher mengaktifkan is_visible = True
CatalogListing (is_visible = True / DISPLAYED)
   └─► Tampil di website publik (public:books, public:home, public:book_detail)
```

---

## 3. Struktur Model & Saluran Penjualan Extensible

### A. `CatalogListing` (`catalog_listing`)
Berelasi `OneToOneField` ke `Publication` (`related_name='catalog_listing'`):
- Kontrol tayangan: `is_visible` (default `False`), `featured` (default `False`), `display_order` (default `0`).
- Data komersial & kurasi: `price`, `ebook_price`, `catalog_description`, `pages_full`, `paper`, `format_note`, `meta_description`, `author_role`, `author_bio`, `author_slug`, `highlights`, `chapters`, `created_at`, `updated_at`.
- Validasi domain:
  - `CatalogListing` **hanya boleh dibuat** untuk `Publication` dengan `production_status == PUBLISHED`.
  - Buku yang masih berstatus produksi/belum siap terbit ditolak oleh `CatalogListing.clean()` dan `add_publication_to_catalog()`.
  - Jika `Publication` diubah ke `ARCHIVED`, `CatalogListing.is_visible` otomatis dinonaktifkan (`False`) sehingga tidak tampil lagi di website publik.

### B. `SalesChannel` (`catalog_saleschannel`) & `CatalogListingChannel` (`catalog_listingchannel`)
Agar sistem tidak terkunci pada kolom statis (seperti `shopee_url` atau `tokopedia_url` saja), tautan pembelian menggunakan struktur many-to-one extensible:

```text
CatalogListing ──< CatalogListingChannel (url, label, is_active, display_order) >── SalesChannel (code, name)
```

- Saluran bawaan yang otomatis di-seed: `Shopee` (`shopee`), `Tokopedia` (`tokopedia`), `Website` (`website`), `Google Play Books` (`google_play_books`).
- Penerbit dapat menambah saluran baru (misal marketplace lain atau kanal distribusi khusus) langsung melalui menu **Dashboard → Catalog → Sales Channels** atau Django Admin tanpa migrasi skema tabel baru.

---

## 4. Aturan Query Website Publik (`apps/public/services.py`)

Halaman publik (`public:books`, `public:home`, `public:book_detail`) hanya menayangkan buku yang memenuhi kedua syarat berikut secara bersamaan:

1. `Publication.production_status == Publication.STATUS_PUBLISHED`
2. `CatalogListing.is_visible == True`

Urutan tampilan pada halaman katalog mengikuti `('display_order', '-featured', '-created_at')`, sedangkan bagian buku unggulan pada beranda memprioritaskan `('-featured', 'display_order', '-created_at')`.
