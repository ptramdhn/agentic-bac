# 🐍 Cara Menjalankan Proyek (Hindari `ModuleNotFoundError`)

## ❗ Masalah yang Pernah Terjadi

```
ModuleNotFoundError: No module named 'rich'
```

**Penyebab:** laptop punya **lebih dari satu instalasi Python**.

| Python | Lokasi | Punya library proyek? |
|---|---|---|
| Python sistem | `AppData\Local\Programs\Python\Python313` | ❌ **TIDAK** |
| venv proyek | `agentic-bac-tester\.venv` | ✅ **YA** |

Kalau mengetik `python main.py` biasa, Windows bisa memilih Python sistem → error.

---

## ✅ Solusi (sudah disiapkan)

### Opsi 1 — Shortcut Desktop (paling mudah)

Dobel-klik **`5. Jalankan Audit`** di Desktop.

### Opsi 2 — Launcher batch

```bat
cd "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
scripts\Run-Audit.bat --url http://localhost:3000 --preset juice --max-steps 25
```

### Opsi 3 — run.bat lama (sudah diperbaiki)

```bat
cd "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
run.bat --url http://localhost:3000 --preset juice --max-steps 25
```

### Opsi 4 — Manual dengan venv (paling eksplisit)

**PowerShell:**
```powershell
cd "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
.\.venv\Scripts\python.exe main.py --url http://localhost:3000 --preset juice --max-steps 25
```

**Atau aktifkan venv dulu:**
```powershell
cd "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
.\.venv\Scripts\Activate.ps1
python main.py --url http://localhost:3000 --preset juice --max-steps 25
```

**CMD:**
```bat
cd /d "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
.venv\Scripts\activate.bat
python main.py --url http://localhost:3000 --preset juice --max-steps 25
```

---

## 🔧 Di VS Code

Pastikan interpreter mengarah ke venv proyek:

1. Tekan **`Ctrl + Shift + P`**
2. Ketik **`Python: Select Interpreter`**
3. Pilih: **`.\.venv\Scripts\python.exe`**

Setelah itu, terminal baru di VS Code akan otomatis memakai venv.

---

## 📦 Kalau venv rusak / ingin buat ulang

```powershell
cd "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
rmdir /s /q .venv
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## ✅ Verifikasi Instalasi

```powershell
cd "D:\ADITYA PUTRA\MyProjects\agentic-bac-tester"
.\.venv\Scripts\python.exe -c "import rich, httpx, pydantic, yaml, openai, dotenv; print('semua library OK')"
```

Kalau muncul `semua library OK` → siap dipakai.

---

## 📋 Daftar Shortcut Desktop

| # | Shortcut | Fungsi |
|:-:|---|---|
| 1 | Nyalakan Juice Shop | Start lab (port 3000) |
| 2 | Nyalakan 9Router | Start gateway LLM (port 20128) |
| 3 | Stop Semua Proses | Stop Juice Shop + audit agent (9router aman) |
| 4 | Tutup Semua Aplikasi | Tutup app terbuka (9router & Hermes aman) |
| **5** | **Jalankan Audit** | **Jalankan audit (otomatis pakai venv)** |
