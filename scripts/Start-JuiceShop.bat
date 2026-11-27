@echo off
REM ============================================================
REM  Nyalakan OWASP Juice Shop (target lab skripsi)
REM  Dibuat: 2026-10-18
REM ============================================================
title Juice Shop - localhost:3000
color 0A

set "JUICE_DIR=D:\ADITYA PUTRA\MyProjects\juice-shop\juice-shop_20.2.0"

echo ============================================================
echo   MENYALAKAN OWASP JUICE SHOP
echo ============================================================
echo.

if not exist "%JUICE_DIR%\build\app.js" (
    echo [ERROR] Folder Juice Shop tidak ditemukan:
    echo         %JUICE_DIR%
    echo.
    pause
    exit /b 1
)

REM Cek apakah port 3000 sudah dipakai
netstat -ano | findstr ":3000" | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (
    echo [INFO] Juice Shop SUDAH BERJALAN di port 3000.
    echo        Membuka browser...
    timeout /t 2 >nul
    start http://localhost:3000
    echo.
    echo Tekan tombol apa saja untuk menutup jendela ini
    echo ^(Juice Shop tetap berjalan di jendela lain^).
    pause >nul
    exit /b 0
)

echo [1/2] Masuk ke folder Juice Shop...
cd /d "%JUICE_DIR%"

echo [2/2] Menjalankan server ^(butuh ~30 detik^)...
echo.
echo ============================================================
echo   TUNGGU sampai muncul: "Server listening on port 3000"
echo   Lalu buka: http://localhost:3000
echo.
echo   JANGAN TUTUP JENDELA INI selama pengujian.
echo   Untuk mematikan: tutup jendela ini atau Ctrl+C
echo ============================================================
echo.

timeout /t 3 >nul
start "" http://localhost:3000
node build\app.js

echo.
echo ============================================================
echo   Juice Shop BERHENTI.
echo ============================================================
pause
