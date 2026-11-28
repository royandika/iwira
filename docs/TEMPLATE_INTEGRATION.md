# Dokumentasi Integrasi Template Django — Penerbit Iwira

## 1. Struktur Template Django
Seluruh template aktif berada di `templates/` dan dipisahkan dari folder sumber read-only (`templates/source/`):

- `templates/public/`
  - `base.html` (layout utama publik)
  - `partials/`: `navbar.html`, `footer.html`, `breadcrumbs.html`, `pagination.html`, `alerts.html`
  - `components/`: `book_card.html`, `author_card.html`, `article_card.html`
  - `pages/`: `home.html`, `about.html`, `catalog.html`, `book_detail.html`, `services.html`, `author_guide.html`, `authors.html`, `author_detail.html`, `blog.html`, `blog_detail.html`, `contact.html`, `404.html`
- `templates/dashboard/`
  - `base.html` (layout dashboard utama TailAdmin)
  - `auth_base.html` (layout autentikasi TailAdmin)
  - `partials/`: `preloader.html`, `sidebar.html`, `header.html`, `breadcrumbs.html`, `footer.html`, `alerts.html`, `pagination.html`
  - `components/`: `stat_card.html`, `data_table.html`, `form_field.html`, `modal.html`
  - `pages/`: `index.html`, `books.html`, `authors.html`, `categories.html`, `isbn.html`, `articles.html`, `users.html`, `publisher.html`, `profile.html`, `settings.html`
  - `pages/auth/`: `login.html`, `register.html`

## 2. Lokasi Static Assets Public
- `static/public/css/MainLayout.CKfR9JkY.css`
- `static/public/js/` (`MainLayout.astro_astro_type_script_index_0_lang.D5PEKc2Q.js`, `MainLayout.astro_astro_type_script_index_1_lang.Zp9N026Q.js`, `page.B9rN1Mby.js`)
- `static/public/images/` (seluruh gambar/ikon Astro + favicon)
- `static/public/banner-pattern.svg`, `static/public/favicon.ico`

## 3. Lokasi Static Assets Dashboard
- `static/dashboard/css/style.css`
- `static/dashboard/js/bundle.js`
- `static/dashboard/images/` (logo, user avatar, brand, flag, card, shape, dsb.)
- `static/dashboard/favicon.ico`

## 4. Base Template
- **Public**: `templates/public/base.html`
- **Dashboard**: `templates/dashboard/base.html` dan `templates/dashboard/auth_base.html`

## 5. Reusable Components
- **Public**: `book_card.html`, `author_card.html`, `article_card.html`, `navbar.html`, `footer.html`, `breadcrumbs.html`, `pagination.html`, `alerts.html`
- **Dashboard**: `stat_card.html`, `data_table.html`, `form_field.html`, `modal.html`, `sidebar.html`, `header.html`, `breadcrumbs.html`, `pagination.html`, `alerts.html`, `preloader.html`

## 6. Daftar URL
- **Public (`apps.public.urls`, namespace `public`)**:
  - `/` (`public:home`)
  - `/tentang-kami/` (`public:about`)
  - `/layanan/` (`public:services`)
  - `/panduan-penulis/` (`public:author_guide`)
  - `/katalog/` & `/books/` (`public:books`)
  - `/katalog/<slug>/` & `/books/<slug>/` (`public:book_detail`)
  - `/penulis/` (`public:authors`)
  - `/penulis/<slug>/` (`public:author_detail`)
  - `/blog/` (`public:blog`)
  - `/blog/<slug>/` (`public:blog_detail`)
  - `/kontak/` (`public:contact`)
- **Authentication (`apps.accounts.urls`, namespace `auth`)**:
  - `/auth/login/` (`auth:login`)
  - `/auth/register/` (`auth:register`)
  - `/auth/logout/` (`auth:logout`, POST-only dengan CSRF)
- **Dashboard (`apps.dashboard.urls`, namespace `dashboard`, `@login_required`)**:
  - `/dashboard/` (`dashboard:index`)
  - `/dashboard/books/` (`dashboard:books`)
  - `/dashboard/authors/` (`dashboard:authors`)
  - `/dashboard/categories/` (`dashboard:categories`)
  - `/dashboard/isbn/` (`dashboard:isbn`)
  - `/dashboard/articles/` (`dashboard:articles`)
  - `/dashboard/users/` (`dashboard:users`)
  - `/dashboard/publisher/` (`dashboard:publisher`)
  - `/dashboard/profile/` (`dashboard:profile`)
  - `/dashboard/settings/` (`dashboard:settings`)

## 7. Dependency CSS & JavaScript
- **Public**: Tailwind CSS v4 (`MainLayout.CKfR9JkY.css`), Preline UI (`hs-collapse`, `hs-dark-mode`, `hs-tab`, `hs-accordion`), Lenis smooth scroll, Google Fonts (`Cinzel Decorative` & `Dancing Script`).
- **Dashboard**: TailAdmin Tailwind CSS v4 (`style.css`), Google Font `Outfit`, Alpine.js + `$persist` + `@alpinejs/collapse` + ApexCharts + Flatpickr + jsVectorMap (`bundle.js`).

## 8. Cara Menjalankan Project
```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

## 9. Source Asli (Read-Only Reference)
- Public: `templates/source/template-public-pages`
- Dashboard: `templates/source/tailadmin-dashboard-template`
