# PHASE 02 — REFACTOR SUBMISSION WORKFLOW

Gunakan hasil audit:

`docs/architecture-audit/current-state.md`

dan:

`docs/architecture-audit/refactoring-plan.md`

## TUJUAN

Refactor modul Submission agar secara jelas menangani proses editorial naskah dari Author sampai rekomendasi Editor.

Jangan mencampurkan proses editorial dengan proses production, publication, atau catalog.

## PERTAHANKAN

Pertahankan konsep dan fungsi model yang sudah ada:

- ManuscriptSubmission
- ManuscriptVersion
- EditorAssignment
- EditorialReview
- SubmissionHistory

Jangan membuat ulang modul submission dari nol jika implementasi yang ada masih dapat digunakan.

## WORKFLOW

Gunakan lifecycle:

`DRAFT`
→ `SUBMITTED`
→ `ASSIGNED`
→ `IN_REVIEW`
→ `REVISION_REQUIRED`
→ `RESUBMITTED`
→ `IN_REVIEW`
→ `RECOMMENDED_ACCEPTED`

Cabang:

`SUBMITTED / IN_REVIEW`
→ `REJECTED`

Dan:

`DRAFT / SUBMITTED`
→ `WITHDRAWN`

Tidak semua transition harus tersedia untuk semua role.

## ATURAN ROLE

Author:

- membuat draft,
- mengisi data submission,
- upload manuscript,
- submit,
- melihat status,
- melakukan revisi jika diminta,
- resubmit,
- withdraw jika diperbolehkan,
- berkomunikasi melalui mekanisme yang tersedia.

Editor:

- menerima assignment,
- melihat manuscript,
- melihat version,
- melakukan review,
- memberikan review note,
- meminta revisi,
- memberikan rekomendasi diterima,
- menolak submission.

Publisher:

- melihat submission,
- menunjuk editor,
- memonitor proses,
- melihat hasil editorial.

Admin:

- memiliki akses administratif sesuai permission yang sudah ditetapkan.

## PENTING

`ManuscriptSubmission.current_status` hanya digunakan untuk lifecycle editorial.

Jangan masukkan:

- IN_PRODUCTION
- PUBLISHED
- CATALOG

ke dalam status Submission.

Jika status lama menggunakan nilai yang berbeda, buat migration/refactoring yang aman.

Jangan menghapus data submission existing.

Pastikan data aktual seperti submission `IWR-2026-0001` tetap dapat dibaca setelah migration.

## SUBMISSION HISTORY

Pastikan setiap perubahan status menghasilkan SubmissionHistory.

History minimal mencatat:

- old_status
- new_status
- changed_by
- notes
- created_at

Jangan menghilangkan audit trail.

## MANUSCRIPT VERSION

Pertahankan versioning manuscript.

Setiap upload revisi harus menghasilkan version baru.

Jangan overwrite version lama.

## OUTPUT

Implementasikan perubahan pada:

- models
- migrations
- forms
- views
- URLs
- templates
- permissions
- admin jika relevan
- tests

Tambahkan test untuk seluruh status transition.

Pastikan:

- invalid transition ditolak,
- role yang tidak berwenang ditolak,
- author tidak dapat mengubah review editor,
- editor tidak dapat mengubah production/publication status.

Lakukan migration menggunakan prosedur Django normal.

Jangan reset database.

Jangan menggunakan `--fake` kecuali benar-benar diperlukan dan dijelaskan.

Setelah selesai:

1. jalankan migration,
2. jalankan test,
3. cek database,
4. cek existing submission,
5. cek workflow,
6. cek dashboard.

Buat:

`docs/architecture-audit/submission-workflow.md`

Berisi workflow final dan status transition matrix.

Lakukan self-QA.

Berhenti setelah fase ini selesai.

Status akhir:

`PHASE 02 COMPLETE — READY FOR PHASE 03`
