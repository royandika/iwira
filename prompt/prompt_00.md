# TASK: Integrate Static Web Templates into Django

Tujuan utama:
Mengintegrasikan dua template web statis yang sudah tersedia ke dalam project Django dengan mempertahankan desain, visual identity, komponen UI, tipografi, layout, responsive behavior, dan struktur visual aslinya semaksimal mungkin.

JANGAN mengubah, memindahkan, menghapus, me-rename, atau menimpa file/folder sumber asli.

==================================================
1. SUMBER TEMPLATE
==================================================

Terdapat dua sumber template statis:

PUBLIC TEMPLATE:
C:\laragon\www\iwira\templates\source\template-public-pages

DASHBOARD TEMPLATE:
C:\laragon\www\iwira\templates\source\tailadmin-dashboard-template

Keduanya adalah SOURCE OF TRUTH untuk desain UI.

Template PUBLIC digunakan untuk:
- Homepage
- Halaman informasi penerbit
- Daftar buku
- Detail buku
- Daftar penulis
- Detail penulis
- Artikel/berita
- Halaman kontak
- Halaman publik lainnya
- Seluruh halaman yang tidak membutuhkan autentikasi

Template DASHBOARD digunakan untuk:
- Login
- Logout
- Dashboard
- Manajemen buku
- Manajemen penulis
- Manajemen kategori
- Manajemen ISBN
- Manajemen artikel
- Manajemen pengguna
- Manajemen data penerbit
- Pengaturan
- Halaman administrasi lainnya
- Seluruh halaman yang membutuhkan autentikasi

==================================================
2. ATURAN PALING PENTING: JANGAN SENTUH SOURCE
==================================================

JANGAN melakukan perubahan apa pun terhadap:

C:\laragon\www\iwira\templates\source\template-public-pages

dan

C:\laragon\www\iwira\templates\source\tailadmin-dashboard-template

Jangan:
- edit
- delete
- rename
- move
- overwrite
- minify
- format ulang
- mengganti nama file
- mengganti isi file

Anggap kedua folder tersebut sebagai READ-ONLY reference/source.

Jika diperlukan file untuk Django, COPY file tersebut ke lokasi Django yang sesuai.

Jangan menggunakan source folder sebagai lokasi runtime Django.

==================================================
3. LANGKAH PERTAMA: ANALISIS TEMPLATE
==================================================

Sebelum membuat atau mengubah kode Django, lakukan analisis menyeluruh terhadap kedua template.

Jangan langsung melakukan implementasi.

Pelajari terlebih dahulu:

PUBLIC TEMPLATE:
- struktur folder
- seluruh file HTML
- CSS
- JavaScript
- images
- icons
- fonts
- plugins/library
- komponen reusable
- navbar
- header
- footer
- sidebar jika ada
- hero section
- card
- table
- form
- button
- modal
- alert
- pagination
- breadcrumb
- dropdown
- tabs
- accordion
- responsive layout
- mobile navigation
- dark/light mode jika tersedia
- seluruh halaman yang tersedia

DASHBOARD TEMPLATE:
- struktur folder
- layout utama
- sidebar
- topbar/header
- dashboard cards
- charts
- tables
- forms
- buttons
- dropdown
- modal
- notification
- authentication page
- profile
- pagination
- responsive behavior
- dark/light mode
- icon system
- font system
- JavaScript behavior
- reusable components

Identifikasi dependency setiap template.

Contoh:
- Bootstrap
- Tailwind CSS
- Alpine.js
- Chart.js
- ApexCharts
- Font Awesome
- Lucide
- Material Icons
- custom JavaScript
- custom CSS
- font eksternal
- plugin lainnya

Jangan berasumsi teknologi yang digunakan. Periksa source code aktual.

==================================================
4. BUAT HASIL ANALISIS INTERNAL
==================================================

Setelah analisis, tentukan:

A. Design system PUBLIC
- primary color
- secondary color
- background
- text color
- heading color
- border
- shadow
- radius
- spacing
- typography
- font family
- font weights
- heading sizes
- body size
- line height
- responsive breakpoints

B. Design system DASHBOARD
- color palette
- typography
- sidebar
- header
- card
- table
- form
- button
- alert
- modal
- spacing
- responsive behavior
- icon system

C. Reusable components

Kelompokkan komponen yang harus menjadi Django template partial/component.

Contoh:

PUBLIC:
templates/
    public/
        base.html
        partials/
            navbar.html
            footer.html
            breadcrumbs.html
            pagination.html
            alerts.html
        components/
            book-card.html
            author-card.html
            article-card.html

