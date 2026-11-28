# PROMPT 06 — DASHBOARD DAN ROLE-BASED ACCESS

Implementasikan dashboard Penerbit Iwira menggunakan desain TailAdmin yang sudah tersedia di `templates/dashboard/`.

## 1. Dashboard Shell
Buat layout reusable:
- Sidebar.
- Header.
- User menu.
- Notification area.
- Breadcrumb.
- Main content.
- Footer.

## 2. Dashboard Role
Buat landing dashboard untuk:
- Admin.
- Publisher.
- Editor.
- Author.

Setiap role memiliki informasi dan menu yang relevan.

## 3. Sidebar
Menu harus dinamis berdasarkan role dan permission.

ADMIN:
- Dashboard.
- Users.
- System Settings.
- Activity Logs.

PUBLISHER:
- Dashboard.
- Books.
- Categories.
- Announcements.
- Services.
- Guidelines.
- Submissions.
- Editors.
- Authors.

EDITOR:
- Dashboard.
- Assigned Submissions.
- Reviews.
- Messages.

AUTHOR:
- Dashboard.
- My Submissions.
- Submit Manuscript.
- Messages.
- Profile.

## 4. Access Control
Implementasikan permission di server-side.

Jangan menganggap menyembunyikan menu sudah cukup untuk keamanan.

Pastikan:
- Author tidak dapat mengakses URL publisher.
- Editor tidak dapat mengakses submission yang tidak ditugaskan kepadanya.
- Publisher tidak dapat mengakses konfigurasi administrator tanpa permission.
- User yang belum login diarahkan ke login.
- User yang tidak berhak mendapatkan HTTP 403.

## 5. Visual
Jangan redesign TailAdmin.

Pertahankan komponen, font, warna, typography, table, form dan responsive behavior.

## 6. Testing
Buat pengujian untuk seluruh role dan akses URL langsung.

Buat `docs/DASHBOARD_AND_PERMISSIONS.md`.