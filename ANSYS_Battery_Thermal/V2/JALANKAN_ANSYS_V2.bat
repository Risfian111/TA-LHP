@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Simulasi termal V2 - ANSYS Workbench
set "BT_V2=%~dp0"
set "BT_V2=%BT_V2:~0,-1%"
if not exist "%BT_V2%\ansys_workbench\build_project_v2.wbjn" goto :belumekstrak
if not exist "%BT_V2%\logs" mkdir "%BT_V2%\logs" 2>nul
set "TES=%BT_V2%\logs\tes_tulis.tmp"
2>nul (>"%TES%" echo tes)
if not exist "%TES%" goto :tidakbisatulis
del "%TES%"
set "EXE="
set "SC="
set "VER="
for /f "tokens=1* delims==" %%A in ('set AWP_ROOT 2^>nul') do if exist "%%B\Framework\bin\Win64\RunWB2.exe" (set "EXE=%%B\Framework\bin\Win64\RunWB2.exe"& set "SC=%%B\scdm\SpaceClaim.exe"& set "VER=%%A")
if not defined EXE goto :tidakada
set "VER=%VER:~-3%"
echo ANSYS Workbench v%VER%: "%EXE%"
if %VER% LSS 241 goto :terlalulama
echo.
echo Skrip ini hanya untuk ANSYS berlisensi resmi (kampus atau ANSYS Student).
set "OK="
set /p "OK=Ketik YA bila lisensi di komputer ini resmi: "
if /i not "%OK%"=="YA" goto :batal
echo.
echo   1 = Uji cepat, 5-15 menit. Hanya memastikan skrip jalan, angkanya bukan untuk laporan.
echo   2 = S01-A run penuh, mesh 6 mm, 30-90 menit. Angkanya untuk laporan.
echo   3 = S01-A mesh halus 4 mm, 1-3 jam. Untuk uji kebebasan mesh.
echo   4 = S01-B pendinginan parametrik, mesh 6 mm, 30-90 menit. Jalankan setelah nomor 2 LULUS.
set "PIL="
set /p "PIL=Pilih 1, 2, 3, atau 4: "
set "BT_SKENARIO=S01_A"
set "BT_DT=5"
set "BT_LIMIT_K=0.02"
set "BT_LAPIS=2"
if "%PIL%"=="1" (set "JENIS=UJI_S01_A_V2"& set "BT_SIZE=14"& set "BT_DT=40"& set "BT_LIMIT_K=0.08"& goto :jalan)
if "%PIL%"=="2" (set "JENIS=S01_A_V2_6mm"& set "BT_SIZE=6"& goto :jalan)
if "%PIL%"=="3" (set "JENIS=S01_A_V2_4mm"& set "BT_SIZE=4"& goto :jalan)
if "%PIL%"=="4" (set "JENIS=S01_B_V2_6mm"& set "BT_SIZE=6"& set "BT_SKENARIO=S01_B"& goto :jalan)
goto :batal
:jalan
for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%T"
set "BT_NAME=%JENIS%_%STAMP%"
set "BT_MODE=solve,archive"
set "GEO=%BT_V2%\geometry\simplified\BTMS_LHP_Thermal_Geometry_V2.scdoc"
set "SCS=%BT_V2%\ansys_workbench\BUILD_SPACECLAIM_V2.py"
set "SCL=%BT_V2%\logs\spaceclaim_v2.log"
set "LOGWB=%BT_V2%\logs\workbench_%BT_NAME%.log"
set "LOGME=%BT_V2%\logs\mechanical_%BT_NAME%.log"
set "HASIL=%BT_V2%\results\%BT_SKENARIO%\ANSYS\%BT_NAME%"
echo.
echo Mulai %TIME:~0,8%. Jangan tutup jendela ini.
if exist "%GEO%" goto :workbench
if not exist "%SC%" goto :tanpaspaceclaim
echo Langkah 1 dari 2: menyusun geometri di SpaceClaim, 1-3 menit.
if exist "%SCL%" del "%SCL%"
powershell -NoProfile -Command "$q=[char]34; $p=Start-Process -FilePath $env:SC -PassThru -ArgumentList ('/RunScript='+$q+$env:SCS+$q),'/Headless=True','/Splash=False','/Welcome=False','/ExitAfterScript=True'; for($i=0;$i -lt 300;$i++){Start-Sleep 1; if((Test-Path -LiteralPath $env:SCL) -and (Select-String -LiteralPath $env:SCL -Pattern '^(DONE|FAILED)' -Quiet)){break}; if($p.HasExited){break}}; if(-not $p.HasExited){Start-Sleep 2; if(-not $p.HasExited){Stop-Process -Id $p.Id -Force}}"
if not exist "%SCL%" goto :gagalgeo
findstr /b /c:"DONE" "%SCL%" >nul || goto :gagalgeo
if not exist "%GEO%" goto :gagalgeo
:workbench
echo Langkah 2 dari 2: material, kontak, mesh, solve, dan rekap.
"%EXE%" -B -R "%BT_V2%\ansys_workbench\build_project_v2.wbjn"
echo Selesai %TIME:~0,8%.
echo.
if not exist "%LOGWB%" goto :gagal
findstr /c:" FAILED" "%LOGWB%" >nul && goto :gagal
findstr /c:" DONE" "%LOGWB%" >nul || goto :gagal
if not exist "%HASIL%\rekap.csv" goto :gagal
echo ANSYS SELESAI. Proyek: ansys_workbench\%BT_NAME%.wbpj
echo Hasil: results\%BT_SKENARIO%\ANSYS\%BT_NAME%
echo.
findstr /c:"MESH " /c:"CEK HASIL" /c:"PERINGATAN" "%LOGME%"
echo.
findstr /c:"CEK HASIL LULUS" "%LOGME%" >nul || goto :tidaklulus
if "%PIL%"=="1" (echo LULUS. Skrip jalan di komputer ini. Jalankan lagi, lalu pilih 2.& goto :akhir)
echo LULUS. Angka ANSYS cocok dengan acuan V2. Buka proyeknya, ambil gambar kontur, lalu salin seluruh folder ini ke laptop.
goto :akhir
:tidaklulus
echo TIDAK LULUS. Jangan kutip hasil ini. Kirim folder logs dan results\%BT_SKENARIO%\ANSYS untuk diperiksa.
goto :akhir
:belumekstrak
echo File pendukung tidak ada. Ekstrak seluruh isi zip dulu, lalu jalankan dari folder hasil ekstrak.
goto :akhir
:tidakbisatulis
echo Folder ini tidak bisa ditulis: "%BT_V2%"
echo Pindahkan ke folder lain, misalnya Documents atau D:\ANSYS_V2.
goto :akhir
:tidakada
echo ANSYS Workbench tidak ditemukan di komputer ini.
goto :akhir
:terlalulama
echo Versi ini lebih lama dari 2024 R1. Pakai JALANKAN_DAT_V2.bat, atau cari komputer dengan ANSYS 2024 R1 atau lebih baru.
goto :akhir
:tanpaspaceclaim
echo SpaceClaim tidak terpasang, jadi geometri .scdoc tidak bisa disusun. Pakai JALANKAN_DAT_V2.bat.
goto :akhir
:gagalgeo
echo GAGAL di SpaceClaim. Kirim logs\spaceclaim_v2.log. Sambil menunggu, pakai JALANKAN_DAT_V2.bat.
if exist "%SCL%" type "%SCL%"
goto :akhir
:batal
echo Dibatalkan.
goto :akhir
:gagal
echo GAGAL. Kirim semua file di folder logs. Sambil menunggu, pakai JALANKAN_DAT_V2.bat.
if exist "%LOGWB%" type "%LOGWB%"
if exist "%LOGME%" findstr /c:"Error:" /c:"FAILED" "%LOGME%"
findstr /i /c:"license" "%LOGWB%" >nul 2>nul && echo Lisensi ANSYS di komputer ini tidak aktif. Minta bantuan petugas lab.
:akhir
echo.
pause
