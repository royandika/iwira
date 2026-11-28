# DASHBOARD DAN ROLE-BASED ACCESS — PENERBIT IWIRA

Dokumen ini menjelaskan arsitektur TailAdmin Dashboard Shell, halaman per role, sidebar dinamis berbasis role dan permission, serta kontrol akses server-side pada `apps/dashboard/`.

---

## 1. Dashboard Shell (`templates/dashboard/base.html`)

Seluruh halaman internal menggunakan shell TailAdmin yang konsisten (`dashboard/css/style.css` & `dashboard/js/bundle.js`) tanpa mengubah komponen visual bawaan:

- **Sidebar** ([sidebar.html](file:///C:/laragon/www/iwira/templates/dashboard/partials/sidebar.html)): Dirender dinamis dari `dashboard_sidebar_groups` oleh context processor `apps.dashboard.context_processors.dashboard_shell`.
- **Header** ([header.html](file:///C:/laragon/www/iwira/templates/dashboard/partials/header.html)): Berisi tombol toggle sidebar responsif, pencarian cepat (`⌘K`), tombol dark/light mode, area notifikasi, dan menu pengguna.
- **User Menu**: Menampilkan nama pengguna, email, badge role aktif (`Administrator`, `Penerbit`, `Editor`, `Author`), tautan `Profil Pengguna`, `Ubah Password`, `System Settings` (khusus `ADMIN`), dan form logout (`POST`).
- **Notification Area**: Menampilkan notifikasi sesuai role pengguna beserta badge jumlah item belum dibaca (`dashboard_unread_count`).
- **Breadcrumb** ([breadcrumbs.html](file:///C:/laragon/www/iwira/templates/dashboard/partials/breadcrumbs.html)): Breadcrumb dinamis berbasis `breadcrumbs` dan `dashboard_home_url`.
- **Main Content & Footer**: Kontainer `#main-content` responsif (`max-w-(--breakpoint-2xl)`) beserta [footer.html](file:///C:/laragon/www/iwira/templates/dashboard/partials/footer.html).

---

## 2. Landing Page & Menu Sidebar per Role

Konfigurasi menu berada di [apps/dashboard/navigation.py](file:///C:/laragon/www/iwira/apps/dashboard/navigation.py) dan disaring berdasarkan `user.role` serta permission Django (`user.has_perm(...)`).

| Role | Landing URL | Menu Sidebar Dinamis |
| --- | --- | --- |
| **ADMIN** | `/dashboard/admin/` (`dashboard:admin_home`) | `Dashboard`, `Users`, `System Settings`, `Activity Logs` |
| **PUBLISHER** | `/dashboard/penerbit/` (`dashboard:publisher_home`) | `Dashboard`, `Books`, `Categories`, `Announcements`, `Services`, `Guidelines`, `Submissions`, `Editors`, `Authors` |
| **EDITOR** | `/dashboard/editor/` (`dashboard:editor_home`) | `Dashboard`, `Assigned Submissions`, `Reviews`, `Messages` |
| **AUTHOR** | `/dashboard/author/` (`dashboard:author_home`) | `Dashboard`, `My Submissions`, `Submit Manuscript`, `Messages`, `Profile` |

---

## 3. Matriks Server-Side Access Control

Keamanan tidak bergantung pada penyembunyian menu di sidebar. Seluruh endpoint di [apps/dashboard/views.py](file:///C:/laragon/www/iwira/apps/dashboard/views.py) dilindungi di sisi server:

1. **Autentikasi Wajib**: Seluruh URL `/dashboard/...` memakai decorator `@login_required` atau `@role_required(...)`. Pengguna yang belum login otomatis diarahkan ke `auth:login` (`HTTP 302`).
2. **Validasi Role & Permission (`403 Forbidden`)**:
   - Endpoint **Admin** (`admin_home`, `users`, `settings`, `activity_logs`) mewajibkan `@role_required(User.Role.ADMIN)` + `@permission_required('accounts.manage_users', raise_exception=True)`. Role `PUBLISHER`, `EDITOR`, dan `AUTHOR` menerima **HTTP 403**.
   - Endpoint **Publisher** (`publisher_home`, `books`, `categories`, `announcements`, `articles`, `services`, `guidelines`, `submissions`, `submission_detail`, `authors`, `isbn`, `publisher`) mewajibkan `@role_required(User.Role.PUBLISHER, User.Role.ADMIN)` + `@permission_required('accounts.manage_publisher_data', raise_exception=True)`. Penugasan editor pada `POST /dashboard/submissions/<pk>/` serta akses `/dashboard/editors/` mewajibkan `accounts.assign_editors`. Role `AUTHOR` dan `EDITOR` menerima **HTTP 403**.
   - Endpoint **Editor** (`editor_home`, `editor_submissions`, `editor_submission_detail`, `editor_reviews`) mewajibkan `@role_required(User.Role.EDITOR, User.Role.ADMIN)` + `@permission_required('accounts.review_submissions', raise_exception=True)`.
   - Endpoint **Author** (`author_home`, `my_submissions`, `my_submission_detail`, `submit_manuscript`) mewajibkan `@role_required(User.Role.AUTHOR, User.Role.ADMIN)` + `@permission_required('accounts.submit_manuscript', raise_exception=True)`.
3. **Object-Level Access Control (`403 Forbidden`)**:
   - Pada `editor_submission_detail` (`/dashboard/editor/submissions/<pk>/`), Editor **hanya** dapat membuka dan mereview `ManuscriptSubmission` dengan `assigned_editor == request.user`. Naskah yang belum ditugaskan atau ditugaskan ke Editor lain mengembalikan **HTTP 403**.
   - Pada `my_submission_detail` (`/dashboard/my-submissions/<pk>/`), Author **hanya** dapat membuka `ManuscriptSubmission` miliknya (`author == request.user`). Naskah milik Author lain mengembalikan **HTTP 403**.

---

## 4. Model Pendukung Portal Operasional

- [apps/submission/models.py](file:///C:/laragon/www/iwira/apps/submission/models.py): `ManuscriptSubmission`, `EditorialReview`
- [apps/communication/models.py](file:///C:/laragon/www/iwira/apps/communication/models.py): `EditorialMessage` (serta `ContactMessage` dari website publik)
- [apps/core/models.py](file:///C:/laragon/www/iwira/apps/core/models.py): `ActivityLog`

---

## 5. Pengujian

Rangkaian unit dan integration test tersedia pada [apps/dashboard/tests.py](file:///C:/laragon/www/iwira/apps/dashboard/tests.py) dan [apps/accounts/tests.py](file:///C:/laragon/www/iwira/apps/accounts/tests.py):

```powershell
.\.venv\Scripts\python.exe manage.py test apps.dashboard apps.accounts apps.public -v 2
```
