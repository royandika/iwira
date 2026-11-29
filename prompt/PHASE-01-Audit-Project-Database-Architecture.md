# PHASE 01 — AUDIT PROJECT & DATABASE ARCHITECTURE

Saya sedang mengembangkan aplikasi Sistem Informasi Penerbit Buku untuk Penerbit Iwira menggunakan Django.

Sebelum melakukan perubahan kode apa pun, lakukan audit menyeluruh terhadap project saat ini.

## TUJUAN

Tujuan fase ini adalah memahami kondisi aktual aplikasi sebelum dilakukan refactoring arsitektur database dan workflow penerbitan.

JANGAN melakukan perubahan kode, database, migration, template, atau konfigurasi pada fase ini.

## AUDIT YANG HARUS DILAKUKAN

Periksa minimal:

1. Struktur aplikasi Django.
2. `settings.py`.
3. `urls.py`.
4. Seluruh `models.py` yang relevan.
5. Seluruh migration.
6. Form.
7. Views.
8. URL routing.
9. Templates.
10. Permission dan role.
11. Authentication.
12. Dashboard.
13. Workflow Submission.
14. Workflow Catalog.
15. Workflow PublishedBook.
16. Relasi antar model.
17. Foreign key dan OneToOne.
18. Status/status transition.
19. Query ORM yang berkaitan.
20. Admin Django.
21. API jika ada.
22. JavaScript yang berkaitan dengan workflow.
23. Test yang sudah tersedia.

Secara khusus audit:

- `apps/submission`
- `apps/catalog`
- `apps/accounts`
- seluruh aplikasi lain yang bergantung pada ketiga aplikasi tersebut.

## DATABASE

Gunakan kondisi database aktual sebagai referensi:

`db.sqlite3`

Jangan mengasumsikan struktur database hanya berdasarkan models.py.

Bandingkan:

`models.py`
vs
`migration`
vs
`db.sqlite3`

Identifikasi jika terdapat perbedaan antara ketiganya.

## WORKFLOW YANG HARUS DIPAHAMI

Sistem yang dituju memiliki lifecycle:

AUTHOR
→ SUBMISSION
→ EDITORIAL REVIEW
→ RECOMMENDED ACCEPTED
→ PRODUCTION
→ PUBLISHED
→ CATALOG

Pisahkan secara konseptual:

1. Editorial lifecycle.
2. Production lifecycle.
3. Publication lifecycle.
4. Catalog/display lifecycle.

Jangan menyatukan seluruh lifecycle tersebut menjadi satu field status.

## OUTPUT

Buat dokumen audit:

`docs/architecture-audit/current-state.md`

Isi minimal:

- Struktur aplikasi.
- Model yang ada.
- Relasi model.
- Status yang ada.
- Workflow yang ada.
- Data aktual yang ditemukan.
- Dependency antar aplikasi.
- Bagian yang harus dipertahankan.
- Bagian yang perlu di-refactor.
- Risiko perubahan.
- Migration risk.
- Broken dependency risk.
- Rekomendasi urutan refactoring.

Buat juga:

`docs/architecture-audit/refactoring-plan.md`

berisi rencana perubahan bertahap.

## ATURAN PENTING

Jangan mengubah kode.

Jangan membuat migration.

Jangan menghapus model.

Jangan menghapus field.

Jangan melakukan reset database.

Jangan membuat ulang database.

Jangan mengubah data aktual.

Setelah audit selesai, lakukan self-check dan pastikan tidak ada file project yang berubah.

Berhenti setelah audit selesai.

Laporkan:

- file yang diperiksa,
- temuan utama,
- risiko,
- rencana refactoring,
- dan status:

`AUDIT COMPLETE — READY FOR PHASE 02`
