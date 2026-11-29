# PHASE 03 — REFACTOR BOOK & PUBLICATION DOMAIN

Lanjutkan project:

`C:\laragon\www\iwira`

Gunakan hasil audit Phase 01 dan Phase 02.

## TUJUAN

Pisahkan secara tegas:

1. Book / bibliographic identity.
2. Publication / publishing-production data.
3. Catalog / commercial display.

Jangan mencampurkan ketiganya.

## MODEL BOOK

Pertahankan `Book` sebagai master data buku/bibliografi.

Book minimal menangani:

- title
- subtitle
- slug
- description
- category
- cover
- created_at
- updated_at

Tambahkan hubungan ke submission sumber:

`source_submission`

yang menghubungkan Book dengan ManuscriptSubmission yang menghasilkan buku tersebut.

Pastikan hubungan ini tidak merusak existing data.

## AUTHOR

Jangan menjadikan string `author` sebagai satu-satunya representasi author.

Gunakan relasi author yang dapat mendukung:

- satu buku dengan banyak author,
- urutan author,
- role author.

Jika arsitektur existing memungkinkan, buat model penghubung seperti:

`BookAuthor`

dengan konsep:

- book
- author/user
- role
- display_order

Jangan menduplikasi profil author pada setiap publication.

## PUBLICATION

Buat/refactor model `Publication` sebagai representasi data penerbitan.

Minimal pertimbangkan:

- book
- isbn
- e_isbn
- publication_year
- publication_date
- pages
- width
- height
- format
- paper
- cover/final cover jika diperlukan
- production_status
- published_at
- created_at
- updated_at

Gunakan field yang benar-benar diperlukan berdasarkan model existing.

## STATUS PUBLICATION

Gunakan lifecycle:

`NOT_STARTED`
→ `IN_PRODUCTION`
→ `READY_TO_PUBLISH`
→ `PUBLISHED`
→ `ARCHIVED`

Jangan menggunakan status Submission untuk lifecycle ini.

## VALIDATION

`READY_TO_PUBLISH` hanya boleh dicapai jika data mandatory untuk publication sudah lengkap.

Minimal validasi:

- title,
- author,
- category,
- cover,
- ISBN atau kondisi ISBN yang sah,
- publication year,
- pages,
- format/size,
- final publication data.

Jika terdapat aturan bisnis lain dari project existing, pertahankan selama tidak bertentangan dengan arsitektur baru.

`PUBLISHED` tidak boleh dilakukan jika mandatory data belum lengkap.

## HUBUNGAN DENGAN SUBMISSION

Ketika Submission mencapai:

`RECOMMENDED_ACCEPTED`

Publisher dapat melakukan action:

`Create Book / Start Production`

Jangan otomatis menganggap submission sebagai published book.

Workflow:

`Submission`
→ `RECOMMENDED_ACCEPTED`
→ `Book`
→ `Publication`
→ `PUBLISHED`

## PUBLISHEDBOOK

Evaluasi model `PublishedBook` existing.

Jangan mempertahankan model tersebut hanya karena sudah ada.

Jika fungsi `PublishedBook` dapat digantikan secara lebih bersih oleh:

`Book`
+
`Publication`
+
`CatalogListing`

maka refactor model tersebut secara aman.

Jangan menghapus data tanpa migration strategy.

Jika model existing belum memiliki data, gunakan kesempatan ini untuk melakukan desain yang lebih bersih sebelum digunakan production.

## MIGRATION

Buat migration yang aman.

Jangan:

- reset database,
- drop database,
- menghapus data existing,
- menggunakan fake migration tanpa alasan.

Pastikan existing submission tetap valid.

## TEST

Tambahkan test:

- accepted submission dapat menjadi Book,
- Book dapat memiliki Publication,
- Publication dapat masuk production,
- publication tidak dapat published jika incomplete,
- publication dapat published jika lengkap,
- submission tidak berubah menjadi published.

## DOKUMENTASI

Buat:

`docs/architecture-audit/book-publication-domain.md`

Jelaskan:

Submission
→ Book
→ Publication

serta field dan tanggung jawab masing-masing.

Lakukan self-QA.

Status:

`PHASE 03 COMPLETE — READY FOR PHASE 04`
