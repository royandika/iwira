# Ringkasan Inventaris Sistem Informasi Penerbitan Buku — Penerbit Iwira

**Tanggal Audit:** 4 Desember 2026  
**Workspace:** `C:\laragon\www\iwira`  
**Stack Utama:** Python `3.15.0` · Django `6.1.3` · PostgreSQL (Supabase Transaction Pooler) · Supabase Storage REST API · Tailwind CSS / TailAdmin · Alpine.js · DataTables · SweetAlert2 · Quill.js

## 1. Berkas Inventaris CSV Terverifikasi
1. [`modules_inventory.csv`](./modules_inventory.csv) — Inventaris 10 Django internal apps (`apps.*`), jumlah model, jumlah migrasi, file Python, baris kode (`py_loc`), dan status operasional.
2. [`models_data_dictionary.csv`](./models_data_dictionary.csv) — Kamus data lengkap seluruh 24 model kustom beserta 272 atribut kolom dan reverse accessor, tipe field, constraint, nilai default, `on_delete`, serta `choices`.
3. [`database_tables_actual.csv`](./database_tables_actual.csv) — Perbandingan skema database aktual antara **PostgreSQL (Supabase, 34 tabel, 41 migrasi)** dan snapshot lokal **`db.sqlite3` (35 tabel, 37 migrasi)**, lengkap dengan jumlah kolom, FK, indeks, dan jumlah baris aktual.
4. [`url_routes_inventory.csv`](./url_routes_inventory.csv) — Daftar 92 rute URL aplikasi (`auth`, `dashboard`, `datatables`, `public`, dan `media` debug; di luar rute otomatis Django `/admin/`).
5. [`security_and_audit_findings.csv`](./security_and_audit_findings.csv) — Daftar 14 temuan teknis, keamanan, arsitektur, performa, dan utang teknis lengkap dengan lokasi source code dan rekomendasi perbaikan.

## 2. Statistik Ringkas Codebase & Basis Data Aktual
| Metrik | Nilai Terukur | Keterangan |
|---|---|---|
| Total Aplikasi Internal (`apps.*`) | **10 apps** | 8 aktif (`core`, `accounts`, `catalog`, `content`, `submission`, `communication`, `public`, `dashboard`), 2 kosong/legacy (`publisher`, `notifications`) |
| Total Model Domain Kustom | **24 model** | Mencakup 272 definisi field & reverse relasi |
| Total Tabel Aktif PostgreSQL (Supabase) | **34 tabel** | 41 catatan `django_migrations` (sinkron 100% dengan 23 file migrasi project) |
| Total Tabel Snapshot `db.sqlite3` | **35 tabel** | 37 catatan `django_migrations` (tertinggal 4 migrasi terbaru: `core.0003-0004`, `publisher.0003-0004`) |
| Total Rute URL Aplikasi | **92 rute** | 11 Auth, 53 Dashboard UI/Actions, 12 DataTables JSON, 15 Public Web, 1 Debug Media (+ Django Admin) |
| Total Baris Kode Python (`apps/` + `config/` + `manage.py`) | **18.573 LOC** | `apps/dashboard` menyumbang porsi terbesar (`6.742 LOC`) |
| Total Template HTML Aktif (`templates/{auth,dashboard,emails,public}`) | **88 HTML + 4 TXT** | Total `6.596 LOC` HTML aktif; `templates/source/` berisi `225` file referensi TailAdmin (`35` HTML / `43.632 LOC`) |
| Aset Statis Runtime (`static/`) | **192 file** | `144` di `static/dashboard`, `43` di `static/public`, `5` di `static/vendor/quill` |
