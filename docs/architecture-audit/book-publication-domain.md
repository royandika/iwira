# Domain Arsitektur Buku & Publikasi (Phase 03)

Dokumen ini mendefinisikan pemisahan tanggung jawab domain antara proses editorial (`ManuscriptSubmission`), identitas bibliografi buku (`Book`), relasi multi-penulis (`BookAuthor`), siklus hidup produksi & legalitas terbit (`Publication`), serta jembatan etalase katalog transisi (`PublishedBook`, sebelum dipisah penuh menjadi `CatalogListing` di Phase 04).

---

## 1. Pemetaan Alur Lintas Domain

```text
ManuscriptSubmission (Editorial Domain)
   │  current_status == RECOMMENDED_ACCEPTED
   │  (status submission TIDAK PERNAH berubah menjadi PUBLISHED)
   ▼  create_book_from_submission(submission, actor)
Book (Bibliographic Identity — catalog_book)
   ├── 1..* BookAuthor (catalog_bookauthor: author FK / author_name, role, display_order)
   └── 1..* Publication (catalog_publication: produksi, ISBN, spesifikasi fisik, status terbit)
              │
              │  production_status == PUBLISHED (lolos validate_completeness_for_release)
              ▼  sync_published_book_on_save
          PublishedBook (catalog_publishedbook — bridge harga & etalase publik sampai Phase 04)
```

---

## 2. Entitas & Tanggung Jawab Domain

### A. `Book` (`catalog_book`) — Identitas Bibliografi
Menyimpan identitas inti karya yang independen dari cetakan/edisi maupun harga jual:
- `title`: Judul utama buku.
- `subtitle`: Subjudul buku (opsional).
- `slug`: Slug URL unik.
- `category`: Relasi `ForeignKey` ke `BookCategory`.
- `description`: Deskripsi / sinopsis bibliografi.
- `cover`: Gambar sampul utama (`ImageField`).
- `source_submission`: `OneToOneField` opsional ke `submission.ManuscriptSubmission` (`related_name='created_book'`, `SET_NULL`) sebagai penanda asal naskah.
- `created_at`, `updated_at`: Timestamp audit.

Helper properti:
- `ordered_authors`: `BookAuthor` terurut berdasarkan `display_order, id`.
- `author_display`: Gabungan nama penulis tampil dipisahkan koma.
- `primary_publication`: `Publication` terbaru milik buku (`-created_at, -id`).

### B. `BookAuthor` (`catalog_bookauthor`) — Penulis Multi-Author Tanpa Duplikasi Profil
Memodelkan relasi many-to-one terhadap `Book` agar satu buku dapat memiliki lebih dari satu penulis/penyunting dengan urutan tampil eksplisit:
- `book`: `ForeignKey(Book, on_delete=CASCADE, related_name='book_authors')`.
- `author`: `ForeignKey(User, on_delete=SET_NULL, null=True, blank=True, related_name='book_contributions')` — menautkan akun portal penulis tanpa menduplikasi profil `User`.
- `author_name`: Nama tampil buku (`CharField`); terisi otomatis dari `author.display_name` jika kosong, atau diisi manual untuk ko-penulis eksternal non-portal.
- `role`: `PRIMARY_AUTHOR`, `CO_AUTHOR`, `EDITOR`, `CONTRIBUTOR`.
- `display_order`: Urutan tampil (`1, 2, 3, ...`).

### C. `Publication` (`catalog_publication`) — Produksi, Legalitas, & Siklus Terbit
Menyimpan seluruh atribut produksi fisik/digital, ISBN, spesifikasi cetak, serta status terbit terpisah dari `Book`:
- Relasi: `book = ForeignKey(Book, on_delete=CASCADE, related_name='publications')`.
- Identitas & Edisi: `isbn` (unik, nullable saat pracetak), `e_isbn`, `edition`, `publication_year`, `publication_date`.
- Spesifikasi Fisik: `pages`, `width`, `height`, `format`, `paper`.
- Media & Catatan: `cover` (opsional override atas `Book.cover`, dievaluasi lewat properti `effective_cover = self.cover or self.book.cover`), `production_notes`, `published_at`.
- Status Siklus Terbit (`production_status`):
  - `NOT_STARTED` -> `IN_PRODUCTION` -> `READY_TO_PUBLISH` -> `PUBLISHED` -> `ARCHIVED`
  - Rollback/koreksi yang diizinkan: `READY_TO_PUBLISH -> IN_PRODUCTION`, `ARCHIVED -> PUBLISHED`.

### D. `PublishedBook` (`catalog_publishedbook`) — Jembatan Etalase Publik (Phase 03)
Berelasi `OneToOneField(Publication, on_delete=CASCADE, related_name='catalog_entry')`:
- Memisahkan harga komersial (`price`, `ebook_price`) dan metadata etalase (`pages_full`, `format_note`, `meta_description`, `highlights`, `chapters`, `shopee_url`, `tokopedia_url`, `display_order`) dari `Book` dan `Publication`.
- Signal `sync_published_book_on_save` memastikan setiap `Publication` berstatus `PUBLISHED` tersinkronisasi dengan entri `PublishedBook`. Di Phase 04, entitas etalase ini akan disempurnakan menjadi model komersial `CatalogListing` tersendiri.

---

## 3. Aturan Validasi & Transisi Status

### Validasi Kelengkapan Rilis (`Publication.validate_completeness_for_release`)
Dijalankan otomatis dalam `Publication.clean()` dan `transition_publication_status()` setiap kali status menuju **`READY_TO_PUBLISH`** atau **`PUBLISHED`**:
1. `book` terhubung dan memiliki `title`, `description`, `category`, serta minimal satu `BookAuthor`.
2. Gambar sampul tersedia lewat `effective_cover` (`Publication.cover` atau `Book.cover`).
3. Minimal salah satu `isbn` atau `e_isbn` terisi dan lolos validasi checksum ISBN-10 / ISBN-13 (`978`/`979`) serta keunikan `isbn`.
4. `publication_year` terisi.
5. `pages > 0`.
6. `format` terisi (atau pasangan `width` & `height`).
7. `paper` terisi.

### Otorisasi Peran & Invarian Submission
- Handoff `create_book_from_submission(submission, actor)` dan transisi `transition_publication_status(publication, new_status, actor)` **hanya** diizinkan untuk `Publisher` atau `Admin`; `Editor` dan `Author` ditolak dengan `PermissionDenied`.
- `create_book_from_submission` menolak submission yang tidak berstatus `RECOMMENDED_ACCEPTED` (`ValidationError`) dan bersifat idempoten terhadap `Book.source_submission`.
- Status `ManuscriptSubmission.current_status` selalu bertahan di `RECOMMENDED_ACCEPTED` walaupun `Publication` telah mencapai `PUBLISHED`.
