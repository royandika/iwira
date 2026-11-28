# PROMPT 07 — PUBLISHER CONTENT MANAGEMENT

Implementasikan modul manajemen konten Penerbit Iwira.

## 1. Models
Buat atau lengkapi:
- PublisherProfile.
- BookCategory.
- Book.
- Announcement.
- PublishingService.
- AuthorGuideline.
- ContactMessage.

Periksa existing models terlebih dahulu untuk mencegah duplikasi.

## 2. Book Management
Field minimal:
- title
- slug
- ISBN
- author
- category
- description
- cover
- publication_year
- pages
- format
- price (opsional)
- publication_status
- created_at
- updated_at

Dukung status:
- DRAFT
- PUBLISHED
- ARCHIVED

Validasi ISBN dan keunikan nomor ISBN. Jangan mengasumsikan seluruh buku harus memiliki ISBN sebelum proses penerbitan selesai.

## 3. Announcement
Fitur:
- Create.
- Read.
- Update.
- Delete.
- Publish/unpublish.
- Schedule publication jika diperlukan.

## 4. Publishing Services
Publisher dapat mengelola:
- Nama layanan.
- Deskripsi.
- Harga (opsional).
- Status publikasi.
- Urutan tampilan.

## 5. Author Guidelines
Publisher dapat membuat dan mengubah panduan penulis.

## 6. Permissions
Hanya ADMIN dan PUBLISHER dengan permission terkait yang dapat mengelola konten.

## 7. Dashboard
Gunakan form, table, modal dan komponen asli TailAdmin.

## 8. Public Integration
Pastikan perubahan data langsung tercermin pada public website.

## 9. Testing
Uji seluruh operasi CRUD, validasi, upload gambar, slug, ISBN dan permission.

Jangan membangun fitur submission pada tahap ini.