DASHBOARD:
templates/
    dashboard/
        base.html
        partials/
            sidebar.html
            header.html
            breadcrumbs.html
            footer.html
            alerts.html
        components/
            stat-card.html
            data-table.html
            form-field.html
            modal.html

Struktur tersebut hanya contoh.
Sesuaikan dengan struktur project dan template aktual setelah dianalisis.

==================================================
5. STRATEGI COPY FILE
==================================================

Semua asset yang diperlukan Django harus disalin dari source ke lokasi Django yang sesuai.

Contoh struktur ideal:

project_root/
│
├── manage.py
│
├── config/
│
├── apps/
│
├── templates/
│   ├── public/
│   │   ├── base.html
│   │   ├── pages/
│   │   ├── partials/
│   │   └── components/
│   │
│   └── dashboard/
│       ├── base.html
│       ├── pages/
│       ├── partials/
│       └── components/
│
├── static/
│   ├── public/
│   │   ├── css/
│   │   ├── js/
│   │   ├── images/
│   │   ├── icons/
│   │   └── fonts/
│   │
│   └── dashboard/
│       ├── css/
│       ├── js/
│       ├── images/
│       ├── icons/
│       └── fonts/
│
└── ...

Tetapi JANGAN memaksakan struktur tersebut jika struktur project Django yang sudah ada memiliki struktur yang lebih baik.

Gunakan struktur yang:
- clean
- maintainable
- scalable
- mengikuti best practice Django
- memisahkan public dan dashboard
- mencegah konflik asset
- mudah dikembangkan

==================================================
6. DJANGO STATIC FILES
==================================================

Sesuaikan integrasi dengan mekanisme static files Django.

Pastikan template menggunakan:

{% load static %}

dan asset menggunakan:

{% static '...' %}

Jangan menggunakan path Windows seperti:

C:\laragon\www\iwira\...

di dalam template Django.

Jangan menggunakan absolute filesystem path.

Jangan menggunakan hardcoded URL untuk asset jika seharusnya menggunakan Django static system.

Contoh:

<link rel="stylesheet" href="{% static 'public/css/style.css' %}">

<script src="{% static 'public/js/app.js' %}"></script>

<img src="{% static 'public/images/logo.png' %}" alt="...">

Sesuaikan path dengan struktur aktual.

==================================================
7. KONVERSI HTML → DJANGO TEMPLATE
==================================================

Konversikan HTML statis menjadi Django Templates dengan benar.

Pertahankan markup, class CSS, struktur DOM, dan visual behavior sebisa mungkin.

Jangan melakukan redesign.

Jangan mengganti framework CSS hanya karena menurut Anda framework lain lebih baik.

Jika template menggunakan Tailwind, pertahankan Tailwind.

Jika template menggunakan Bootstrap, pertahankan Bootstrap.

Jika template menggunakan custom CSS, pertahankan custom CSS.

Jika template menggunakan JavaScript tertentu, pertahankan JavaScript tersebut kecuali terdapat konflik nyata dengan Django.

Pisahkan layout reusable menggunakan:

{% extends %}

{% block %}

{% include %}

Gunakan inheritance Django secara proper.

Contoh konsep:

base.html
    ↓
page.html
    ↓
components/includes

Jangan menduplikasi navbar/footer/sidebar di setiap halaman jika dapat dibuat reusable.

==================================================
8. PUBLIC TEMPLATE
==================================================

Template PUBLIC harus menjadi dasar seluruh tampilan halaman publik.

Jangan membuat desain baru.

Jangan mengganti:
- warna
- font
- typography
- spacing
- ukuran komponen
- bentuk button
- card
- navbar
- footer
- layout
- responsive behavior

kecuali memang diperlukan untuk integrasi Django.

Tujuannya adalah:

STATIC PUBLIC TEMPLATE
        ↓
DJANGO PUBLIC TEMPLATE
        ↓
DESAIN TETAP SAMA

Dynamic content nantinya akan masuk ke dalam struktur visual yang sudah tersedia.

Contoh:

{% for book in books %}
    ...
{% endfor %}

Tetapi class, markup dan styling asli template harus dipertahankan sebanyak mungkin.

==================================================
9. DASHBOARD TEMPLATE
==================================================

Gunakan TailAdmin static template sebagai basis visual dashboard.

Pertahankan:
- sidebar
- top navigation
- dashboard cards
- table
- form
- button
- modal
- notification
- chart
- typography
- icon
- spacing
- responsive behavior
- dark mode jika tersedia

Login page juga harus menggunakan visual style yang konsisten dengan dashboard template.

Jangan membuat dashboard dengan Bootstrap/AdminLTE/template lain.

==================================================
10. AUTHENTICATION
==================================================

Gunakan authentication Django.

