# Alur Pengajuan & Manajemen Naskah Buku (Book Submission Workflow)

Dokumen ini menjelaskan arsitektur alur pengajuan naskah buku pada platform **IWIRA Publishing**, yang mengadaptasi konsep alur editorial **OJS (Open Journal Systems)** secara sederhana, aman, dan terstruktur untuk penerbitan buku ber-ISBN.

---

## 1. Entitas & Model Data (`apps/submission`)

### a. `ManuscriptSubmission`
Menyimpan metadata pengajuan utama:
- `submission_code`: Kode unik otomatis per tahun (format `IWR-YYYY-0001`, contoh `IWR-2026-0001`).
- `author`: Penulis pemilik pengajuan (`User`, role `AUTHOR`).
- `assigned_editor`: Editor aktif yang sedang bertugas (`User`, role `EDITOR`).
- `title`, `subtitle`, `synopsis` (abstrak), `category`, `keywords`, `service_package`, `estimated_pages`.
- `current_status`: Status editorial aktif pada state machine.
- `rejection_reason` & `editorial_decision_note`: Alasan penolakan atau catatan keputusan akhir Publisher.
- `submitted_at`, `created_at`, `updated_at`.

### b. `ManuscriptVersion`
Menyimpan riwayat berkas naskah (`v1`, `v2`, `v3`, dst.) secara **immutable / append-only**:
- `submission`, `version_number` (`unique_together`), `file`, `original_filename`, `file_size`, `author_note`, `uploaded_by`, `uploaded_at`.
- Setiap pengiriman revisi selalu membuat record dan berkas baru (`PrivateManuscriptStorage`) **tanpa menimpa versi sebelumnya**.

### c. `EditorAssignment`
Mencatat histori penugasan editor secara lengkap:
- `submission`, `editor`, `assigned_by`, `assigned_at`, `accepted_at`, `completed_at`, `status`, `response_note`.
- Status penugasan: `PENDING`, `ACCEPTED`, `DECLINED`, `COMPLETED`, `REPLACED`.
- Mendukung penerimaan/penolakan oleh Editor serta penggantian editor (reassignment) oleh Publisher tanpa menghilangkan jejak penugasan terdahulu.

### d. `EditorialReview`
Menyimpan hasil telaah editor dengan pemisahan visibilitas catatan:
- `submission`, `reviewer`, `manuscript_version`, `decision` (`ACCEPT`, `MINOR_REVISION`, `MAJOR_REVISION`, `REJECT`), `review_note`, `internal_note`, `created_at`.
- `review_note` tampil untuk Author; `internal_note` hanya dapat dilihat oleh Editor terkait, Publisher, dan Admin.

### e. `SubmissionHistory`
Audit log setiap perpindahan status pengajuan (`old_status`, `new_status`, `changed_by`, `notes`, `created_at`).

---

## 2. Status Pengajuan & State Machine (`apps/submission/workflow.py`)

Daftar status resmi:
1. `DRAFT` — Draft awal penulis (dapat diedit berulang sebelum dikirim).
2. `SUBMITTED` — Dikirim resmi oleh penulis dan masuk antrean Publisher.
3. `SCREENING` — Dalam tahap pemeriksaan kelengkapan oleh Publisher.
4. `ASSIGNED` — Editor telah ditunjuk, menunggu konfirmasi atau mulainya telaah.
5. `UNDER_REVIEW` — Editor sedang menelaah naskah.
6. `REVISION_REQUIRED` — Penulis diminta mengirimkan perbaikan / revisi naskah.
7. `REVISION_SUBMITTED` — Penulis telah mengunggah berkas versi baru hasil revisi.
8. `ACCEPTED` — Naskah diterima oleh Publisher untuk diterbitkan.
9. `REJECTED` — Naskah ditolak (status terminal, menyertakan alasan penolakan).
10. `IN_PRODUCTION` — Naskah masuk proses produksi (tata letak, sampul, ISBN).
11. `PUBLISHED` — Buku telah resmi terbit (status terminal).

```mermaid
flowchart LR
    DRAFT --> SUBMITTED
    SUBMITTED --> SCREENING
    SUBMITTED --> ASSIGNED
    SUBMITTED --> REJECTED
    SCREENING --> ASSIGNED
    SCREENING --> REVISION_REQUIRED
    SCREENING --> REJECTED
    ASSIGNED --> UNDER_REVIEW
    ASSIGNED --> SCREENING
    UNDER_REVIEW --> REVISION_REQUIRED
    UNDER_REVIEW --> ACCEPTED
    UNDER_REVIEW --> REJECTED
    REVISION_REQUIRED --> REVISION_SUBMITTED
    REVISION_REQUIRED --> REJECTED
    REVISION_SUBMITTED --> UNDER_REVIEW
    REVISION_SUBMITTED --> REVISION_REQUIRED
    REVISION_SUBMITTED --> ACCEPTED
    REVISION_SUBMITTED --> REJECTED
    ACCEPTED --> IN_PRODUCTION
    ACCEPTED --> PUBLISHED
    IN_PRODUCTION --> PUBLISHED
```

