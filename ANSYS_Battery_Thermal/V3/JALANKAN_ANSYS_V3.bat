@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Simulasi termal V3 - ANSYS
set "BT_V3=%~dp0"
set "BT_V3=%BT_V3:~0,-1%"
if not exist "%BT_V3%\mechanical\peluncur_v3.ps1" goto :belum
powershell -NoProfile -ExecutionPolicy Bypass -File "%BT_V3%\mechanical\peluncur_v3.ps1" %*
goto :akhir
:belum
echo File pendukung tidak ada. Ekstrak seluruh isi zip dulu, lalu jalankan dari folder hasil ekstrak.
:akhir
echo.
if not defined BT_TANPA_JEDA pause
