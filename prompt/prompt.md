Saya sedang memperbaiki deployment aplikasi Django project ini ke Vercel.

Deployment Vercel gagal pada tahap parsing requirements.txt dengan error:

[PYTHON_REQUIREMENTS_PARSE_ERROR]
could not parse requirements.txt:
Unexpected '﻿', expected '-c', '-e', '-r' or the start of a requirement
at /vercel/path0/requirements.txt:1:1

Log menunjukkan karakter BOM UTF-8 berada sebelum dependency pertama:

﻿asgiref==3.13.0

Tugas Anda:

1. Periksa file requirements.txt yang ada di project ini.
2. Pastikan file tersebut menggunakan UTF-8 TANPA BOM.
3. Hilangkan UTF-8 BOM jika ditemukan.
4. Jangan mengubah versi atau daftar dependency yang sudah ada hanya untuk mengatasi masalah ini.
5. Pastikan isi requirements.txt tetap valid untuk deployment Django ke Vercel.
6. Periksa secara binary/byte-level jika diperlukan untuk memastikan tiga byte BOM EF BB BF tidak lagi berada di awal file.
7. Setelah memperbaiki file, tampilkan isi final requirements.txt.
8. Jangan melakukan perubahan lain pada source code, Django settings, database, atau konfigurasi Vercel kecuali memang diperlukan untuk error ini.
9. Jangan membuat file baru yang tidak diperlukan.

Setelah selesai, berikan:
- file yang diubah
- masalah yang ditemukan
- perubahan yang dilakukan
- hasil verifikasi encoding
- perintah git yang perlu saya jalankan untuk commit dan push.

Jangan langsung melakukan git commit atau git push. Saya akan melakukannya sendiri.