# PHASE 07 — UPDATE UI TO MATCH FINAL ARCHITECTURE

Lanjutkan project:

`C:\laragon\www\iwira`

Gunakan arsitektur database dan workflow final dari Phase 02–06.

## TUJUAN

Sesuaikan seluruh UI dengan workflow baru tanpa mengubah source template referensi.

## REFERENSI DESAIN

Public website:

`C:\laragon\www\iwiramediasolusi.web.id`

Dashboard/authentication:

`C:\laragon\www\django\tailadmin-template`

Kedua folder tersebut READ-ONLY.

Jangan memodifikasi source asli.

## PUBLIC WEBSITE

Pastikan:

- katalog hanya menampilkan published + visible catalog listing,
- harga berasal dari CatalogListing,
- marketplace URL berasal dari CatalogListingChannel,
- detail buku mengambil data Book + Publication,
- metadata publik tidak berasal dari Submission secara langsung.

## PUBLISHER DASHBOARD

Tampilkan workflow:

Submission
→ Editorial
→ Production
→ Publication
→ Catalog

Sediakan action sesuai permission dan status.

## EDITOR DASHBOARD

Fokus pada:

- assigned submissions,
- manuscript versions,
- review,
- decision,
- revision.

Jangan tampilkan fungsi production/catalog yang tidak diperlukan.

## AUTHOR DASHBOARD

Fokus pada:

- submissions,
- manuscript versions,
- status,
- revision,
- communication,
- history.

## PUBLICATION UI

Buat form production yang jelas untuk:

- ISBN,
- e-ISBN,
- publication year,
- publication date,
- pages,
- size,
- format,
- paper,
- cover,
- metadata.

## CATALOG UI

Buat UI terpisah untuk:

- visibility,
- price,
- ebook price,
- purchase links,
- featured,
- display order.

## STATUS VISUALIZATION

Gunakan status terpisah:

Editorial
Production
Publication
Catalog

Jangan menyatukan semuanya menjadi satu status.

## QA VISUAL

Periksa:

- desktop,
- tablet,
- mobile,
- dark mode jika tersedia,
- form validation,
- empty state,
- loading state,
- error state,
- success state.

Pastikan desain tetap konsisten dengan template sumber.

Lakukan self-QA.

Status:

`PHASE 07 COMPLETE — READY FOR FINAL QA`
