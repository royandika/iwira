# Strategi Backup & Restore — Portal Penerbit IWIRA

Dokumen ini menetapkan prosedur pencadangan dan pemulihan untuk tiga aset kritis aplikasi:
1. **Database** (data pengguna, katalog, CMS, submission, versi, review, riwayat status, percakapan, dan log notifikasi).
2. **Private Media (`PRIVATE_MEDIA_ROOT`)** (berkas naskah buku ber-ISBN dan lampiran percakapan redaksi).
3. **Public Media (`MEDIA_ROOT`)** (sampul buku, gambar pengumuman, foto profil pengguna).

---

## 1. Jadwal & Retensi Backup

| Komponen | Frekuensi Disarankan | Retensi Minimal | Lokasi Penyimpanan Backup |
| --- | --- | --- | --- |
| Database Produksi | Harian (otomatis `02:00 WIB`) + sebelum migrasi | 30 hari harian + 12 bulan bulanan | Object Storage terenkripsi (S3/GCS/B2) terpisah dari server |
| `PRIVATE_MEDIA_ROOT` | Sinkronisasi inkremental setiap jam / harian | Mengikuti seluruh versi aktif + arsip 90 hari | Bucket privat terenkripsi (tanpa akses publik) |
| `MEDIA_ROOT` | Harian inkremental | 30 hari | Object Storage terenkripsi |
| Konfigurasi `.env` | Setiap perubahan | Disimpan di Secrets Manager terpisah | Vault / Password Manager tim |

---

## 2. Prosedur Backup

### A. Backup Database PostgreSQL (Produksi)
```bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
pg_dump -h "$DB_HOST" -U "$DB_USER" -F c -b -v -f "/var/backups/iwira/db_${TIMESTAMP}.dump" "$DB_NAME"
```

### B. Backup Database SQLite (Lokal / Staging Konsisten)
> Gunakan perintah `.backup` SQLite agar aman terhadap lock/transaksi berjalan (jangan sekadar `cp` saat server menulis).
```bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
sqlite3 /opt/iwira/db.sqlite3 ".backup '/var/backups/iwira/db_${TIMESTAMP}.sqlite3'"
```

### C. Backup Private Manuscripts & Public Media
```bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
tar -czf "/var/backups/iwira/private_media_${TIMESTAMP}.tar.gz" -C /var/iwira private_media
tar -czf "/var/backups/iwira/media_${TIMESTAMP}.tar.gz" -C /var/www/iwira media
```
Atau inkremental menggunakan `rsync` / `rclone` ke storage off-site terenkripsi.

---

## 3. Prosedur Restore & Uji Pemulihan

> Selalu uji restore secara berkala di lingkungan staging minimal 1 kali per kuartal.

```bash
# 1. Hentikan proses aplikasi (Gunicorn) sementara agar konsisten
sudo systemctl stop iwira-gunicorn

# 2. Restore Database PostgreSQL
pg_restore -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME" --clean --if-exists /var/backups/iwira/db_YYYYMMDD_HHMMSS.dump

# 3. Restore Private Media & Public Media
tar -xzf /var/backups/iwira/private_media_YYYYMMDD_HHMMSS.tar.gz -C /var/iwira
tar -xzf /var/backups/iwira/media_YYYYMMDD_HHMMSS.tar.gz -C /var/www/iwira
chown -R iwira:www-data /var/iwira/private_media /var/www/iwira/media

# 4. Verifikasi integritas migrasi & kesehatan sistem
cd /opt/iwira && source .venv/bin/activate
python manage.py check --deploy
python manage.py migrate --check

# 5. Jalankan kembali aplikasi
sudo systemctl start iwira-gunicorn
```

---

## 4. Aturan Integritas Histori Naskah

- **Dilarang** menghapus folder versi lama pada `PRIVATE_MEDIA_ROOT` secara manual selama submission masih tercatat di database (`ManuscriptVersion` bersifat append-only).
- Selalu lakukan **backup database + `PRIVATE_MEDIA_ROOT` bersamaan** sebelum menjalankan `manage.py migrate` di server produksi.
