@echo off
title Agentic BAC Tester - Aditya Putra Ramadhan (11230910000016)
cd /d "%~dp0"

REM Pakai venv proyek agar library (rich, httpx, dll) selalu tersedia.
REM Tanpa ini, "python" bisa menunjuk instalasi lain -> ModuleNotFoundError.
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [SETUP] Membuat virtual environment...
    python -m venv .venv
    "%PY%" -m pip install --upgrade pip --quiet
    "%PY%" -m pip install -r requirements.txt --quiet
)

"%PY%" main.py %*
pause