# Sistem Role & Permission Server-Side (`Permissions`)

Otorisasi portal ditegakkan secara ketat di lapisan view decorator, workflow/domain service, dan object-level ownership check — bukan sekadar menyembunyikan tombol di template.

---

## 1. Matriks Peran (`ROLE_PERMISSIONS` di `apps/accounts/permissions.py`)

| Role | Permission Groups (`ensure_role_groups`) | Ruang Lingkup Akses Utama |
|---|---|---|
| `ADMIN` | Seluruh permission user, publisher data, assign editor, review, submit | Manajemen pengguna, system settings, activity logs, serta seluruh modul portal |
| `PUBLISHER` | `manage_publisher_data`, `assign_editors`, `submit_manuscript`, `view_user`, `view_userprofile` | Manajemen naskah, screening, assign editor, reject editorial, `Create Production`, manajemen `Book`/`Publication`/`CatalogListing`/`SalesChannel`, artikel, kategori |
| `EDITOR` | `review_submissions`, `view_userprofile` | Melihat & merespons penugasan pada naskah yang ditugaskan kepadanya, mengunduh berkas naskah terkait, mengirim review & internal note |
| `AUTHOR` | `submit_manuscript` | Membuat/mengedit draft miliknya, mengunggah versi/revisi naskah, memantau status & feedback non-internal, menarik submission draft/submitted |

---

## 2. Penegakan Server-Side & Isolasi Objek

1. **Akses Anonim**: Seluruh route `/dashboard/` dilindungi `@login_required` (`@role_required` / `@_require_publisher_access`) dan mengarahkan user anonim (`302`) ke `auth:login`.
2. **Isolasi Peran (`HTTP 403`)**:
   - **Author** ditolak `403` saat mengakses endpoint Publisher (`submission_detail`, `assign_editor`, `create_book_from_submission`, `book_create`/`edit`, `publication_transition`, `catalog_*`) maupun Editor (`editor_submission_detail`).
   - **Editor** ditolak `403` saat mengakses halaman Publisher/Book/Publication/Catalog, dan ditolak `403` pada naskah yang bukan penugasannya (`submission.assigned_editor_id != request.user.id`).
   - **Publisher** ditolak `403` pada endpoint administrasi sensitif (`settings`, `users`, `user_create`/`edit`/`delete`, `activity_logs`) serta endpoint khusus Editor/Author (`editor_submission_detail`, `submit_manuscript`).
3. **Privasi Review & Internal Notes**:
   - `my_submission_detail` menetapkan `show_internal_notes=False` sehingga Author hanya menerima `review_note` yang ditujukan untuk penulis dan tidak pernah menerima `internal_note` ataupun histori penugasan internal editor.
4. **Penegakan Service Layer**:
   - `create_book_from_submission`, `transition_publication_status`, `add_publication_to_catalog`, dan `toggle_catalog_listing_visibility` di `apps/catalog/services.py` juga memvalidasi peran via `_assert_publisher_or_admin()` dan menolak pemanggil tidak berwenang dengan `PermissionDenied`.
   - `apps/submission/workflow.py` memvalidasi transisi via `ALLOWED_TRANSITIONS` dan `_assert_transition_role()` di dalam `@transaction.atomic`.
5. **Keamanan File & CSRF**:
   - `CsrfViewMiddleware` aktif penuh untuk seluruh POST request.
   - Berkas naskah disimpan di storage privat terpisah dari media publik (`PRIVATE_MEDIA_ROOT`), divalidasi ekstensi + signature MIME/magic-bytes (`PDF`/`DOC`/`DOCX`), dan hanya diunduh via view terotorisasi (`user_can_access_submission_files`).
