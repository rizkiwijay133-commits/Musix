@echo off
setlocal
title MUSIX
set "APP=%USERPROFILE%\.musix-app"
set "PY=%APP%\.venv\Scripts\python.exe"
set "PATH=%APP%\.venv\Scripts;%ProgramFiles%\MPV Player;%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
if exist "%APP%\.venv\ok" goto run

echo Memasang MUSIX, tunggu sampai selesai...
where winget >nul 2>nul || goto nowinget
set "OPT=-e --accept-source-agreements --accept-package-agreements"
winget install --id Python.Python.3.13 %OPT%
where mpv >nul 2>nul || winget install --id shinchiro.mpv %OPT%
where deno >nul 2>nul || winget install --id DenoLand.Deno %OPT%
where mpv >nul 2>nul || goto gagal

set "BASE=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not exist "%BASE%" set "BASE=%ProgramFiles%\Python313\python.exe"
if not exist "%BASE%" goto gagal

if not exist "%APP%" mkdir "%APP%"
curl -fL -o "%TEMP%\musix.zip" https://github.com/rizkiwijay133-commits/Musix/archive/refs/heads/main.zip || goto gagal
tar -xf "%TEMP%\musix.zip" -C "%APP%" --strip-components=1 || goto gagal
if exist "%APP%\.venv" rmdir /s /q "%APP%\.venv"
"%BASE%" -m venv "%APP%\.venv" || goto gagal
"%PY%" -m pip install -U -r "%APP%\requirements.txt" || goto gagal
echo ok> "%APP%\.venv\ok"
rem perintah "musix" di CMD dan ikon di Desktop
copy /y "%~f0" "%LOCALAPPDATA%\Microsoft\WindowsApps\musix.bat" >nul 2>nul
if exist "%USERPROFILE%\Desktop" copy /y "%~f0" "%USERPROFILE%\Desktop\MUSIX.bat" >nul 2>nul
if exist "%OneDrive%\Desktop" copy /y "%~f0" "%OneDrive%\Desktop\MUSIX.bat" >nul 2>nul

:run
set "PYTHONPATH=%APP%"
"%PY%" -m musix
if errorlevel 1 goto gagal
exit /b 0

:nowinget
echo winget tidak ada. Pasang "App Installer" dari Microsoft Store, lalu jalankan lagi.
:gagal
echo.
echo Gagal. Foto pesan di atas lalu laporkan.
pause
exit /b 1
