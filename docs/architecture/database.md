# Desain Database Final (`Database Schema`)

## Diagram Relasi Inti

```text
accounts_user (Author)
   └──< submission_manuscriptsubmission (author_id, assigned_editor_id)
           ├──< submission_manuscriptversion (file di PRIVATE_MEDIA_ROOT)
           ├──< submission_editorassignment
           ├──< submission_editorialreview
           └──< submission_submissionhistory
           │
           │ OneToOne (source_submission_id, SET_NULL, nullable)
           ▼
catalog_book (identitas bibliografi: title, subtitle, slug, category_id, description, cover)
   ├──< catalog_bookauthor (author_id nullable, author_name, role, display_order)
   └──< catalog_publication (isbn unique nullable, e_isbn, edition, year, date, pages, width, height, format, paper, cover, production_status, published_at)
           │
           │ OneToOne (publication_id, CASCADE)
           ▼
       catalog_cataloglisting (is_visible, featured, display_order, price, ebook_price, catalog_description, metadata etalase)
           └──< catalog_listingchannel (url, label, is_active, display_order; unique listing+channel)
                   │ ManyToOne (PROTECT)
                   ▼
               catalog_saleschannel (code unique, name, is_active, display_order)
```

---

## Ringkasan Tabel & Constraint Kunci

1. **`submission_manuscriptsubmission`**: Mengelola siklus editorial murni. Berkas PDF/DOC/DOCX disimpan pada `ManuscriptVersion` di `PRIVATE_MEDIA_ROOT` menggunakan `PrivateManuscriptStorage` tanpa ekspos URL media publik langsung.
2. **`catalog_book`**: Master bibliografi. Tidak menyimpan harga, ISBN, ataupun status produksi/katalog; memiliki `source_submission` sebagai jejak asal naskah (`OneToOneField`, opsional untuk input manual).
3. **`catalog_bookauthor`**: Mendukung banyak kontributor per buku (`PRIMARY_AUTHOR`, `CO_AUTHOR`, `EDITOR`, `CONTRIBUTOR`) berurutan (`display_order`) dengan tautan opsional ke `User` tanpa duplikasi profil akun.
4. **`catalog_publication`**: Menyimpan atribut pracetak/terbit serta unik `isbn` (`null=True` saat pracetak agar banyak draft bebas dibuat tanpa bentrok uniqueness). Properti `effective_cover` memprioritaskan `Publication.cover` lalu jatuh ke `Book.cover`.
5. **`catalog_cataloglisting`**: Dipisahkan dari `Publication`. Validasi model memastikan `CatalogListing` baru hanya dapat dibuat untuk `Publication.production_status == 'PUBLISHED'`, dengan default `is_visible = False`.
6. **`catalog_saleschannel` & `catalog_listingchannel`**: Saluran distribusi extensible (`shopee`, `tokopedia`, `website`, `google_play_books`, serta kanal tambahan baru) dengan constraint `unique_catalog_listing_channel` atas `(catalog_listing, channel)`.
