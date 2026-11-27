# Setup RDP untuk menjalankan sweep agentic-bac-tester

Target: begitu RDP siap, tinggal ikuti urutan ini. Sekali jalan, paginya baca
`data\temperature_sweep_shuffled\MORNING_REPORT.md`.

## Spesifikasi RDP yang dipesan
RAM 8 GB, SSD 80 GB, OS Windows 10 Pro / Server 2019+. Cukup — bottleneck project ini
adalah latency LLM (opus-5), bukan CPU/RAM. RDP cepat **tidak** mempercepat sweep; gunanya
sweep bisa jalan 24/7 tanpa menunggui laptop.

## Langkah pasang (sekali saja)
1. **Install prasyarat:** Node.js LTS, Python 3.11+, Git, VSCode, Claude Desktop.
2. **Copy folder project** `agentic-bac-tester` ke RDP (skill + script sudah ikut di dalamnya).
3. **Copy / install Juice Shop** (`juice-shop_20.2.0`). Catat path-nya.
4. **Sesuaikan `restart_target.sh`** → ganti `JUICE_DIR` ke path Juice Shop di RDP.
   (Di laptop: `/d/ADITYA PUTRA/MyProjects/juice-shop/juice-shop_20.2.0`.)
   `restart_target.bat` memanggil Git Bash by full path — pastikan Git terpasang di lokasi
   default, atau sesuaikan path `bash.exe` di dalam `.bat`.
5. **Buat venv + dependency:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```
6. **Pasang & login 9router**, pastikan hidup di `http://localhost:20128`. Cek langganan
   opus-5 bisa dipakai dari IP server Indonesia itu.

## Menjalankan sweep (tiap kali butuh)
1. Nyalakan **9router** (wajib) dan **Juice Shop** (`http://localhost:3000`).
2. Dari folder project, pilih salah satu:

   **Full (~4 jam, untuk validasi/thesis):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run_sweep_overnight.ps1
   ```

   **Quick (~50 mnt, iterasi harian):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run_sweep_overnight.ps1 -Runs 1 -OutDir data\quick_sweep
   ```
3. Tinggal/disconnect RDP. Pagi hari buka `MORNING_REPORT.md` di OutDir.

## Lewat Claude Code (otomatis dipantau)
Buka Claude Code di folder project, lalu: **`/run-sweep`** (atau bilang "jalankan sweep
semalaman"). Skill akan cek prasyarat, jalankan di background, dan ringkas laporan paginya.

## Kalau sweep berhenti di tengah
Biasanya API `Request timed out` → 1 run di-exclude, sweep lanjut. Laporan tetap dibuat dari
data parsial; cek baris "Total run tercatat" di `MORNING_REPORT.md`.
