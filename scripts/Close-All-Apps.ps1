# ============================================================
#  TUTUP SEMUA APLIKASI (kecuali 9router)
#  Dibuat: 2026-10-18
#
#  CARA KERJA:
#   1. Menampilkan daftar aplikasi yang akan ditutup
#   2. Minta konfirmasi (y/n)
#   3. Menutup dengan SOPAN (CloseMainWindow) -> aplikasi bisa
#      menampilkan dialog "Simpan perubahan?" bila ada file belum disimpan
#   4. Menunggu 8 detik, lalu melaporkan sisa yang masih terbuka
#   5. Tanya apakah mau paksa tutup (opsional)
#
#  YANG TIDAK DISENTUH:
#   - 9router (sesuai permintaan: dimatikan manual)
#   - Hermes (aplikasi chat ini - kalau ditutup sesi berakhir)
#   - Proses sistem Windows (explorer, taskbar, input, dll)
# ============================================================

$ErrorActionPreference = 'SilentlyContinue'

# --- Proses sistem / shell yang TIDAK boleh ditutup -------------------
$systemNames = @(
    'explorer','TextInputHost','ApplicationFrameHost','ShellExperienceHost',
    'StartMenuExperienceHost','SearchHost','SearchApp','SystemSettings',
    'LockApp','dwm','winlogon','csrss','services','lsass','svchost',
    'RuntimeBroker','backgroundTaskHost','Widgets','WidgetService',
    'YourPhone','PhoneExperienceHost','SecurityHealthSystray',
    'taskhostw','ctfmon','sihost','fontdrvhost','conhost','WUDFHost',
    'audiodg','spoolsv','SearchIndexer','dllhost','Registry',
    'MsMpEng','NisSrv','SecurityHealthService','smss','wininit',
    'OfficeClickToRun','MicrosoftEdgeUpdate'
)

# --- Aplikasi yang dikecualikan sesuai permintaan ---------------------
# 9router = jangan dimatikan (user matikan sendiri)
# Hermes  = aplikasi chat ini
$keepOpen = @('hermes')

