# Arsitektur Sistem Penerbit Iwira (`Overview`)

Portal penerbitan buku ber-ISBN **Penerbit Iwira** memisahkan empat siklus domain utama agar proses editorial, identitas karya, produksi cetak/ISBN, dan kurasi etalase publik berjalan independen namun terhubung rapi:

```text
1. Editorial Domain     ──► ManuscriptSubmission, ManuscriptVersion, EditorAssignment, EditorialReview, SubmissionHistory
       │  (henti editorial di RECOMMENDED_ACCEPTED / REJECTED / WITHDRAWN)
       ▼  handoff eksplisit Publisher (create_book_from_submission)
2. Bibliographic Domain ──► Book (master identitas) + BookAuthor (multi-author & peran)
       │
       ▼
3. Publication Domain   ──► Publication (produksi, ISBN/E-ISBN, ukuran/kertas, validasi kelengkapan, status rilis)
       │  (status PUBLISHED TIDAK otomatis menayangkan ke website)
       ▼  kurasi eksplisit Publisher (add_publication_to_catalog)
4. Catalog Domain       ──► CatalogListing (is_visible, featured, display_order, harga)
                              + CatalogListingChannel → SalesChannel (Shopee, Tokopedia, Website, Google Play Books, dst.)
```

---

## Ringkasan Modular Aplikasi (`apps/`)

| App | Tanggung Jawab | Model Utama |
|---|---|---|
| `apps.accounts` | Autentikasi kustom (`User` berbasis email), verifikasi email, `UserProfile`, RBAC role groups & permissions | `User`, `UserProfile` |
| `apps.submission` | Alur editorial naskah bergaya OJS, penyimpanan file privat versi demi versi, review & audit trail | `ManuscriptSubmission`, `ManuscriptVersion`, `EditorAssignment`, `EditorialReview`, `SubmissionHistory` |
| `apps.catalog` | Identitas bibliografi buku, kontributor multi-author, siklus produksi/publikasi, kurasi katalog & sales channels extensible | `BookCategory`, `Book`, `BookAuthor`, `Publication`, `CatalogListing`, `SalesChannel`, `CatalogListingChannel` |
| `apps.communication` | Percakapan editorial terhubung ke naskah, pesan antarpengguna, notifikasi in-app, & log email | `Conversation`, `Message`, `MessageAttachment`, `EditorialMessage`, `Notification`, `EmailNotificationLog` |
| `apps.content` | Manajemen artikel & ruang literasi penerbitan | `Article` |
| `apps.publisher` | Profil kelembagaan penerbit | `PublisherProfile` |
| `apps.core` | Utilitas slug unik, `SystemSetting`, dan `ActivityLog` audit tindakan portal | `ActivityLog`, `SystemSetting` |
| `apps.dashboard` | Antarmuka dashboard TailAdmin per peran (`Admin`, `Publisher`, `Editor`, `Author`) serta DataTables JSON | View & Form controller |
| `apps.public` | Website publik & katalog etalase (`Publication.PUBLISHED` + `CatalogListing.is_visible=True`) | `apps/public/services.py` |
