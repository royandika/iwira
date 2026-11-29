# PHASE 05 — INTEGRATE END-TO-END PUBLISHING WORKFLOW

Lanjutkan project:

`C:\laragon\www\iwira`

Integrasikan seluruh hasil Phase 02–04.

## WORKFLOW FINAL

Implementasikan workflow:

AUTHOR
→ SUBMISSION
→ EDITORIAL REVIEW
→ RECOMMENDED ACCEPTED
→ BOOK
→ PRODUCTION
→ READY TO PUBLISH
→ PUBLISHED
→ CATALOG

## AUTHOR

Author harus dapat:

- membuat submission,
- menyimpan draft,
- upload manuscript,
- submit,
- melihat status,
- melihat editor,
- melihat review yang boleh dilihat author,
- melakukan revisi,
- upload version baru,
- resubmit,
- melihat history yang relevan.

## PUBLISHER

Publisher harus dapat:

- melihat seluruh submission,
- assign editor,
- memonitor editorial progress,
- melihat submission accepted,
- membuat Book,
- memulai Production,
- melengkapi metadata publication,
- validasi readiness,
- publish,
- menambahkan publication ke catalog,
- mengatur harga,
- mengatur marketplace,
- mengatur visibility,
- mengatur featured/display order.

## EDITOR

Editor harus dapat:

- melihat assignment,
- menerima assignment,
- melihat manuscript version,
- melakukan review,
- meminta revision,
- memberi recommendation accepted,
- reject,
- memberikan notes.

## DASHBOARD

Dashboard masing-masing role harus menunjukkan workflow yang relevan.

Jangan menampilkan seluruh data kepada seluruh role.

## UI STATUS

Pisahkan status pada interface menjadi:

Editorial Status
Production Status
Publication Status
Catalog Status

Jangan membuat satu badge status yang menggabungkan semuanya.

## ACTION

Action harus bergantung pada status.

Contoh:

Jika:

`SUBMITTED`

Publisher dapat:

`Assign Editor`

Jika:

`ASSIGNED`

Editor dapat:

`Start Review`

Jika:

`REVISION_REQUIRED`

Author dapat:

`Submit Revision`

Jika:

`RECOMMENDED_ACCEPTED`

Publisher dapat:

`Create Production`

Jika:

`READY_TO_PUBLISH`

Publisher dapat:

`Publish`

Jika:

`PUBLISHED`

Publisher dapat:

`Add to Catalog`

## PERMISSION

Implementasikan server-side permission.

Jangan hanya menyembunyikan tombol di frontend.

User yang tidak memiliki permission harus ditolak meskipun mengakses URL/action secara langsung.

## TEST

Buat end-to-end test untuk workflow utama.

Minimal:

Author submit
→ Publisher assign
→ Editor review
→ Editor recommend accepted
→ Publisher create Book
→ Production
→ Publish
→ Add Catalog
→ Public website displays book

Lakukan self-QA.

Status:

`PHASE 05 COMPLETE — READY FOR PHASE 06`
