@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Simulasi termal S01_A - ANSYS
set "BT_ROOT=%~dp0"
set "BT_ROOT=%BT_ROOT:~0,-1%"
if not exist "%BT_ROOT%\06_ANSYS_Workbench\build_project.wbjn" goto :belumekstrak
set "TES=%BT_ROOT%\17_Test_Logs\tes_tulis.tmp"
2>nul (>"%TES%" echo tes)
if not exist "%TES%" goto :tidakbisatulis
del "%TES%"
set "EXE="
set "VER="
for /f "tokens=1* delims==" %%A in ('set AWP_ROOT 2^>nul') do if exist "%%B\Framework\bin\Win64\RunWB2.exe" (set "EXE=%%B\Framework\bin\Win64\RunWB2.exe"& set "VER=%%A")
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
echo   1 = Uji cepat, sekitar 5-10 menit. Hanya memastikan skrip jalan, angkanya bukan untuk laporan.
echo   2 = Run penuh, sekitar 25-60 menit. Angkanya untuk laporan.
set "PIL="
set /p "PIL=Pilih 1 atau 2: "
if "%PIL%"=="1" goto :cepat
if "%PIL%"=="2" goto :penuh
goto :batal
:cepat
set "JENIS=UJI_S01_A"
set "BT_SIZE=14"
set "BT_DT=40"
set "BT_LIMIT=10"
set "LAMA=5-10 menit"
goto :jalan
:penuh
set "JENIS=S01_A"
set "BT_SIZE=6"
set "BT_DT=5"
set "BT_LIMIT=2"
set "LAMA=25-60 menit"
:jalan
for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%T"
set "BT_NAME=%JENIS%_%STAMP%"
set "BT_MODE=solve,archive"
set "BT_GROUPS=A"
set "BT_ONLY=S01_A"
set "BT_ARCHIVE_RESULTS=1"
set "LOGWB=%BT_ROOT%\17_Test_Logs\workbench_%BT_NAME%.log"
set "LOGME=%BT_ROOT%\17_Test_Logs\mechanical_%BT_NAME%_A.log"
set "HASIL=%BT_ROOT%\11_Simulation_Results\Mechanical\%BT_NAME%\S01_A"
echo.
echo Mulai %TIME:~0,8%. Perkiraan %LAMA%. Jangan tutup jendela ini.
"%EXE%" -B -R "%BT_ROOT%\06_ANSYS_Workbench\build_project.wbjn"
echo Selesai %TIME:~0,8%.
echo.
if not exist "%LOGWB%" goto :gagal
findstr /c:" FAILED" "%LOGWB%" >nul && goto :gagal
findstr /c:" DONE" "%LOGWB%" >nul || goto :gagal
if not exist "%HASIL%\rekap.csv" goto :gagal
echo ANSYS SELESAI. Proyek: 06_ANSYS_Workbench\%BT_NAME%.wbpj
echo Hasil: 11_Simulation_Results\Mechanical\%BT_NAME%\S01_A
echo.
findstr /c:"CEK HASIL" "%LOGME%"
echo.
findstr /c:"CEK HASIL LULUS" "%LOGME%" >nul || goto :tidaklulus
if "%PIL%"=="1" goto :lanjut
echo LULUS. Angka ANSYS cocok dengan acuan. Buka proyeknya, ambil gambar kontur, lalu salin seluruh folder ini ke laptop.
python -c "import numpy, matplotlib" >nul 2>nul || goto :akhir
python "%BT_ROOT%\18_Python_Solver\bandingkan_ansys.py" "%HASIL%\rekap.csv" "%HASIL%" >nul && echo Grafik pembanding: "%HASIL%\perbandingan.png"
goto :akhir
:lanjut
echo LULUS. Skrip jalan di komputer ini. Jalankan lagi, lalu pilih 2.
goto :akhir
:tidaklulus
echo TIDAK LULUS. Jangan kutip hasil ini. Kirim folder 17_Test_Logs dan 11_Simulation_Results untuk diperiksa.
goto :akhir
:belumekstrak
echo File pendukung tidak ada. Ekstrak seluruh isi zip dulu, lalu jalankan dari folder hasil ekstrak.
goto :akhir
:tidakbisatulis
echo Folder ini tidak bisa ditulis: "%BT_ROOT%"
echo Pindahkan ke folder lain, misalnya Documents atau D:\ANSYS_S01_A.
goto :akhir
:tidakada
echo ANSYS Workbench tidak ditemukan. Pasang ANSYS Student atau pakai komputer lab.
goto :akhir
:terlalulama
echo Versi ini lebih lama dari 2024 R1, jadi tidak bisa membuka geometrinya.
echo Coba JALANKAN_DAT_LANGSUNG.bat, atau cari komputer dengan ANSYS 2024 R1 atau lebih baru.
goto :akhir
:batal
echo Dibatalkan.
goto :akhir
:gagal
echo GAGAL. Kirim semua file di folder 17_Test_Logs untuk diperiksa. Sambil menunggu, coba JALANKAN_DAT_LANGSUNG.bat.
if exist "%LOGWB%" type "%LOGWB%"
if exist "%LOGME%" findstr /c:"Error:" /c:"FAILED" "%LOGME%"
findstr /i /c:"license" "%LOGWB%" >nul 2>nul && echo Lisensi ANSYS di komputer ini tidak aktif. Minta bantuan petugas lab.
:akhir
echo.
pause
