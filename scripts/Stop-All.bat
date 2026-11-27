@echo off
REM ============================================================
REM  HENTIKAN PROSES PROYEK (Juice Shop + audit agent)
REM  Dibuat: 2026-10-18 | Diperbarui: 2026-10-18
REM
REM  PENTING: 9router TIDAK disentuh di sini.
REM           Sesuai permintaan - 9router dimatikan manual.
REM
REM  AMAN: hanya menyasar proses yang jelas terkait proyek/lab.
REM ============================================================
title Stop Proses Proyek
color 0C

echo ============================================================
echo   HENTIKAN PROSES LATAR BELAKANG PROYEK
echo ============================================================
echo.
echo Yang akan dihentikan:
echo   1. Juice Shop     ^(node build\app.js, port 3000^)
echo   2. Audit agent    ^(python main.py / multi_run_eval.py^)
echo.
echo Yang TIDAK disentuh:
echo   - 9router         ^(dimatikan manual oleh Anda^)
echo   - Browser, Word, Excel, IDE, dll.
echo.

set /p KONFIRM="Lanjutkan? (y/n): "
if /i not "%KONFIRM%"=="y" (
    echo.
    echo Dibatalkan. Tidak ada yang dihentikan.
    timeout /t 2 >nul
    exit /b 0
)

echo.
echo ============================================================
echo   [1/2] Menghentikan Juice Shop...
echo ============================================================
REM Hentikan proses node yang menjalankan app.js (forward maupun backslash)
powershell -NoProfile -Command ^
  "$p = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'node.exe' -and ($_.CommandLine -like '*app.js*' -or $_.CommandLine -like '*build\app.js*') }; if ($p) { $p | ForEach-Object { Write-Host ('   - node PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; Write-Host '   Juice Shop (node) dihentikan.' } else { Write-Host '   (node app.js tidak berjalan)' }"

REM Tutup jendela cmd yang menjalankan Start-JuiceShop.bat (kalau masih terbuka)
powershell -NoProfile -Command ^
  "$c = Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'cmd.exe' -and $_.CommandLine -like '*Start-JuiceShop*' }; if ($c) { $c | ForEach-Object { Write-Host ('   - cmd PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; Write-Host '   Jendela Juice Shop ditutup.' }"

echo.
echo ============================================================
echo   [2/2] Menghentikan audit agent (python)...
echo ============================================================
powershell -NoProfile -Command ^
  "$p = Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*main.py*' -or $_.CommandLine -like '*multi_run_eval*' -or $_.CommandLine -like '*temperature_sweep*' }; if ($p) { $p | ForEach-Object { Write-Host ('   - PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; Write-Host '   Audit agent dihentikan.' } else { Write-Host '   (tidak berjalan)' }"

echo.
echo ============================================================
echo   VERIFIKASI
echo ============================================================
echo.
echo   Port 3000  (Juice Shop):
netstat -ano | findstr ":3000" | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (echo      MASIH AKTIF - cek manual) else (echo      BEBAS)
echo.
echo   Port 20128 (9router):
netstat -ano | findstr ":20128" | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (echo      TETAP BERJALAN - tidak disentuh) else (echo      tidak berjalan)
echo.
echo ============================================================
echo   SELESAI.
echo ============================================================
echo.
echo Tekan tombol apa saja untuk menutup.
pause >nul
