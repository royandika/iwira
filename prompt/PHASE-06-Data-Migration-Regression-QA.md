# PHASE 06 — DATA MIGRATION & REGRESSION QA

Lanjutkan project:

`C:\laragon\www\iwira`

## TUJUAN

Memastikan refactoring database tidak merusak data, relasi, workflow, authentication, dashboard, dan fitur existing.

## DATABASE INTEGRITY

Periksa:

- foreign key,
- unique constraint,
- nullable field,
- orphan record,
- duplicate record,
- invalid status,
- broken relation,
- migration consistency.

## DATA EXISTING

Pastikan data submission existing tetap dapat diakses.

Secara khusus periksa submission:

`IWR-2026-0001`

dan seluruh:

- manuscript version,
- editor assignment,
- submission history,
- user relation.

Jangan menghapus data tersebut.

## MIGRATION

Pastikan:

`python manage.py makemigrations`

dan:

`python manage.py migrate`

berjalan normal pada database development.

Pastikan migration dapat direproduksi dari database kosong jika diperlukan.

## REGRESSION

Uji:

- login,
- logout,
- signup,
- permission,
- dashboard,
- submission,
- manuscript upload,
- review,
- book,
- publication,
- catalog,
- public website.

## NEGATIVE TEST

Pastikan:

- Author tidak dapat publish.
- Author tidak dapat assign editor.
- Editor tidak dapat publish.
- Editor tidak dapat mengubah harga katalog.
- Publisher tidak dapat mengubah data admin sensitif kecuali diberi permission.
- User tanpa login tidak dapat membuka dashboard.
- Published book yang hidden tidak muncul di public catalog.

## PERFORMANCE

Periksa query yang berpotensi N+1.

Gunakan:

`select_related`

dan:

`prefetch_related`

jika diperlukan.

Periksa query halaman:

- submission list,
- submission detail,
- book list,
- publication list,
- catalog list,
- public catalog.

## OUTPUT

Buat:

`docs/architecture-audit/regression-qa.md`

Berisi:

- test case,
- expected result,
- actual result,
- status PASS/FAIL,
- bug yang ditemukan,
- tindakan perbaikan.

Jangan melanjutkan ke fase UI polishing jika terdapat critical regression.

Status:

`PHASE 06 COMPLETE — READY FOR PHASE 07`
