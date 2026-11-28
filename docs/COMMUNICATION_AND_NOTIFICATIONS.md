# Sistem Komunikasi & Notifikasi (Communication and Notifications)

Dokumen ini menjelaskan arsitektur komunikasi editorial terikat pengajuan naskah (*submission-linked communication*), lampiran aman, notifikasi internal, serta pengiriman email idempoten pada portal **Penerbit IWIRA**.

---

## 1. Model Komunikasi (`apps/communication/models.py`)

### a. `Conversation`
Menghubungkan utas diskusi langsung dengan pengajuan naskah:
- `submission`: `ForeignKey` ke `submission.ManuscriptSubmission` (`CASCADE`, `related_name='conversations'`).
- `subject`: Topik percakapan naskah.
- `created_by`: Pengguna pembuat utas.
- `participants`: Relasi `ManyToManyField` ke peserta diskusi (`Author`, `assigned_editor`, dan `Publisher` yang berpartisipasi).
- `created_at`, `updated_at`.

### b. `Message`
Menyimpan tiap pesan di dalam suatu `Conversation`:
- `conversation`: `ForeignKey` ke `Conversation`.
- `sender`: `ForeignKey` ke `User` pengirim pesan.
- `body`: Isi teks pesan.
- `created_at`: Timestamp kronologis (`ordering = ['created_at', 'id']`).

### c. `MessageAttachment`
Mendukung lampiran berkas pada pesan percakapan dengan penyimpanan privat:
- `message`: `ForeignKey` ke `Message`.
- `file`: Disimpan di `settings.PRIVATE_MEDIA_ROOT` melalui `PrivateManuscriptStorage` (`attachments/<submission_code>/conv-<id>/<filename>`), **bukan** di `/media/`.
- `original_filename`, `file_size`, `uploaded_at`.
- Validasi ([validators.py](file:///C:/laragon/www/iwira/apps/communication/validators.py)) `validate_message_attachment`:
  - Ekstensi diizinkan: `.pdf`, `.doc`, `.docx`, `.png`, `.jpg`, `.jpeg`, `.txt`.
  - Ukuran: `> 0 bytes` hingga maksimal `10 MB`.
  - Pemeriksaan signature biner (magic header PDF `%PDF-`, OLE2 `.doc`, ZIP+`[Content_Types].xml` `.docx`, PNG `\x89PNG\r\n\x1a\n`, JPEG `\xff\xd8\xff`, UTF-8 teks tanpa byte nul).

---

## 2. Privasi & Pemisahan Catatan Internal (`apps/communication/services.py`)

Akses percakapan dan pengunduhan lampiran (`/dashboard/messages/attachments/<id>/download/`) divalidasi oleh `user_can_access_submission_communication(user, submission)`:
- **Author**: Hanya dapat membaca, mengirim pesan, dan mengunduh lampiran pada `submission` miliknya (`submission.author_id == user.id`).
- **Editor**: Hanya dapat membaca, membalas, dan mengunduh lampiran pada `submission` yang sedang ditugaskan kepadanya (`submission.assigned_editor_id == user.id`).
- **Publisher**: Dapat ikut berkomunikasi sesuai izin `accounts.manage_publisher_data`.
- **Admin**: Memiliki akses audit sesuai peran/izin (`is_superuser` atau `accounts.view_user`).
- **Pemisahan Catatan Internal**: `EditorialReview.internal_note` tetap terisolasi pada model telaah editorial (`apps/submission`) dan tidak pernah dicampurkan ke dalam `Conversation` / `Message` ataupun notifikasi ke Author.

---

## 3. Notifikasi Internal (`Notification`)

Model `Notification` menyimpan pemberitahuan terstruktur per pengguna dengan field:
- `recipient`, `title`, `message`, `notification_type`, `related_submission`, `is_read`, `read_at`, `created_at`.

Event pemicu yang ditangani otomatis melalui [workflow.py](file:///C:/laragon/www/iwira/apps/submission/workflow.py) dan [services.py](file:///C:/laragon/www/iwira/apps/communication/services.py):
1. `NEW_SUBMISSION` — Author mengirim submission baru (ke Publisher aktif).
2. `EDITOR_ASSIGNED` — Editor menerima penugasan naskah (ke Editor ditunjuk).
3. `ASSIGNMENT_RESPONSE` — Editor menerima atau menolak penugasan (ke Publisher).
4. `REVIEW_SUBMITTED` — Editor mengirim hasil telaah (ke Publisher & Author tanpa membocorkan `internal_note`).
5. `REVISION_REQUIRED` — Author mendapat permintaan revisi dari Publisher/Editor.
6. `REVISION_SUBMITTED` — Author mengunggah berkas revisi baru (ke Editor aktif & Publisher).
7. `STATUS_CHANGED` — Status submission berubah (`SCREENING`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`, `IN_PRODUCTION`, `PUBLISHED`, dll.).
8. `NEW_MESSAGE` — Pesan baru diterima pada percakapan submission atau pesan langsung.

### Antarmuka Dashboard Notifikasi
- Lonceng notifikasi di header ([header.html](file:///C:/laragon/www/iwira/templates/dashboard/partials/header.html)) menampilkan jumlah `unread` real-time dan 6 notifikasi terbaru melalui [context_processors.py](file:///C:/laragon/www/iwira/apps/dashboard/context_processors.py).
- Halaman pusat notifikasi (`/dashboard/notifications/`, [notifications.html](file:///C:/laragon/www/iwira/templates/dashboard/pages/notifications.html)) menyediakan filter `Semua` / `Belum Dibaca` / `Sudah Dibaca`, tombol `Tandai Dibaca`, `Tandai Semua Dibaca`, dan tautan `Buka` (`/dashboard/notifications/<pk>/open/`) yang menandai `is_read=True` lalu mengarahkan ke detail submission terkait (dengan validasi kepemilikan `recipient`).

---

## 4. Email Notification & Pencegahan Pengiriman Ulang (`EmailNotificationLog`)

- Pengiriman email menggunakan `EmailMultiAlternatives` dengan template HTML & plaintext ([workflow_notification.html](file:///C:/laragon/www/iwira/templates/emails/workflow_notification.html), [workflow_notification.txt](file:///C:/laragon/www/iwira/templates/emails/workflow_notification.txt)).
- Seluruh aksi POST dashboard menerapkan pola **PRG (Post-Redirect-Get)** agar *browser refresh* tidak mengirim ulang form.
- Fungsi `send_event_email(...)` mencatat setiap event penting dengan kunci unik (`EmailNotificationLog.idempotency_key`, constraint `unique=True`, seperti `sub:<id>:submitted:rcpt:<uid>`, `assign:<id>:assigned:rcpt:<uid>`, `msg:<id>:rcpt:<uid>`, `ver:<id>:revsub:rcpt:<uid>`). Jika event yang sama dicoba ulang (*retry* / *duplicate trigger*), pengiriman email dilewati secara atomik.

---

## 5. Pengujian Otomatis

Seluruh skenario komunikasi, lampiran, privasi, notifikasi read/unread, dan idempotensi email diuji pada [tests.py](file:///C:/laragon/www/iwira/apps/communication/tests.py):

```powershell
.\.venv\Scripts\python.exe manage.py test apps.communication apps.submission apps.dashboard apps.accounts apps.public -v 2
```
