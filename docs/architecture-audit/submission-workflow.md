# Submission Editorial Workflow & Status Transition Matrix (Phase 02)

Dokumen ini mendefinisikan alur kerja editorial final pada modul **`apps/submission`** setelah refactoring Phase 02. Modul Submission kini **eksklusif menangani lifecycle editorial** (dari penyusunan naskah oleh Author hingga rekomendasi Editor / penolakan / penarikan naskah) tanpa mencampurkan status produksi (`IN_PRODUCTION`), publikasi (`PUBLISHED`), ataupun katalog (`CATALOG`).

---

## 1. Daftar Status Resmi (`ManuscriptSubmission.current_status`)

| Kode Status | Label | Kategori Lifecycle | Deskripsi |
| :--- | :--- | :--- | :--- |
| `DRAFT` | Draft | Awal (Author) | Naskah disimpan sementara oleh Author dan masih dapat diedit. |
| `SUBMITTED` | Submitted | Antrean Redaksi | Naskah resmi dikirim Author dan menunggu screening / penunjukan Editor. |
| `ASSIGNED` | Assigned | Penugasan Editor | Penerbit menugaskan Editor aktif (`assigned_editor`) dengan record `EditorAssignment`. |
| `IN_REVIEW` | In Review | Telaah Editorial | Editor menerima penugasan dan sedang melakukan telaah naskah. |
| `REVISION_REQUIRED` | Revision Required | Revisi Penulis | Penerbit (screening) atau Editor meminta perbaikan naskah oleh Author. |
| `RESUBMITTED` | Resubmitted | Revisi Terkirim | Author mengunggah versi berkas revisi baru (`ManuscriptVersion` v2, v3, dst.). |
| `RECOMMENDED_ACCEPTED` | Recommended Accepted | Terminal Editorial (Siap ke Buku/Produksi) | Editor merekomendasikan naskah diterima (`EditorialReview.decision='ACCEPT'`). |
| `REJECTED` | Rejected | Terminal Ditolak | Naskah ditolak oleh Penerbit (screening/redaksi) atau Editor (review). |
| `WITHDRAWN` | Withdrawn | Terminal Ditarik | Naskah ditarik oleh Author saat masih `DRAFT` atau `SUBMITTED`. |

> Catatan: Status `IN_PRODUCTION`, `PUBLISHED`, dan `CATALOG` tidak tersedia dan ditolak (`InvalidStatusTransition`) di modul Submission.

---

## 2. Diagram Alur Workflow Editorial

```text
DRAFT
 ├──(Author submit + file)──▶ SUBMITTED
 │                              ├──(Author withdraw)────────▶ WITHDRAWN
 │                              ├──(Publisher reject)───────▶ REJECTED
 │                              ├──(Publisher req revision)─▶ REVISION_REQUIRED
 │                              └──(Publisher assign)───────▶ ASSIGNED
 │                                                              ├──(Editor decline)──▶ SUBMITTED (unassigned)
 │                                                              ├──(Publisher reassign)──▶ ASSIGNED
 │                                                              ├──(Publisher reject)──▶ REJECTED
 │                                                              └──(Editor accept)───▶ IN_REVIEW
 │                                                                                        ├──(Editor: MINOR/MAJOR)──▶ REVISION_REQUIRED ──(Author upload new version)──▶ RESUBMITTED ──(Editor re-review)──▶ IN_REVIEW
 │                                                                                        ├──(Editor: ACCEPT)───────▶ RECOMMENDED_ACCEPTED
 │                                                                                        └──(Editor/Publisher: REJECT)──▶ REJECTED
 └──(Author withdraw)───────▶ WITHDRAWN
```

---

## 3. Status Transition & Role Authorization Matrix

Seluruh transisi divalidasi server-side di `apps/submission/workflow.py` (`transition_status`, `ALLOWED_TRANSITIONS`, dan `_assert_transition_role`):

