# Alur Workflow Penerbitan End-to-End (`Workflow`)

## 1. Alur Lintas Domain

```text
AUTHOR
  └─► Draft ─► Submit (`SUBMITTED`)
                 │
                 ▼ Publisher: Assign Editor (`ASSIGNED`)
               EDITOR
                 ├─► Decline ─► kembali ke `SUBMITTED`
                 └─► Accept / Start Review (`IN_REVIEW`)
                       ├─► Minor/Major Revision (`REVISION_REQUIRED`) ─► Author upload versi baru (`RESUBMITTED`) ─► `IN_REVIEW`
                       ├─► Reject (`REJECTED`, final editorial)
                       └─► Recommend Accepted (`RECOMMENDED_ACCEPTED`, final editorial)
                             │
                             ▼ Publisher: Create Production (`create_book_from_submission`)
                           BOOK + BOOK AUTHOR + PUBLICATION (`NOT_STARTED` / `IN_PRODUCTION`)
                             │
                             ▼ Publisher: Lengkapi cover, ISBN/E-ISBN, halaman, format, kertas, tahun terbit
                           READY TO PUBLISH (`READY_TO_PUBLISH`) — validasi `validate_completeness_for_release()`
                             │
                             ▼ Publisher: Publish
                           PUBLISHED (`PUBLISHED`) — masih Hidden (`PUBLISHED + NOT LISTED`)
                             │
                             ▼ Publisher: Add to Catalog (`CatalogListing.is_visible = False`)
                           CATALOG LISTING (`PUBLISHED + HIDDEN`)
                             │
                             ▼ Publisher: Atur harga, SalesChannel URL, featured, display_order, & aktifkan visibility
                           DISPLAYED ON PUBLIC WEBSITE (`PUBLISHED + DISPLAYED`)
```

---

## 2. State Machine & Aturan Pemisahan Status

### A. Editorial Status (`ManuscriptSubmission.current_status`)
Nilai yang valid **hanya**: `DRAFT`, `SUBMITTED`, `ASSIGNED`, `IN_REVIEW`, `REVISION_REQUIRED`, `RESUBMITTED`, `RECOMMENDED_ACCEPTED`, `REJECTED`, `WITHDRAWN`.
- Status `ManuscriptSubmission` **tidak pernah** menggunakan `IN_PRODUCTION`, `PUBLISHED`, atau `CATALOG`.
- Setelah mencapai `RECOMMENDED_ACCEPTED`, status submission bertahan tetap `RECOMMENDED_ACCEPTED` meskipun buku telah diproduksi dan terbit.

### B. Production & Publication Status (`Publication.production_status`)
Transisi diizinkan oleh `PUBLICATION_ALLOWED_TRANSITIONS`:
- `NOT_STARTED` → `IN_PRODUCTION`
- `IN_PRODUCTION` → `READY_TO_PUBLISH`
- `READY_TO_PUBLISH` → `IN_PRODUCTION` | `PUBLISHED`
- `PUBLISHED` → `ARCHIVED`
- `ARCHIVED` → `PUBLISHED`

Transisi ke `READY_TO_PUBLISH` dan `PUBLISHED` wajib lolos `Publication.validate_completeness_for_release()`.

### C. Catalog Visibility (`CatalogListing.is_visible`)
- Terpisah dari `Publication.production_status == PUBLISHED`.
- `PUBLISHED` tidak otomatis membuat `CatalogListing` ataupun mengubah `is_visible = True`.
- Website publik (`apps/public/services.py`) **hanya** menayangkan record yang memenuhi `Publication.production_status == 'PUBLISHED'` **dan** `CatalogListing.is_visible == True`.
- Jika `Publication` berubah ke `ARCHIVED`, `CatalogListing.is_visible` otomatis dinonaktifkan menjadi `False`.
