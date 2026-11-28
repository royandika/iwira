@echo off
echo ========================================================
echo   Server Lokal Website Statis PT Iwira Media Solusi
echo ========================================================
echo.
echo Menjalankan server lokal mandiri...
echo Tekan Ctrl+C untuk menghentikan server kapan saja.
echo.

where python >nul 2>nul
if %ERRORLEVEL% equ 0 (
  echo [OK] Menjalankan server menggunakan Python di http://localhost:8080 ...
  start "" http://localhost:8080/index.html
  python -m http.server 8080
  goto end
)

where node >nul 2>nul
if %ERRORLEVEL% equ 0 (
  echo [OK] Menjalankan server menggunakan Node.js di http://localhost:8080 ...
  start "" http://localhost:8080/index.html
  npx --yes serve -p 8080 .
  goto end
)

echo [INFO] Python/Node tidak ditemukan, membuka index.html langsung di browser...
start "" "%~dp0index.html"

:end