Jangan membuat sistem login custom jika Django authentication sudah dapat digunakan.

Dashboard harus protected.

Gunakan:

@login_required

atau mekanisme authentication Django yang sesuai.

User yang belum login tidak boleh mengakses dashboard.

Setelah login:
redirect ke dashboard.

Setelah logout:
redirect ke halaman publik atau login sesuai struktur aplikasi.

Jangan membangun authentication hanya menggunakan JavaScript/localStorage.

==================================================
11. DATABASE DAN MODEL
==================================================

Untuk tahap integrasi template ini, jangan membuat model database secara berlebihan jika belum diperlukan.

Prioritas tahap ini adalah:

STATIC TEMPLATE
        ↓
DJANGO TEMPLATE
        ↓
STATIC ASSET
        ↓
URL/VIEW
        ↓
AUTHENTICATION
        ↓
BASIC DYNAMIC DATA

Pisahkan concern UI dan business logic.

Jangan memasukkan business logic kompleks ke HTML template.

==================================================
12. FORM
==================================================

Pelajari form asli dari template.

Pastikan Django Form / ModelForm nantinya dapat menggunakan desain form asli.

Pertahankan:
- label
- input
- textarea
- select
- checkbox
- radio
- validation state
- error state
- success state
- helper text
- button
- spacing

Jangan membuat form Django terlihat seperti form default Django.

Jika diperlukan, gunakan widget attributes untuk mempertahankan class CSS dari template.

Contoh konsep:

forms.py
    ↓
widget attrs
    ↓
HTML
    ↓
CSS template

==================================================
13. TABLE
==================================================

Pelajari tabel dari template dashboard.

Pertahankan:
- header
- row
- column spacing
- border
- typography
- hover
- responsive behavior
- action buttons
- badge/status
- pagination
- empty state

Jika nantinya digunakan untuk CRUD, desain tabel harus tetap konsisten dengan template asli.

==================================================
14. FONT DAN TYPOGRAPHY
==================================================

Ini sangat penting.

Jangan mengganti font hanya karena Django membutuhkan konfigurasi berbeda.

Identifikasi:
- font family
- font source
- font weights
- font files
- heading typography
- body typography
- button typography
- table typography

Jika font merupakan local font:
copy font ke static Django.

Jika menggunakan external font:
pertahankan mekanisme aslinya jika aman dan sesuai.

Jangan mengganti typography tanpa alasan teknis.

==================================================
15. JAVASCRIPT
==================================================

Audit seluruh JavaScript dari kedua template.

Identifikasi:
- dependency
- initialization
- DOM selector
- event listener
- modal
- dropdown
- sidebar
- chart
- carousel
- mobile navigation
- dark mode
- validation
- notification

Copy asset JavaScript yang diperlukan.

Pastikan script berjalan setelah dikonversi ke Django.

Jangan menghapus JavaScript hanya karena tidak digunakan pada halaman pertama.

Jika terdapat path asset hardcoded, sesuaikan dengan Django static system.

==================================================
16. CSS
==================================================

Pertahankan CSS asli.

Jangan melakukan global rewrite CSS.

Jangan membuat CSS baru yang menimpa CSS asli tanpa alasan.

Jika terdapat konflik antara public dan dashboard:
- gunakan namespace/static path terpisah
- gunakan asset terpisah
- gunakan layout terpisah

Jangan mencampurkan CSS public dan dashboard secara tidak perlu.

==================================================
17. RESPONSIVE DESIGN
==================================================

Template harus tetap responsive.

Uji minimal:
- desktop
- laptop
- tablet
- mobile

Periksa:
- navbar
- sidebar
- table
- card
- form
- modal
- typography
- image
- spacing
- overflow

Jangan mengorbankan responsive behavior hanya demi membuat template bekerja di desktop.

==================================================
18. URL DAN VIEW
==================================================

Pisahkan URL public dan dashboard secara jelas.

Konsep:

/                  → public
/books/            → public
/books/<slug>/     → public
/auth/login/       → login
/dashboard/        → dashboard
/dashboard/books/  → dashboard CRUD

Tetapi sesuaikan dengan struktur project yang sudah ada.

Gunakan named URL Django.

Template sebaiknya menggunakan:

{% url '...' %}

bukan hardcoded URL.

==================================================
19. JANGAN MERUSAK PROJECT YANG SUDAH ADA
==================================================

Sebelum mengubah file existing:

1. Inspect project.
2. Identifikasi settings.
3. Identifikasi apps.
4. Identifikasi existing URLs.
5. Identifikasi existing views.
6. Identifikasi existing templates.
7. Identifikasi existing static configuration.
8. Identifikasi database configuration.

