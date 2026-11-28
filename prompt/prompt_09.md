# PROMPT 09 — COMMUNICATION DAN NOTIFICATION

Implementasikan komunikasi antara author, editor dan publisher.

## 1. Communication
Buat model:
- Conversation.
- Message.
- MessageAttachment (jika diperlukan).

Conversation harus terhubung dengan Submission.

## 2. Fitur
- Author dapat mengirim pesan kepada editor yang ditugaskan.
- Editor dapat membalas author.
- Publisher dapat ikut dalam komunikasi sesuai permission.
- Pesan memiliki sender dan timestamp.
- Mendukung attachment dengan validasi.
- Tampilkan histori komunikasi berdasarkan submission.

## 3. Privasi
- Author hanya mengakses percakapan submission miliknya.
- Editor hanya mengakses percakapan submission yang ditugaskan.
- Catatan internal editorial tidak boleh tercampur dengan pesan author.
- Admin memiliki akses sesuai kebijakan audit dan permission.

## 4. Notification
Buat notifikasi internal untuk:
- Submission baru.
- Editor mendapat assignment.
- Editor menerima atau menolak assignment.
- Editor mengirim review.
- Author mendapat permintaan revisi.
- Author mengirim revisi.
- Status submission berubah.
- Pesan baru diterima.

Field minimal:
- recipient.
- title.
- message.
- notification_type.
- related_submission.
- is_read.
- created_at.

## 5. Email Notification
Gunakan email untuk event penting.

Hindari mengirim email berulang akibat refresh atau retry.

## 6. Testing
Uji komunikasi, ownership, unread notification, read notification dan email delivery.

Dokumentasikan implementasi pada `docs/COMMUNICATION_AND_NOTIFICATIONS.md`.