# ENG AI Film Studio - Windows installer
# - Creates an isolated Python environment in .venv (does not touch other projects)
# - Installs dependencies, downloads free commercial-safe voices
# - Creates the "ENG AI Film Studio" icon on the Desktop and in the Start menu
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
Write-Host "=== ENG AI Film Studio kurulumu ===" -ForegroundColor Yellow
Write-Host "Klasor: $Root"

function Find-Python {
    $cands = @(@("py", "-3.12"), @("py", "-3.11"), @("py", "-3.13"), @("py", "-3.10"), @("python"))
    foreach ($c in $cands) {
        $exe = $c[0]
        $pre = @($c | Select-Object -Skip 1)
        if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
        try {
            $v = & $exe @pre -c "import sys;print(sys.version_info[0]*100+sys.version_info[1])" 2>$null
            if ($LASTEXITCODE -eq 0 -and [int]$v -ge 310) { return ,$c }
        } catch {}
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host "Python 3.10+ bulunamadi." -ForegroundColor Red
    $a = Read-Host "Python 3.12'yi winget ile kurmak ister misiniz? (E/H)"
    if ($a -match "^[EeYy]") {
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
        $py = Find-Python
    }
    if (-not $py) { Write-Host "Lutfen python.org'dan Python 3.12 kurup tekrar calistirin."; exit 1 }
}
$pyExe = $py[0]
$pyPre = @($py | Select-Object -Skip 1)
Write-Host "Python: $py" -ForegroundColor Green

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "FFmpeg bulunamadi (ucretsiz, acik kaynak)." -ForegroundColor Red
    $a = Read-Host "FFmpeg'i winget ile kurmak ister misiniz? (E/H)"
    if ($a -match "^[EeYy]") {
        winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    } else { Write-Host "FFmpeg olmadan video render edilemez." }
}

if (-not (Test-Path ".venv")) {
    & $pyExe @pyPre -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e .
Write-Host "Ucretsiz, ticari kullanima uygun sesler indiriliyor..." -ForegroundColor Yellow
& .\.venv\Scripts\filmstudio.exe setup
& .\.venv\Scripts\filmstudio.exe hardware | Out-File -Encoding utf8 "HARDWARE_REPORT.json"

# Desktop + Start menu shortcuts (pythonw = no console window)
$ws = New-Object -ComObject WScript.Shell
$targets = @([Environment]::GetFolderPath("Desktop"), (Join-Path ([Environment]::GetFolderPath("Programs")) ""))
foreach ($dir in $targets) {
    $lnk = $ws.CreateShortcut((Join-Path $dir "ENG AI Film Studio.lnk"))
    $lnk.TargetPath = (Join-Path $Root ".venv\Scripts\pythonw.exe")
    $lnk.Arguments = "-m filmstudio ui"
    $lnk.WorkingDirectory = $Root
    $lnk.IconLocation = (Join-Path $Root "assets\icon.ico")
    $lnk.Description = "ENG AI Film Studio - reklam filmi uretimi"
    $lnk.Save()
}
Write-Host ""
Write-Host "KURULUM TAMAM. Masaustundeki 'ENG AI Film Studio' ikonuna cift tiklayin." -ForegroundColor Green
Write-Host "Tarayicida http://127.0.0.1:8765 acilacak."
Read-Host "Kapatmak icin Enter"
