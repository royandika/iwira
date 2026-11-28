# Panduan Deployment Production — Portal Penerbit IWIRA

Dokumen ini menjelaskan langkah konfigurasi, migrasi, penyajian file statis, dan pengamanan environment produksi untuk **Sistem Informasi Penerbit Iwira** (`Django 6.1.3`).

---

## 1. Prasyarat Server Produksi

- **Python**: `>= 3.12` (menggunakan `venv` terisolasi).
- **Database**: PostgreSQL `14+` direkomendasikan untuk produksi (atau SQLite untuk skala kecil/staging).
- **WSGI/ASGI Server**: `gunicorn` di belakang reverse proxy HTTPS (`Nginx` atau `Caddy`).
- **SMTP Server**: Layanan SMTP produksi aktif untuk verifikasi email akun dan notifikasi workflow.

---

## 2. Environment Variables Produksi

Salin [`.env.example`](file:///C:/laragon/www/iwira/.env.example) menjadi `.env` di server (jangan pernah commit `.env` atau `.dev_secret_key` ke Git). Variabel wajib ketika `DJANGO_DEBUG=False`:

| Variabel | Contoh Nilai Produksi | Keterangan |
| --- | --- | --- |
| `DJANGO_DEBUG` | `False` | Wajib `False` di produksi |
| `DJANGO_SECRET_KEY` | String acak min. 50 karakter | Wajib diisi; aplikasi menolak boot jika kosong saat `DEBUG=False` |
| `DJANGO_ALLOWED_HOSTS` | `iwiramediasolusi.web.id,www.iwiramediasolusi.web.id` | Daftar domain valid |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://iwiramediasolusi.web.id,https://www.iwiramediasolusi.web.id` | Origin HTTPS tepercaya |
| `DB_ENGINE` | `django.db.backends.postgresql` | Backend database produksi |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Kredensial DB | Kredensial koneksi PostgreSQL |
| `STATIC_ROOT` | `/var/www/iwira/staticfiles` | Target `collectstatic` untuk Nginx |
| `MEDIA_ROOT` | `/var/www/iwira/media` | Media publik (sampul buku, avatar) |
| `PRIVATE_MEDIA_ROOT` | `/var/iwira/private_media` | **Di luar web root Nginx** — menyimpan naskah & lampiran privat |
| `DJANGO_EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` | Backend SMTP produksi |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Kredensial SMTP | Konfigurasi pengiriman email |
| `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SESSION_COOKIE_SECURE`, `DJANGO_CSRF_COOKIE_SECURE` | `True` | Otomatis `True` ketika `DJANGO_DEBUG=False` |
| `DJANGO_SECURE_HSTS_SECONDS` | `31536000` | HSTS 1 tahun saat situs sudah full HTTPS |

---

## 3. Langkah Deployment

```bash
# 1. Buat virtualenv & pasang dependensi
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install gunicorn psycopg[binary]

# 2. Pastikan direktori penyimpanan ada dan memiliki izin tulis untuk user service
mkdir -p /var/www/iwira/staticfiles /var/www/iwira/media /var/iwira/private_media
chmod 750 /var/iwira/private_media

# 3. Validasi konfigurasi deploy Django
python manage.py check --deploy

# 4. Jalankan migrasi & kumpulkan file statis
python manage.py migrate --noinput
python manage.py collectstatic --noinput

# 5. Sinkronkan grup peran & izin RBAC
python manage.py shell -c "from apps.accounts.permissions import ensure_role_groups; ensure_role_groups()"
```

---

## 4. Menjalankan Gunicorn & Reverse Proxy Nginx

### Contoh Service Systemd (`gunicorn`)
```ini
[Unit]
Description=Iwira Publishing Portal (Gunicorn)
After=network.target

[Service]
User=iwira
Group=www-data
WorkingDirectory=/opt/iwira
EnvironmentFile=/opt/iwira/.env
ExecStart=/opt/iwira/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3 --timeout 60
Restart=always

[Install]
WantedBy=multi-user.target
```

### Contoh Blok Server Nginx
> **KRITIS**: Jangan pernah membuat blok `location` di Nginx yang mengarah ke `PRIVATE_MEDIA_ROOT` (`/var/iwira/private_media`). Seluruh naskah (`ManuscriptVersion`) dan lampiran (`MessageAttachment`) wajib dilayani hanya oleh view Django yang terotorisasi (`dashboard:download_manuscript` dan `dashboard:download_attachment`).

```nginx
server {
    listen 443 ssl http2;
    server_name iwiramediasolusi.web.id www.iwiramediasolusi.web.id;

    client_max_body_size 25M;

    location /static/ {
        alias /var/www/iwira/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    location /media/ {
        alias /var/www/iwira/media/;
        expires 7d;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
