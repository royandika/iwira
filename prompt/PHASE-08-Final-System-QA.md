# PHASE 08 — FINAL SYSTEM QA & ARCHITECTURE VALIDATION

Lakukan final QA terhadap project:

`C:\laragon\www\iwira`

## TUJUAN

Pastikan sistem penerbitan sudah memiliki pemisahan lifecycle yang benar:

`Submission`
→ `Book`
→ `Publication`
→ `CatalogListing`

## VALIDASI ARSITEKTUR

Pastikan:

- Submission hanya menangani editorial.
- Book menangani bibliographic identity.
- Publication menangani production/publication.
- CatalogListing menangani public catalog.
- SalesChannel menangani channel penjualan.
- User role dan permission berjalan benar.

## VALIDASI STATUS

Pastikan tidak ada status yang salah domain.

Submission tidak boleh memiliki:

- IN_PRODUCTION
- PUBLISHED
- CATALOG

Publication tidak boleh digunakan untuk menentukan visibility katalog.

CatalogListing tidak boleh digunakan untuk menentukan apakah buku sudah published.

## VALIDASI WORKFLOW

Uji workflow lengkap:

Author
→ Draft
→ Submit
→ Assign Editor
→ Review
→ Revision
→ Resubmit
→ Recommended Accepted
→ Create Book
→ Production
→ Ready to Publish
→ Published
→ Add Catalog
→ Visible on Public Website

## VALIDASI DATA

Pastikan tidak ada:

- duplicate ISBN,
- orphan Book,
- orphan Publication,
- orphan CatalogListing,
- invalid foreign key,
- broken submission relation,
- invalid status transition.

## VALIDASI SECURITY

Uji:

- authentication,
- authorization,
- CSRF,
- object-level permission,
- direct URL access,
- unauthorized POST,
- unauthorized status transition,
- file upload security.

## VALIDASI PUBLIC WEBSITE

Pastikan hanya data yang memang layak dipublikasikan yang muncul.

Submission draft/review harus tidak pernah muncul pada public website.

Publication yang belum published harus tidak muncul.

Published publication yang tidak memiliki visible CatalogListing harus tidak muncul pada katalog utama.

## VALIDASI KODE

Periksa:

- unused model,
- unused field,
- obsolete status,
- dead code,
- duplicate logic,
- unnecessary query,
- N+1 query,
- inconsistent naming.

Jangan melakukan refactor tambahan yang tidak diperlukan hanya demi "merapikan".

## DOKUMENTASI

Update dokumentasi arsitektur agar mencerminkan kondisi final.

Minimal:

`docs/architecture/overview.md`

`docs/architecture/workflow.md`

`docs/architecture/database.md`

`docs/architecture/permissions.md`

## FINAL REPORT

Buat laporan:

`docs/architecture/final-qa.md`

dengan:

- Architecture: PASS/FAIL
- Database: PASS/FAIL
- Migration: PASS/FAIL
- Submission: PASS/FAIL
- Production: PASS/FAIL
- Publication: PASS/FAIL
- Catalog: PASS/FAIL
- Authentication: PASS/FAIL
- Authorization: PASS/FAIL
- Public Website: PASS/FAIL
- Dashboard: PASS/FAIL
- Regression: PASS/FAIL
- Security: PASS/FAIL

Jika terdapat critical issue, jangan menyatakan project selesai.

Jika seluruh critical requirement terpenuhi, nyatakan:

`FINAL QA APPROVED`