function Test-Is9Router {
    param($p)
    $cl = $p.CommandLine
    if ($null -eq $cl) { return $false }
    return ($cl -like '*9router*' -or $cl -like '*9Router*')
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   TUTUP SEMUA APLIKASI  (9router tetap berjalan)" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# ---------- Kumpulkan kandidat: proses yang punya jendela ----------
$all = Get-CimInstance Win32_Process | Where-Object {
    $_.Name -and ($_.Name -notin @('powershell.exe','pwsh.exe'))
}

$candidates = @()
foreach ($p in $all) {
    # Hanya yang punya jendela terlihat
    $gp = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
    if (-not $gp) { continue }
    if ([string]::IsNullOrWhiteSpace($gp.MainWindowTitle)) { continue }

    $name = $p.Name.ToLower()
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($name)

    # Lewati proses sistem
    if ($systemNames -contains $baseName) { continue }

    # Lewati 9router (permintaan user)
    if (Test-Is9Router $p) { continue }

    # Lewati Hermes (chat ini)
    if ($keepOpen -contains $baseName) { continue }
    if ($p.CommandLine -and ($p.CommandLine -like '*Hermes*' -or $p.CommandLine -like '*hermes-agent*')) { continue }

    $candidates += [pscustomobject]@{
        Id    = $p.ProcessId
        Name  = $p.Name
        Title = $gp.MainWindowTitle
    }
}

if ($candidates.Count -eq 0) {
    Write-Host "Tidak ada aplikasi yang perlu ditutup. Taskbar sudah bersih." -ForegroundColor Green
    Write-Host ""
    Write-Host "Tekan tombol apa saja untuk menutup..."
    $null = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')
    exit 0
}

# ---------- Tampilkan daftar ----------
Write-Host "Aplikasi yang akan DITUTUP ($($candidates.Count)):" -ForegroundColor Yellow
Write-Host ""
$i = 0
foreach ($c in $candidates) {
    $i++
    $t = $c.Title
    if ($t.Length -gt 62) { $t = $t.Substring(0, 62) + '...' }
    Write-Host ("  {0,2}. {1,-22} {2}" -f $i, $c.Name, $t)
}
Write-Host ""
Write-Host "TETAP BERJALAN:" -ForegroundColor Green
Write-Host "  - 9router  (sesuai permintaan Anda)" -ForegroundColor Green
Write-Host "  - Hermes   (aplikasi chat ini)" -ForegroundColor Green
Write-Host ""

# ---------- Peringatan penting ----------
Write-Host "PERHATIAN:" -ForegroundColor Red
Write-Host "  Aplikasi akan ditutup dengan SOPAN. Jika ada file yang belum" -ForegroundColor Red
Write-Host "  disimpan, aplikasi akan menampilkan dialog 'Simpan?' - silakan" -ForegroundColor Red
Write-Host "  pilih sendiri saat dialog itu muncul." -ForegroundColor Red
Write-Host ""

$ans = Read-Host "Lanjutkan menutup semua aplikasi di atas? (y/n)"
if ($ans -notmatch '^[yY]') {
    Write-Host ""
    Write-Host "Dibatalkan. Tidak ada aplikasi yang ditutup." -ForegroundColor Yellow
    Start-Sleep -Seconds 2
    exit 0
}

# ---------- Tutup dengan sopan ----------
Write-Host ""
Write-Host "Menutup aplikasi..." -ForegroundColor Cyan
$closed = 0
foreach ($c in $candidates) {
    $proc = Get-Process -Id $c.Id -ErrorAction SilentlyContinue
    if ($proc) {
        $ok = $proc.CloseMainWindow()
        if ($ok) { $closed++ }
    }
}

Write-Host "  $closed jendela dikirimi permintaan tutup." -ForegroundColor Green
Write-Host ""
Write-Host "Menunggu 8 detik agar aplikasi menutup dengan rapi..." -ForegroundColor Yellow

for ($s = 8; $s -gt 0; $s--) {
    Write-Host ("`r  sisa waktu: {0} detik   " -f $s) -NoNewline
    Start-Sleep -Seconds 1
}
Write-Host "`r                              `r"

# ---------- Cek sisa ----------
$left = @()
foreach ($c in $candidates) {
    $proc = Get-Process -Id $c.Id -ErrorAction SilentlyContinue
    if ($proc -and -not [string]::IsNullOrWhiteSpace($proc.MainWindowTitle)) {
        $left += $c
    }
}

Write-Host ""
if ($left.Count -eq 0) {
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host "   SEMUA APLIKASI BERHASIL DITUTUP. Taskbar bersih." -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Green
} else {
    Write-Host "Masih terbuka ($($left.Count)) - mungkin menunggu konfirmasi simpan:" -ForegroundColor Yellow
    foreach ($l in $left) {
        Write-Host ("  - {0} (PID {1})" -f $l.Name, $l.Id) -ForegroundColor Yellow
    }
    Write-Host ""
    $force = Read-Host "Paksa tutup yang tersisa? (y/n) - data belum disimpan akan HILANG"
    if ($force -match '^[yY]') {
        foreach ($l in $left) {
            Stop-Process -Id $l.Id -Force -ErrorAction SilentlyContinue
        }
        Write-Host "  Dipaksa tutup." -ForegroundColor Red
    } else {
        Write-Host "  Dibiarkan terbuka (silakan tutup manual)." -ForegroundColor Green
    }
}

# ---------- Status akhir ----------
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   STATUS AKHIR" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$port9 = netstat -ano | Select-String ":20128" | Select-String "LISTENING"
if ($port9) {
    Write-Host "  9router (port 20128) : TETAP BERJALAN  (sesuai permintaan)" -ForegroundColor Green
} else {
    Write-Host "  9router (port 20128) : tidak berjalan" -ForegroundColor Gray
}

$port3 = netstat -ano | Select-String ":3000" | Select-String "LISTENING"
if ($port3) {
    Write-Host "  Juice Shop (port 3000): masih berjalan" -ForegroundColor Yellow
} else {
    Write-Host "  Juice Shop (port 3000): bebas" -ForegroundColor Green
}

Write-Host ""
Write-Host "Tekan tombol apa saja untuk menutup jendela ini..."
$null = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')
