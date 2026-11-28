# PROMPT 08 — BOOK SUBMISSION MANAGEMENT SYSTEM

Implementasikan sistem submission naskah buku Penerbit Iwira.

Sistem harus sederhana seperti OJS dari sisi workflow, tetapi tidak perlu meniru seluruh kompleksitas OJS.

## 1. Submission Model
Field:
- submission_code.
- author.
- title.
- subtitle (optional).
- abstract/synopsis.
- category.
- keywords.
- current_status.
- submitted_at.
- created_at.
- updated_at.

Buat submission_code unik dan mudah dibaca.

## 2. Manuscript Version
Buat model ManuscriptVersion:
- submission.
- version_number.
- file.
- author_note.
- uploaded_by.
- uploaded_at.

Setiap revisi harus menghasilkan versi baru. Jangan menimpa file sebelumnya.

## 3. Submission Status
Gunakan status:
- DRAFT.
- SUBMITTED.
- SCREENING.
- ASSIGNED.
- UNDER_REVIEW.
- REVISION_REQUIRED.
- REVISION_SUBMITTED.
- ACCEPTED.
- REJECTED.
- IN_PRODUCTION.
- PUBLISHED.

## 4. Workflow
Author:
- Membuat draft.
- Mengubah draft.
- Upload manuscript.
- Submit.
- Memantau status.
- Mengirim revisi.

Publisher:
- Melihat submission masuk.
- Melakukan screening.
- Menyetujui kelengkapan.
- Menolak submission dengan alasan.
- Menunjuk editor.

Editor:
- Melihat submission yang ditugaskan.
- Mengunduh manuscript.
- Memberikan review.
- Meminta revisi.
- Memberikan rekomendasi diterima atau ditolak.

Publisher memiliki kewenangan untuk mengambil keputusan editorial final.

## 5. Editor Assignment
Buat model EditorAssignment:
- submission.
- editor.
- assigned_by.
- assigned_at.
- accepted_at.
- completed_at.
- status.

Dukung penolakan atau penerimaan assignment oleh editor.

Simpan histori penugasan jika editor diganti.

## 6. Review
Buat model untuk menyimpan:
- reviewer/editor.
- submission.
- review_note.
- decision/recommendation.
- created_at.

Pisahkan catatan internal editor dari pesan yang dapat dibaca author.

## 7. Security
- Author hanya melihat submission miliknya.
- Editor hanya melihat submission yang ditugaskan.
- Publisher dapat melihat seluruh submission sesuai permission.
- File manuscript tidak boleh diakses publik melalui URL media biasa.
- Validasi ekstensi, ukuran dan jenis file.
- Gunakan akses file melalui view yang melakukan pemeriksaan permission.

## 8. Status History
Buat SubmissionHistory untuk mencatat:
- old_status.
- new_status.
- changed_by.
- notes.
- created_at.

Setiap perubahan status harus tercatat.

Validasi transisi status di server-side. Jangan izinkan perubahan status bebas melalui manipulasi form.

## 9. Dashboard
Buat:
- Submission list.
- Submission detail.
- Submission timeline.
- Manuscript version history.
- Editor assignment.
- Review interface.

## 10. Testing
Uji seluruh workflow, ownership, file access, assignment, revision dan status transition.

Buat dokumentasi `docs/SUBMISSION_WORKFLOW.md`.