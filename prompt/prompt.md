Sekarang lakukan audit deployment Django project ini untuk Vercel.

Tujuan utama: memastikan project dapat di-build dan dijalankan oleh Vercel tanpa melakukan refactoring yang tidak diperlukan.

Periksa secara sistematis:

1. requirements.txt
   - encoding harus UTF-8 tanpa BOM
   - semua dependency harus valid
   - tidak ada dependency yang hanya diperlukan untuk development jika tidak diperlukan production

2. Versi Python
   - identifikasi versi Python yang digunakan project secara lokal
   - periksa apakah versi tersebut kompatibel dengan Vercel
   - jika belum dipin, rekomendasikan cara paling aman untuk menentukan versi Python deployment
   - jangan mengubah versi Python tanpa alasan dan tanpa menjelaskan dampaknya

3. Struktur Django
   - lokasi manage.py
   - Django project package
   - settings.py
   - wsgi.py
   - asgi.py
   - pastikan Vercel dapat menemukan aplikasi Django

4. Django settings production
   - SECRET_KEY
   - DEBUG
   - ALLOWED_HOSTS
   - CSRF_TRUSTED_ORIGINS
   - STATIC_URL
   - STATIC_ROOT
   - konfigurasi database
   - environment variables

5. Static files
   - periksa apakah collectstatic dapat dijalankan
   - identifikasi masalah static files yang mungkin muncul setelah requirements.txt berhasil diperbaiki

6. Database
   - identifikasi database yang digunakan
   - jelaskan apakah database tersebut cocok untuk production di Vercel
   - jangan mengganti database sekarang tanpa instruksi saya

7. Vercel configuration
   - periksa vercel.json jika ada
   - periksa apakah konfigurasi tersebut masih diperlukan
   - jangan membuat konfigurasi tambahan jika Vercel sudah dapat mendeteksi Django secara otomatis

8. Deployment readiness
   - jalankan pemeriksaan lokal yang aman jika memungkinkan
   - gunakan virtual environment yang sesuai
   - jalankan pip install -r requirements.txt atau pemeriksaan dependency yang relevan
   - jalankan python manage.py check jika environment memungkinkan

PENTING:
- Jangan melakukan perubahan kode secara otomatis pada tahap audit.
- Jangan melakukan git commit/push.
- Jangan menghapus file.
- Jangan mengganti framework atau dependency.
- Jika menemukan masalah, tampilkan:
  MASALAH
  PENYEBAB
  DAMPAK
  SOLUSI YANG DISARANKAN

Setelah audit selesai, buat daftar perubahan yang benar-benar diperlukan untuk deployment Vercel, diurutkan berdasarkan prioritas.