Seluruh perpindahan status dijalankan di server melalui `transition_status()` dengan validasi `ALLOWED_TRANSITIONS`; percobaan loncat status langsung atau manipulasi parameter form ditolak oleh `InvalidStatusTransition`.

---

## 3. Pembagian Aktor & Alur Kerja Dashboard

| Peran | Kemampuan Utama pada Sistem Submission | Rute Dashboard |
| --- | --- | --- |
| **Author** | Buat/edit draft, unggah berkas naskah awal, submit naskah, pantau timeline status & `review_note`, unggah berkas revisi baru (`v2+`), unduh berkas miliknya. | `/dashboard/my-submissions/`, `/dashboard/submit-manuscript/`, `/dashboard/my-submissions/<pk>/` |
| **Publisher** | Melihat seluruh antrean submission, filter status, screening kelengkapan (`approve` / minta revisi / tolak dengan alasan), menugaskan atau mengganti Editor, mengambil keputusan akhir (`ACCEPTED`, `REJECTED`, `IN_PRODUCTION`, `PUBLISHED`), melihat `internal_note`. | `/dashboard/submissions/`, `/dashboard/submissions/<pk>/` |
| **Editor** | Melihat daftar naskah yang ditugaskan kepadanya, konfirmasi terima/tolak penugasan, mengunduh naskah, mengirim review (`review_note` + `internal_note` + rekomendasi). | `/dashboard/editor/submissions/`, `/dashboard/editor/submissions/<pk>/`, `/dashboard/editor/reviews/` |
| **Admin** | Akses penuh lintas operasional untuk dukungan teknis dan audit. | Seluruh rute di atas |

---

## 4. Keamanan Berkas & Isolasi Akses

1. **Private Media Storage (`apps/submission/storage.py`)**:
   - Berkas `ManuscriptVersion.file` disimpan di `settings.PRIVATE_MEDIA_ROOT` (`<project_root>/private_media/`), **terpisah dari** `settings.MEDIA_ROOT` (`/media/`).
   - `PrivateManuscriptStorage.url()` memunculkan `ValueError` sehingga URL publik langsung tidak pernah terekspos ke template maupun URL `/media/...`.
2. **Validasi Berkas Berlapis (`apps/submission/validators.py`)**:
   - Ekstensi yang diizinkan hanya `.pdf`, `.doc`, dan `.docx`.
   - Ukuran file dibatasi `> 0 bytes` hingga maksimal `15 MB`.
   - Pemeriksaan header biner (magic signature): `%PDF-` untuk PDF, signature OLE2 `\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1` untuk `.doc`, serta arsip ZIP valid yang memuat `[Content_Types].xml` untuk `.docx`.
3. **Otorisasi Unduhan Terproteksi (`dashboard:download_manuscript`)**:
   - Hanya dapat diakses via `/dashboard/submissions/versions/<version_id>/download/` setelah `@login_required` dan pengecekan `user_can_access_submission_files(user, submission)`:
     - Pemilik pengajuan (`submission.author`),
     - Editor yang sedang ditugaskan (`submission.assigned_editor`),
     - Publisher (`accounts.manage_publisher_data`), atau Admin.
   - Author lain dan Editor yang tidak ditugaskan menerima respons HTTP `403 Forbidden`.
4. **Pemisahan Catatan Internal**:
   - `EditorialReview.internal_note` hanya dirender dan diekspos ketika `show_internal_notes` bernilai `True` (Publisher, Editor terkait, Admin), dan tidak pernah dikirim ke tampilan Author.

---

## 5. Pengujian Otomatis

Pengujian komprehensif tersedia pada:
- `apps/submission/tests.py` (`BookSubmissionWorkflowTests`): menguji alur draft/submit, penolakan berkas berbahaya/palsu, penyimpanan privat non-publik, matriks izin unduhan, multi-revisi tanpa menimpa versi lama, screening & alasan penolakan, konfirmasi/penggantian penugasan editor, kerahasiaan `internal_note`, penolakan manipulasi transisi status, dan siklus akhir hingga `PUBLISHED`.
- `apps/dashboard/tests.py` (`DashboardRoleAccessTests`): menguji isolasi antar-peran dan alur end-to-end dashboard TailAdmin.

Menjalankan seluruh pengujian terkait:
```powershell
.\.venv\Scripts\python.exe manage.py test apps.submission apps.dashboard apps.accounts apps.public -v 2
```