Jangan mengganti konfigurasi yang sudah benar hanya karena memiliki pendekatan berbeda.

Jika terdapat existing implementation yang relevan, integrasikan dengan implementation tersebut.

==================================================
20. IMPLEMENTASI BERTAHAP
==================================================

Kerjakan dengan urutan:

PHASE 1
Audit project Django.

PHASE 2
Audit public static template.

PHASE 3
Audit TailAdmin dashboard template.

PHASE 4
Buat strategi struktur templates/static.

PHASE 5
COPY assets dari source.

PHASE 6
Buat public base template.

PHASE 7
Buat dashboard base template.

PHASE 8
Integrasikan public pages.

PHASE 9
Integrasikan authentication pages.

PHASE 10
Integrasikan dashboard pages.

PHASE 11
Integrasikan reusable components.

PHASE 12
Integrasikan Django static files.

PHASE 13
Integrasikan URL dan views.

PHASE 14
Test rendering.

PHASE 15
Perbaiki asset path, CSS, JavaScript, font, responsive layout, dan template inheritance.

==================================================
21. VALIDASI VISUAL
==================================================

Setelah implementasi, jangan hanya memastikan tidak ada error Django.

Lakukan visual comparison antara:

SOURCE STATIC TEMPLATE
vs
DJANGO IMPLEMENTATION

Periksa secara khusus:

- logo
- font
- warna
- navbar
- header
- footer
- sidebar
- card
- button
- table
- form
- icon
- image
- spacing
- typography
- border radius
- shadow
- responsive behavior

Jika terdapat perbedaan visual yang tidak diperlukan, perbaiki.

Target:

Django version ≈ original static template

bukan:

Django version = redesign.

==================================================
22. ERROR HANDLING
==================================================

Jika menemukan masalah seperti:
- asset missing
- broken CSS
- broken JavaScript
- template inheritance error
- invalid Django template syntax
- static URL error
- duplicate CSS
- duplicate JS
- missing font
- broken image
- incorrect relative path

diagnosis penyebabnya terlebih dahulu.

Jangan melakukan workaround yang merusak struktur template.

==================================================
23. SECURITY
==================================================

Jangan menonaktifkan Django security hanya agar template bekerja.

Jangan:
- disable CSRF
- disable authentication
- hardcode password
- hardcode secret key
- expose sensitive settings
- menggunakan localStorage sebagai authentication
- menaruh credential di template

Gunakan mekanisme keamanan Django secara normal.

==================================================
24. DOKUMENTASI
==================================================

Setelah selesai, buat dokumentasi singkat yang menjelaskan:

1. Struktur template Django yang dibuat.
2. Lokasi static assets public.
3. Lokasi static assets dashboard.
4. Base template public.
5. Base template dashboard.
6. Reusable components.
7. URL public.
8. URL authentication.
9. URL dashboard.
10. Dependency JavaScript/CSS.
11. Cara menjalankan project.
12. File source asli yang digunakan sebagai reference.

Jangan menyalin source template kembali ke folder source.

==================================================
25. ATURAN FINAL
==================================================

Prioritas utama:

1. SOURCE TEMPLATE ASLI TIDAK BOLEH BERUBAH.
2. SOURCE TEMPLATE TIDAK BOLEH DIHAPUS.
3. SOURCE TEMPLATE TIDAK BOLEH DIPINDAHKAN.
4. SOURCE TEMPLATE TIDAK BOLEH DITIMPA.
5. Semua integrasi dilakukan melalui COPY.
6. Django menjadi runtime application.
7. Public dan dashboard harus memiliki design system masing-masing.
8. Public menggunakan template-public-pages.
9. Dashboard menggunakan tailadmin-dashboard-template.
10. Jangan melakukan redesign.
11. Jangan mengganti framework CSS.
12. Jangan mengganti font tanpa alasan.
13. Jangan menghilangkan komponen visual.
14. Gunakan Django Template inheritance.
15. Gunakan Django static files.
16. Gunakan named URL.
17. Gunakan Django authentication.
18. Pertahankan responsive behavior.
19. Pastikan template mudah dikembangkan untuk CRUD berikutnya.
20. Source asli harus tetap utuh sebagai reference/master template.

Sebelum selesai, tampilkan ringkasan:

- file/folder baru yang dibuat
- file existing yang diubah
- asset yang dicopy
- base template yang dibuat
- component yang dibuat
- URL yang ditambahkan
- dependency yang ditemukan
- masalah yang ditemukan
- solusi yang diterapkan
- hasil validasi

Jangan mengklaim implementasi selesai jika masih terdapat broken asset, template error, atau halaman utama tidak dapat dirender.