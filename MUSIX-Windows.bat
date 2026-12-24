@echo off
title MUSIX
set "RUN=%USERPROFILE%\scoop\shims\musix.cmd"
if exist "%RUN%" goto run
echo Memasang MUSIX, tunggu sebentar...
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/rizkiwijay133-commits/Musix/main/install.ps1 | iex"
if errorlevel 1 goto gagal
if not exist "%RUN%" goto gagal
:run
call "%RUN%"
if errorlevel 1 goto gagal
exit /b 0
:gagal
echo.
echo Gagal. Foto pesan di atas lalu laporkan.
pause
exit /b 1
