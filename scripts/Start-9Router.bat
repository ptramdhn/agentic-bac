@echo off
REM ============================================================
REM  Nyalakan 9router (LLM Gateway) - port 20128
REM  Dibuat: 2026-10-18
REM ============================================================
title 9router - LLM Gateway :20128
color 0B

echo ============================================================
echo   MENYALAKAN 9ROUTER (LLM Gateway)
echo ============================================================
echo.

REM Cek apakah port 20128 sudah dipakai
netstat -ano | findstr ":20128" | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (
    echo [INFO] 9router SUDAH BERJALAN di port 20128.
    echo        Membuka dashboard...
    timeout /t 2 >nul
    start http://localhost:20128
    echo.
    echo Tekan tombol apa saja untuk menutup jendela ini.
    pause >nul
    exit /b 0
)

set "NODE_DIR=C:\laragon\bin\nodejs\node-v24.6.0"
set "NINEROUTER=%NODE_DIR%\9router.cmd"

if not exist "%NINEROUTER%" (
    echo [ERROR] 9router tidak ditemukan di:
    echo         %NINEROUTER%
    echo.
    echo Mencari lokasi alternatif...
    where 9router 2>nul
    if errorlevel 1 (
        echo [ERROR] 9router tidak ada di PATH. Pastikan Laragon/Node.js terpasang.
        pause
        exit /b 1
    )
    set "NINEROUTER=9router"
)

echo [1/2] Menjalankan 9router dalam mode tray ^(background^)...
echo.

REM -t = tray mode (jalan di background, ada ikon di system tray)
REM -n = jangan buka browser otomatis
call "%NINEROUTER%" -t -n --skip-update

echo.
echo [2/2] Menunggu server siap ^(maks 20 detik^)...
set /a tries=0
:waitloop
timeout /t 2 >nul
netstat -ano | findstr ":20128" | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 goto ready
set /a tries+=1
if %tries% lss 10 goto waitloop
echo [WARN] Port 20128 belum terdeteksi. Cek ikon 9router di system tray.
goto done

:ready
echo.
echo ============================================================
echo   9ROUTER SIAP di http://localhost:20128
echo   Ikon tersedia di system tray (pojok kanan bawah).
echo ============================================================
start "" http://localhost:20128

:done
echo.
echo Tekan tombol apa saja untuk menutup jendela ini
echo ^(9router tetap berjalan di background^).
pause >nul
