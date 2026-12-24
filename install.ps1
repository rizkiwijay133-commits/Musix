# Installer MUSIX untuk Windows (PowerShell, tanpa admin)
$ErrorActionPreference = "Stop"

function Check { if ($LASTEXITCODE -ne 0) { throw "Instalasi gagal, lihat pesan di atas." } }

if (-not (Get-Command scoop -ErrorAction SilentlyContinue)) {
    Set-ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
    Invoke-RestMethod get.scoop.sh | Invoke-Expression
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { scoop install git }
scoop bucket add extras
scoop bucket add versions
scoop install mpv deno versions/python313

$app = "$HOME\.musix-app"
if (Test-Path "$app\.git") { git -C $app pull --ff-only }
else { git clone https://github.com/rizkiwijay133-commits/Musix.git $app }
Check

if (Test-Path "$app\.venv") { Remove-Item "$app\.venv" -Recurse -Force }
& "$(scoop prefix python313)\python.exe" -m venv "$app\.venv"; Check
& "$app\.venv\Scripts\python.exe" -m pip install -U -r "$app\requirements.txt"; Check

@"
@echo off
setlocal
set "PATH=%USERPROFILE%\.musix-app\.venv\Scripts;%PATH%"
set "PYTHONPATH=%USERPROFILE%\.musix-app"
"%USERPROFILE%\.musix-app\.venv\Scripts\python.exe" -m musix
"@ | Set-Content -Encoding ascii "$HOME\scoop\shims\musix.cmd"

Write-Host "Selesai. Ketik: musix"
