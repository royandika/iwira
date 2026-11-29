# PHASE 04 — IMPLEMENT CATALOG LISTING

Lanjutkan project:

`C:\laragon\www\iwira`

Gunakan hasil Phase 03.

## TUJUAN

Pisahkan status buku `PUBLISHED` dari keputusan apakah buku ditampilkan pada katalog website publik.

Buku yang sudah published tidak otomatis harus tampil di katalog.

## MODEL

Implementasikan konsep:

`CatalogListing`

yang berhubungan dengan `Publication`.

Minimal pertimbangkan:

- publication
- is_visible
- display_order
- price
- ebook_price
- featured
- catalog_description
- created_at
- updated_at

Gunakan field existing yang masih relevan.

## ATURAN UTAMA

Publication:

`PUBLISHED`

tidak berarti:

`CatalogListing.is_visible = TRUE`

Publisher harus secara eksplisit menentukan apakah buku ditampilkan pada katalog.

Contoh:

`PUBLISHED + HIDDEN`

atau:

`PUBLISHED + DISPLAYED`

## CATALOG WORKFLOW

Publisher:

1. melihat buku published,
2. memilih "Tambahkan ke Katalog",
3. menentukan harga,
4. menentukan link pembelian,
5. menentukan featured/display order,
6. mengaktifkan visibility.

Website publik hanya menampilkan buku yang memenuhi:

`Publication.status = PUBLISHED`

dan:

`CatalogListing.is_visible = TRUE`

## SALES CHANNEL

Jangan mengunci database hanya pada:

- Shopee
- Tokopedia

Gunakan struktur yang extensible.

Jika sesuai dengan project:

`SalesChannel`

dan:

`CatalogListingChannel`

Konsep:

CatalogListing
→ SalesChannel
→ URL

Sehingga channel dapat ditambahkan tanpa mengubah struktur database.

Contoh:

- Shopee
- Tokopedia
- Website
- Google Play Books
- marketplace lain

## ADMIN/PUBLISHER UI

Buat interface untuk:

- melihat published books,
- menambahkan ke catalog,
- mengubah harga,
- mengatur link,
- mengatur visibility,
- mengatur featured,
- mengatur display order.

## VALIDATION

CatalogListing hanya boleh dibuat untuk Publication yang sudah `PUBLISHED`.

Jangan izinkan buku production/incomplete masuk katalog publik.

## PUBLIC WEBSITE

Sesuaikan query website publik agar tidak lagi mengambil semua Book secara sembarangan.

Gunakan:

Published Publication
+
Visible CatalogListing

## TEST

Buat test:

- unpublished book tidak tampil,
- published but hidden tidak tampil,
- published + visible tampil,
- harga tampil benar,
- link marketplace benar,
- display order benar.

## DOKUMENTASI

Buat:

`docs/architecture-audit/catalog-architecture.md`

Jelaskan:

Publication ≠ CatalogListing

dan workflow:

`PUBLISHED → ADD TO CATALOG → DISPLAYED`

Lakukan self-QA.

Status:

`PHASE 04 COMPLETE — READY FOR PHASE 05`
