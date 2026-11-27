@echo off
REM ============================================================
REM  Jalankan Agentic BAC Tester (pakai venv proyek)
REM  Dibuat: 2026-10-18
REM
REM  Kenapa perlu ini?
REM  Laptop punya >1 instalasi Python. Kalau dipanggil "python"
REM  biasa, bisa memakai Python yang TIDAK punya library proyek
REM  (rich, httpx, dll) -> ModuleNotFoundError.
REM  Skrip ini memastikan memakai .venv proyek.
REM ============================================================
setlocal
cd /d "%~dp0.."

set "PY=%CD%\.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo ============================================================
    echo   [SETUP] Virtual environment belum ada. Membuat...
    echo ============================================================
    echo.
    where python >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Python tidak ditemukan di PATH.
        echo         Install Python 3.10+ lalu jalankan lagi.
        pause
        exit /b 1
    )
    python -m venv .venv
    if not exist "%PY%" (
        echo [ERROR] Gagal membuat venv.
        pause
        exit /b 1
    )
    echo [SETUP] Menginstal dependencies...
    "%PY%" -m pip install --upgrade pip --quiet
    "%PY%" -m pip install -r requirements.txt --quiet
    echo [SETUP] Selesai.
    echo.
)

REM Kalau tidak ada argumen, tampilkan bantuan
if "%~1"=="" (
    echo ============================================================
    echo   AGENTIC BAC TESTER
    echo ============================================================
    echo.
    echo Contoh pemakaian:
    echo.
    echo   Audit Juice Shop:
    echo     run.bat --url http://localhost:3000 --preset juice --max-steps 25
    echo.
    echo   Audit Caido Labs:
    echo     run.bat --url https://labs.cai.do --preset caido --allow-external --max-steps 30
    echo.
    echo   Mode wizard:
    echo     run.bat
    echo.
    "%PY%" main.py --help
    echo.
    pause
    exit /b 0
)

"%PY%" main.py %*

if errorlevel 1 (
    echo.
    echo ============================================================
    echo   [ERROR] Program berhenti dengan kode error.
    echo ============================================================
    pause
)
endlocal
