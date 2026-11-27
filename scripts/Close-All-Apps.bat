@echo off
REM ============================================================
REM  TUTUP SEMUA APLIKASI (9router tetap berjalan)
REM  Launcher untuk Close-All-Apps.ps1
REM ============================================================
title Tutup Semua Aplikasi
color 0E

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Close-All-Apps.ps1"

if errorlevel 1 (
    echo.
    echo [ERROR] Skrip gagal dijalankan.
    pause
)