| Status Asal (`old_status`) | Status Tujuan (`new_status`) | Aksi / Pemicu | Role Diizinkan | Catatan & Efek Samping |
| :--- | :--- | :--- | :--- | :--- |
| `DRAFT` | `SUBMITTED` | `create_author_submission` / `update_author_draft(..., submit_now=True)` | **Author** (pemilik), **Admin** | Wajib memiliki minimal 1 `ManuscriptVersion`. Mengisi `submitted_at`, mengirim notifikasi ke Publisher. |
| `DRAFT` | `WITHDRAWN` | `withdraw_author_submission` (`dashboard:my_submission_withdraw`) | **Author** (pemilik), **Admin** | Mencatat `SubmissionHistory` dan `ActivityLog`. Terminal state. |
| `SUBMITTED` | `ASSIGNED` | `assign_editor_to_submission` | **Publisher**, **Admin** | Membuat `EditorAssignment` (`PENDING`), mengganti assignment aktif sebelumnya ke `REPLACED`, menotifikasi Editor. |
| `SUBMITTED` | `REVISION_REQUIRED` | `publisher_screening_action(..., 'request_revision')` | **Publisher**, **Admin** | Wajib mengisi catatan screening. Mengirim notifikasi revisi ke Author. |
| `SUBMITTED` | `REJECTED` | `publisher_screening_action(..., 'reject')` / `make_final_editorial_decision` | **Publisher**, **Admin** | Wajib mengisi `rejection_reason`. Terminal state. |
| `SUBMITTED` | `WITHDRAWN` | `withdraw_author_submission` | **Author** (pemilik), **Admin** | Penulis menarik naskah sebelum ditugaskan/ditelaah. Terminal state. |
| `ASSIGNED` | `IN_REVIEW` | `respond_to_assignment(..., accept=True)` atau `submit_editor_review` | **Editor** (ditugaskan), **Admin** | Mengubah `EditorAssignment.status` menjadi `ACCEPTED` + isi `accepted_at`. |
| `ASSIGNED` | `SUBMITTED` | `respond_to_assignment(..., accept=False)` | **Editor** (ditugaskan), **Publisher**, **Admin** | Wajib isi `response_note`. Assignment menjadi `DECLINED`, `assigned_editor` di-reset ke `None`. |
| `ASSIGNED` | `ASSIGNED` | `assign_editor_to_submission` | **Publisher**, **Admin** | Reassignment ke Editor lain; assignment sebelumnya menjadi `REPLACED`. |
| `ASSIGNED` | `REJECTED` | `make_final_editorial_decision` | **Publisher**, **Admin** | Wajib isi alasan penolakan. Assignment ditutup `COMPLETED`. |
| `IN_REVIEW` | `REVISION_REQUIRED` | `submit_editor_review` (`MINOR_REVISION`/`MAJOR_REVISION`) atau `transition_status` | **Editor** (ditugaskan), **Publisher**, **Admin** | Menyimpan `EditorialReview`, memisahkan `review_note` (publik untuk Author) dan `internal_note` (rahasia redaksi). |
| `IN_REVIEW` | `RECOMMENDED_ACCEPTED` | `submit_editor_review` (`ACCEPT`) | **Editor** (ditugaskan), **Admin** | Menandai `EditorAssignment` `COMPLETED`, meneruskan naskah ke terminal editorial siap masuk domain Buku/Produksi (Phase 03+). Publisher & Author tidak dapat menimpa langsung rekomendasi Editor. |
| `IN_REVIEW` | `REJECTED` | `submit_editor_review` (`REJECT`) atau `make_final_editorial_decision` | **Editor** (ditugaskan), **Publisher**, **Admin** | Menyimpan `rejection_reason`, menandai `EditorAssignment` `COMPLETED`. Terminal state. |
| `IN_REVIEW` | `ASSIGNED` | `assign_editor_to_submission` | **Publisher**, **Admin** | Mengalihkan penelaahan ke Editor pengganti. |
| `REVISION_REQUIRED` | `RESUBMITTED` | `submit_author_revision` (`dashboard:my_submission_revision`) | **Author** (pemilik), **Admin** | Wajib mengunggah berkas baru; membuat `ManuscriptVersion` baru (`v2`, `v3`, ...) tanpa menimpa versi lama. |
| `REVISION_REQUIRED` | `REJECTED` | `make_final_editorial_decision` | **Publisher**, **Admin** | Wajib mengisi alasan penolakan. Terminal state. |
| `RESUBMITTED` | `IN_REVIEW` | `respond_to_assignment` / `submit_editor_review` | **Editor** (ditugaskan), **Admin** | Editor menelaah ulang berkas revisi sebelum memberikan rekomendasi berikutnya. |
| `RESUBMITTED` | `ASSIGNED` | `assign_editor_to_submission` | **Publisher**, **Admin** | Penugasan ulang Editor untuk versi revisi. |
| `RESUBMITTED` | `REJECTED` | `make_final_editorial_decision` | **Publisher**, **Admin** | Wajib mengisi alasan penolakan. |
| `RECOMMENDED_ACCEPTED` / `REJECTED` / `WITHDRAWN` | *(tidak ada)* | — | — | Terminal states (`ALLOWED_TRANSITIONS = set()`). Perubahan dari status ini ditolak dengan `InvalidStatusTransition`. |

---

## 4. Audit Trail, Versioning, & Isolasi Hak Akses

1. **Audit Trail (`SubmissionHistory`)**: Setiap perubahan status oleh `transition_status` selalu membuat record `SubmissionHistory(submission, old_status, new_status, changed_by, notes, created_at)` di dalam transaksi atomik (`@transaction.atomic`). Tidak ada penghapusan history yang diizinkan di Admin maupun view.
2. **Versioning Naskah (`ManuscriptVersion`)**: Setiap unggahan revisi menambah `version_number` (`max + 1` dengan `select_for_update()`) di `PrivateManuscriptStorage` (`private_media/manuscripts/<submission_code>/`) tanpa pernah menimpa file versi sebelumnya.
3. **Isolasi Role**:
   - **Author**: hanya mengakses submission miliknya (`dashboard:my_submissions`, `my_submission_detail`, `my_submission_edit` hanya saat `DRAFT`, `my_submission_revision` hanya saat `REVISION_REQUIRED`, `my_submission_withdraw` hanya saat `DRAFT`/`SUBMITTED`). Tidak dapat melihat `EditorialReview.internal_note` dan tidak dapat membuat/mengubah review Editor.
   - **Editor**: hanya mengakses submission yang `assigned_editor == request.user`; tidak memiliki akses ke menu manajemen `Books`, `Categories`, `Articles`, `Settings`, maupun assignment Editor lain.
   - **Publisher**: memonitor semua submission, melakukan screening kelengkapan, menunjuk/mengganti Editor, menolak submission tidak layak dengan alasan wajib, dan memantau hasil rekomendasi Editor (`RECOMMENDED_ACCEPTED`).
   - **Admin**: akses administratif penuh sesuai permission yang ditetapkan pada `ROLE_PERMISSIONS`.
